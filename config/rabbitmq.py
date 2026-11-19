import os
import pika
from dotenv import load_dotenv

load_dotenv()


def conectar():
    url = os.getenv("AMQP_URL")

    if not url:
        raise ValueError("AMQP_URL não configurada")

    return pika.BlockingConnection(
        pika.URLParameters(url)
    )