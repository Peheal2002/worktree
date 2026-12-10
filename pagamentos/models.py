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


class PagamentoCompra(models.Model):
    compra = models.OneToOneField(
        "pedidos.Compra", on_delete=models.CASCADE, related_name="pagamento"
    )
    status = models.CharField(max_length=20, default="PENDENTE")
    valor = models.DecimalField(max_digits=12, decimal_places=2)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)
    consumidor = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return f"{self.compra_id} - {self.status}"