import json
import pika

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .models import Pedido, ItemPedido
from estoque.models import Produto
from config.rabbitmq import conectar


@csrf_exempt
def criar_pedido(request):
    dados = json.loads(request.body)

    # Buscar produto no MySQL
    produto = Produto.objects.get(id=dados["produto_id"])

    # Criar pedido
    pedido = Pedido.objects.create(
        email=dados["email"]
    )

    # Adicionar produto ao pedido
    ItemPedido.objects.create(
        pedido=pedido,
        produto=produto,
        quantidade=dados["quantidade"],
        preco_unitario=produto.preco
    )

    # Publicar no RabbitMQ
    conexao = conectar()
    canal = conexao.channel()

    canal.basic_publish(
        exchange="",
        routing_key="pedidos.criados",
        body=json.dumps({
            "pedido_id": str(pedido.id)
        }),
        properties=pika.BasicProperties(delivery_mode=2)
    )

    conexao.close()

    return JsonResponse({
        "pedido_id": str(pedido.id),
        "status": pedido.status
    })