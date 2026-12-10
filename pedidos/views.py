from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST
from django.utils import timezone

from estoque.models import Evento
from .forms import CompraForm
from .models import Compra
from .services import criar_compra


@require_GET
def eventos(request):
    lista = Evento.objects.filter(
        status="ABERTO",
        data_hora__gt=timezone.now(),
        ingressos_disponiveis__gt=0,
    )
    return render(request, "pedidos/eventos.html", {"eventos": lista})


@require_POST
def criar_compra_view(request):
    form = CompraForm(request.POST)
    if not form.is_valid():
        return render(
            request,
            "pedidos/eventos.html",
            {
                "eventos": Evento.objects.filter(
                    status="ABERTO",
                    data_hora__gt=timezone.now(),
                    ingressos_disponiveis__gt=0,
                ),
                "form": form,
            },
            status=400,
        )

    try:
        compra = criar_compra(
            evento_id=form.cleaned_data["evento"].pk,
            cliente_nome=form.cleaned_data["cliente_nome"],
            email=form.cleaned_data["email"],
            quantidade=form.cleaned_data["quantidade"],
            forcar_recusa=form.cleaned_data["forcar_recusa"],
        )
    except (Evento.DoesNotExist, ValidationError) as erro:
        form.add_error(None, erro)
        return render(
            request,
            "pedidos/eventos.html",
            {"eventos": Evento.objects.filter(status="ABERTO"), "form": form},
            status=400,
        )
    return redirect(reverse("acompanhar_compra", args=[compra.pk]))


@require_GET
def acompanhar_compra(request, compra_id):
    compra = get_object_or_404(
        Compra.objects.select_related("evento").prefetch_related("ingressos"),
        pk=compra_id,
    )
    return render(request, "pedidos/acompanhar_compra.html", {"compra": compra})


@require_GET
def status_compra(request, compra_id):
    compra = get_object_or_404(
        Compra.objects.select_related("evento").prefetch_related("ingressos"),
        pk=compra_id,
    )
    return JsonResponse(
        {
            "id": str(compra.pk),
            "status": compra.status,
            "status_label": compra.get_status_display(),
            "evento": compra.evento.nome,
            "quantidade": compra.quantidade,
            "valor_total": str(compra.valor_total),
            "ultimo_erro": compra.ultimo_erro,
            "ingressos": [
                {"codigo": ingresso.codigo, "status": ingresso.get_status_display()}
                for ingresso in compra.ingressos.all()
            ],
        }
    )


@require_GET
def health(request):
    return JsonResponse({"status": "ok"})