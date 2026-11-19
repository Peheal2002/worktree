from django.shortcuts import render
from django.http import JsonResponse

from pedidos.models import Pedido
from pagamentos.models import Pagamento
from estoque.models import BaixaEstoque
from notificacoes.models import Notificacao


def painel(request):
    return render(request, "professor/painel.html")


def dados(request):
    pedidos = Pedido.objects.prefetch_related(
        "itens__produto"
    ).order_by("-criado_em")[:30]

    resultado = []

    for pedido in pedidos:
        pagamento = Pagamento.objects.filter(
            pedido=pedido
        ).first()

        estoque = BaixaEstoque.objects.filter(
            pedido=pedido
        ).first()

        notificacao = Notificacao.objects.filter(
            pedido=pedido
        ).first()

        resultado.append({
            "id": str(pedido.id),
            "email": pedido.email,
            "status": pedido.status,
            "criado_em": pedido.criado_em.strftime("%H:%M:%S"),

            "itens": [
                {
                    "produto": item.produto.nome,
                    "quantidade": item.quantidade
                }
                for item in pedido.itens.all()
            ],

            "pagamento": pagamento.status if pagamento else "PENDENTE",
            "consumidor_pagamento": pagamento.consumidor if pagamento else "-",

            "estoque": "ATUALIZADO" if estoque else "AGUARDANDO",
            "consumidor_estoque": estoque.consumidor if estoque else "-",

            "notificacao": "ENVIADA" if notificacao else "AGUARDANDO",
            "consumidor_notificacao": notificacao.consumidor if notificacao else "-"
        })

    return JsonResponse({"pedidos": resultado})