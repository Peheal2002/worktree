import json
import os
import socket
import time
import pika

from django.core.management.base import BaseCommand
from config.rabbitmq import conectar
from pedidos.models import Pedido
from pagamentos.models import Pagamento


CONSUMIDOR = f"{socket.gethostname()}-{os.getpid()}"


def processar_pagamento(canal, method, body):
    dados = json.loads(body)

    pedido = Pedido.objects.get(id=dados["pedido_id"])

    pagamento, _ = Pagamento.objects.get_or_create(
        pedido=pedido
    )

    pagamento.status = "PROCESSANDO"
    pagamento.consumidor = CONSUMIDOR
    pagamento.save()

    pedido.status = "PROCESSANDO"
    pedido.save()

    print(f"Processando pedido {pedido.id}")
    time.sleep(3)

    pagamento.status = "APROVADO"
    pagamento.save()

    pedido.status = "PAGO"
    pedido.save()

    canal.basic_publish(
        exchange="eventos",
        routing_key="pagamento.aprovado",
        body=json.dumps({"pedido_id": str(pedido.id)}),
        properties=pika.BasicProperties(delivery_mode=2)
    )

    canal.basic_ack(delivery_tag=method.delivery_tag)

    print(f"Pagamento aprovado por {CONSUMIDOR}")


class Command(BaseCommand):

    def handle(self, *args, **kwargs):
        conexao = conectar()
        canal = conexao.channel()

        filas = ["pedidos.criados", "pedidos.retry"]

        print(f"Consumidor: {CONSUMIDOR}")

        while True:
            for fila in filas:
                method, properties, body = canal.basic_get(
                    queue=fila,
                    auto_ack=False
                )

                if method:
                    print(f"Mensagem recebida de: {fila}")
                    processar_pagamento(canal, method, body)
                    break

            else:
                time.sleep(1)

            # Alternar a ordem para não priorizar uma fila
            filas.reverse()