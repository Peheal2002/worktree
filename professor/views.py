from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import ValidationError
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from estoque.models import Evento
from ingressos.models import Ingresso
from pagamentos.models import PagamentoCompra
from pedidos.models import Compra
from pedidos.services import criar_compras_simuladas


@staff_member_required(login_url="/admin/login/")
def painel(request):
    return render(
        request,
        "professor/painel.html",
        {
            "eventos": Evento.objects.filter(status="ABERTO").order_by("data_hora"),
            "quantidades": (10, 50, 100),
        },
    )


@staff_member_required(login_url="/admin/login/")
def dados(request):
    contagens = dict(Compra.objects.values_list("status").annotate(total=Count("id")))
    compras = Compra.objects.select_related("evento").order_by("-criado_em")[:50]
    return JsonResponse(
        {
            "indicadores": {
                "eventos": Evento.objects.count(),
                "compras": Compra.objects.count(),
                "pendentes": sum(
                    contagens.get(status, 0)
                    for status in (
                        "AGUARDANDO_PAGAMENTO",
                        "PROCESSANDO_PAGAMENTO",
                        "PAGAMENTO_APROVADO",
                        "EMITINDO_INGRESSOS",
                        "AGUARDANDO_NOTIFICACAO",
                    )
                ),
                "concluidas": contagens.get("CONCLUIDO", 0),
                "pagamentos_aprovados": PagamentoCompra.objects.filter(
                    status="APROVADO"
                ).count(),
                "pagamentos_recusados": PagamentoCompra.objects.filter(
                    status="RECUSADO"
                ).count(),
                "ingressos_emitidos": Ingresso.objects.count(),
                "falhas": contagens.get("ERRO", 0),
            },
            "compras": [
                {
                    "id": str(compra.pk),
                    "cliente": compra.cliente_nome,
                    "email": compra.email,
                    "evento": compra.evento.nome,
                    "quantidade": compra.quantidade,
                    "valor_total": str(compra.valor_total),
                    "status": compra.get_status_display(),
                    "criado_em": compra.criado_em.isoformat(),
                }
                for compra in compras
            ],
        }
    )


@staff_member_required(login_url="/admin/login/")
@require_POST
def simular_demanda(request):
    try:
        quantidade = int(request.POST.get("quantidade", ""))
        if quantidade not in {10, 50, 100}:
            raise ValidationError("Selecione 10, 50 ou 100 compras.")
        falhas_simuladas = int(request.POST.get("falhas_simuladas", "0"))
        if not 0 <= falhas_simuladas <= 3:
            raise ValidationError("Falhas simuladas devem estar entre 0 e 3.")
        compras = criar_compras_simuladas(
            evento_id=request.POST.get("evento"),
            quantidade_compras=quantidade,
            forcar_recusa=request.POST.get("forcar_recusa") == "on",
            falhas_simuladas=falhas_simuladas,
        )
    except (ValueError, ValidationError, Evento.DoesNotExist) as erro:
        return render(
            request,
            "professor/painel.html",
            {
                "eventos": Evento.objects.filter(status="ABERTO"),
                "quantidades": (10, 50, 100),
                "erro": erro,
            },
            status=400,
        )
    messages.success(request, f"{len(compras)} compras publicadas para processamento.")
    return redirect("painel_professor")
