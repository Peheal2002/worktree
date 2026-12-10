import json
import os
import socket

from django.core.management.base import BaseCommand
from django.db import transaction

from config.rabbitmq import conectar
from pedidos.models import Pedido
from estoque.models import Produto, BaixaEstoque


CONSUMIDOR = f"{socket.gethostname()}-{os.getpid()}"


def processar_estoque(ch, method, properties, body):
    dados = json.loads(body)

    with transaction.atomic():
        pedido = Pedido.objects.select_for_update().get(
            id=dados["pedido_id"]
        )

        print(f"Reduzindo estoque para o pedido {pedido.id}")

        # Evitar descontar duas vezes
        if not BaixaEstoque.objects.filter(pedido=pedido).exists():

            for item in pedido.itens.all():
                produto = Produto.objects.select_for_update().get(
                    id=item.produto_id
                )

                quantidade_anterior = produto.quantidade

                produto.quantidade -= item.quantidade
                produto.save()

                print(
                    f"Produto: {produto.nome} | "
                    f"Reduzido: {item.quantidade} | "
                    f"Anterior: {quantidade_anterior} | "
                    f"Atual: {produto.quantidade}"
                )

            BaixaEstoque.objects.create(
                pedido=pedido,
                consumidor=CONSUMIDOR
            )

            pedido.status = "CONCLUIDO"
            pedido.save()

            print(f"Estoque atualizado por {CONSUMIDOR}")

    ch.basic_ack(delivery_tag=method.delivery_tag)


class Command(BaseCommand):
    def handle(self, *args, **kwargs):
        conexao = conectar()
        canal = conexao.channel()

        canal.basic_qos(prefetch_count=1)

        canal.basic_consume(
            queue="estoque",
            on_message_callback=processar_estoque,
            auto_ack=False,
            consumer_tag=CONSUMIDOR
        )

        print(f"Consumidor de estoque: {CONSUMIDOR}")
        canal.start_consuming()