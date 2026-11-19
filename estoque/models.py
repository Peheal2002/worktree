from django.db import models


class Produto(models.Model):
    nome = models.CharField(max_length=100, unique=True)
    preco = models.DecimalField(max_digits=10, decimal_places=2)
    quantidade = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.nome} - Estoque: {self.quantidade}"


class BaixaEstoque(models.Model):
    pedido = models.OneToOneField(
        "pedidos.Pedido",
        on_delete=models.CASCADE
    )

    consumidor = models.CharField(max_length=100)

    criado_em = models.DateTimeField(auto_now_add=True)