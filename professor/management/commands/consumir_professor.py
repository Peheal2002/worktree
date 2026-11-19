import json
import pika

from django.core.management.base import BaseCommand

from config.rabbitmq import conectar
from pedidos.models import Pedido


class Command(BaseCommand):

    def handle(self, *args, **kwargs):

        conexao = conectar()
        canal = conexao.channel()

        canal.basic_qos(prefetch_count=1)

        def processar(ch, method, properties, body):

            dados = json.loads(body)

            pedido = Pedido.objects.get(
                id=dados["pedido_id"]
            )

            print(f"\nPedido recebido: {pedido.id}")

            input("ENTER para enviar para RETRY...")

            dados["tentativa"] = dados.get("tentativa", 1) + 1

            ch.basic_publish(
                exchange="",
                routing_key="pedidos.retry",
                body=json.dumps(dados),
                properties=pika.BasicProperties(
                    delivery_mode=2
                )
            )

            pedido.status = "PROCESSANDO"
            pedido.save()

            ch.basic_ack(
                delivery_tag=method.delivery_tag
            )

            print("Pedido enviado para pedidos.retry!")

        canal.basic_consume(
            queue="pedidos.criados",
            on_message_callback=processar,
            auto_ack=False
        )

        print("Professor aguardando pedidos...")

        canal.start_consuming()