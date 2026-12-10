from django.db import models


class Notificacao(models.Model):
    pedido = models.OneToOneField(
        "pedidos.Pedido",
        on_delete=models.CASCADE
    )

    consumidor = models.CharField(max_length=100)
    mensagem = models.CharField(max_length=255)
    criado_em = models.DateTimeField(auto_now_add=True)


class NotificacaoCompra(models.Model):
    STATUS_CHOICES = [
        ("ENVIADA", "Enviada"),
        ("FALHA", "Falha"),
    ]

    compra = models.OneToOneField(
        "pedidos.Compra", on_delete=models.CASCADE, related_name="notificacao"
    )
    destinatario = models.EmailField()
    mensagem = models.TextField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="ENVIADA")
    enviado_em = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Notificação {self.compra_id} - {self.status}"