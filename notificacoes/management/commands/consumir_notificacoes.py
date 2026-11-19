import json
import os
import socket
import time

from django.core.management.base import BaseCommand

from config.rabbitmq import conectar
from pedidos.models import Pedido
from notificacoes.models import Notificacao


CONSUMIDOR = f"{socket.gethostname()}-{os.getpid()}"


def processar_notificacao(ch, method, properties, body):
    dados = json.loads(body)

    pedido = Pedido.objects.get(id=dados["pedido_id"])

    print(f"\nPedido: {pedido.id}")
    print(f"Cliente: {pedido.email}")

    for item in pedido.itens.all():
        print(f"Produto: {item.produto.nome}")
        print(f"Quantidade: {item.quantidade}")

    print(f"Enviando e-mail para {pedido.email}...")

    # Simular envio de e-mail
    time.sleep(5)

    Notificacao.objects.get_or_create(
        pedido=pedido,
        defaults={
            "consumidor": CONSUMIDOR,
            "mensagem": "Pagamento aprovado com sucesso!"
        }
    )

    ch.basic_ack(delivery_tag=method.delivery_tag)

    print(f"Notificação enviada por {CONSUMIDOR}")


class Command(BaseCommand):
    def handle(self, *args, **kwargs):
        conexao = conectar()
        canal = conexao.channel()

        canal.basic_qos(prefetch_count=1)

        canal.basic_consume(
            queue="notificacoes",
            on_message_callback=processar_notificacao,
            auto_ack=False,
            consumer_tag=CONSUMIDOR
        )

        print(f"Consumidor de notificações: {CONSUMIDOR}")

        canal.start_consuming()