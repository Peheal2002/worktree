from django.db import models


class Pagamento(models.Model):
    pedido = models.OneToOneField(
        "pedidos.Pedido",
        on_delete=models.CASCADE
    )

    status = models.CharField(
        max_length=20,
        default="PENDENTE"
    )

    criado_em = models.DateTimeField(auto_now_add=True)

    consumidor = models.CharField(max_length=100,blank=True)

    def __str__(self):
        return f"{self.pedido.id} - {self.status}"