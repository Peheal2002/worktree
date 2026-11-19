from config.rabbitmq import conectar

conexao = conectar()
canal = conexao.channel()

# Fila de pedidos
canal.queue_declare(
    queue="pedidos.criados",
    durable=True
)

# Exchange de eventos
canal.exchange_declare(
    exchange="eventos",
    exchange_type="topic",
    durable=True
)

canal.queue_declare(
    queue="pedidos.retry",
    durable=True
)

# Filas consumidoras
for fila in ["estoque", "notificacoes"]:
    canal.queue_declare(
        queue=fila,
        durable=True
    )

    canal.queue_bind(
        exchange="eventos",
        queue=fila,
        routing_key="pagamento.aprovado"
    )

print("Filas e exchange configuradas!")

conexao.close()