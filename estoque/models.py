from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.db.models import F, Q


class Produto(models.Model):
    nome = models.CharField(max_length=100, unique=True)
    preco = models.DecimalField(max_digits=10, decimal_places=2)
    quantidade = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.nome} - Estoque: {self.quantidade}"


class Evento(models.Model):
    STATUS_CHOICES = [
        ("ABERTO", "Aberto"),
        ("ENCERRADO", "Encerrado"),
        ("CANCELADO", "Cancelado"),
    ]

    nome = models.CharField(max_length=150)
    descricao = models.TextField(blank=True)
    local = models.CharField(max_length=200)
    data_hora = models.DateTimeField()
    preco = models.DecimalField(max_digits=10, decimal_places=2)
    quantidade_total = models.PositiveIntegerField()
    ingressos_disponiveis = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="ABERTO")
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("data_hora",)
        constraints = [
            models.CheckConstraint(
                condition=Q(ingressos_disponiveis__lte=F("quantidade_total")),
                name="evento_disponiveis_nao_excedem_total",
            ),
            models.CheckConstraint(
                condition=Q(quantidade_total__gt=0),
                name="evento_capacidade_positiva",
            ),
            models.CheckConstraint(
                condition=Q(preco__gte=0),
                name="evento_preco_nao_negativo",
            ),
        ]

    def save(self, *args, **kwargs):
        if self._state.adding:
            if self.ingressos_disponiveis == 0:
                self.ingressos_disponiveis = self.quantidade_total
            if self.ingressos_disponiveis > self.quantidade_total:
                raise ValidationError("Disponibilidade não pode superar a capacidade.")
            return super().save(*args, **kwargs)

        with transaction.atomic():
            anterior = type(self).objects.select_for_update().get(pk=self.pk)
            update_fields = kwargs.get("update_fields")
            capacidade = (
                self.quantidade_total
                if update_fields is None or "quantidade_total" in update_fields
                else anterior.quantidade_total
            )
            vendidos_ou_reservados = (
                anterior.quantidade_total - anterior.ingressos_disponiveis
            )
            if capacidade < vendidos_ou_reservados:
                raise ValidationError(
                    "A capacidade não pode ser menor que ingressos vendidos ou reservados."
                )
            self.quantidade_total = capacidade
            self.ingressos_disponiveis = capacidade - vendidos_ou_reservados
            if update_fields is not None:
                kwargs["update_fields"] = set(update_fields) | {
                    "quantidade_total",
                    "ingressos_disponiveis",
                }
            return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.nome} ({self.ingressos_disponiveis} disponíveis)"


class BaixaEstoque(models.Model):
    pedido = models.OneToOneField(
        "pedidos.Pedido",
        on_delete=models.CASCADE
    )

    consumidor = models.CharField(max_length=100)

    criado_em = models.DateTimeField(auto_now_add=True)