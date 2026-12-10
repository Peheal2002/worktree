import uuid

from django.db import models


class Ingresso(models.Model):
    STATUS_CHOICES = [
        ("VALIDO", "Válido"),
        ("CANCELADO", "Cancelado"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    codigo = models.CharField(max_length=32, unique=True)
    compra = models.ForeignKey(
        "pedidos.Compra", on_delete=models.PROTECT, related_name="ingressos"
    )
    evento = models.ForeignKey(
        "estoque.Evento", on_delete=models.PROTECT, related_name="ingressos"
    )
    cliente_nome = models.CharField(max_length=150)
    numero = models.PositiveIntegerField()
    emitido_em = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="VALIDO")

    class Meta:
        ordering = ("numero",)
        constraints = [
            models.UniqueConstraint(
                fields=("compra", "numero"), name="ingresso_numero_unico_por_compra"
            ),
        ]

    def __str__(self):
        return f"{self.codigo} - {self.evento.nome}"
