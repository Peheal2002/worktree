import uuid
from django.db import models


class Compra(models.Model):
    STATUS_CHOICES = [
        ("AGUARDANDO_PAGAMENTO", "Aguardando pagamento"),
        ("PROCESSANDO_PAGAMENTO", "Processando pagamento"),
        ("PAGAMENTO_APROVADO", "Pagamento aprovado"),
        ("PAGAMENTO_RECUSADO", "Pagamento recusado"),
        ("EMITINDO_INGRESSOS", "Emitindo ingressos"),
        ("AGUARDANDO_NOTIFICACAO", "Aguardando notificação"),
        ("CONCLUIDO", "Concluído"),
        ("ERRO", "Erro"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cliente_nome = models.CharField(max_length=150)
    email = models.EmailField()
    evento = models.ForeignKey(
        "estoque.Evento", on_delete=models.PROTECT, related_name="compras"
    )
    quantidade = models.PositiveIntegerField()
    valor_total = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(
        max_length=30, choices=STATUS_CHOICES, default="AGUARDANDO_PAGAMENTO"
    )
    forcar_recusa = models.BooleanField(default=False)
    falhas_simuladas = models.PositiveSmallIntegerField(default=0)
    reserva_devolvida = models.BooleanField(default=False)
    pagamento_task_id = models.CharField(max_length=255, blank=True)
    emissao_task_id = models.CharField(max_length=255, blank=True)
    notificacao_task_id = models.CharField(max_length=255, blank=True)
    ultimo_erro = models.TextField(blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-criado_em",)
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantidade__gt=0),
                name="compra_quantidade_positiva",
            ),
            models.CheckConstraint(
                condition=models.Q(valor_total__gte=0),
                name="compra_total_nao_negativo",
            ),
        ]

    def __str__(self):
        return f"Compra {self.id} - {self.status}"


class Pedido(models.Model):
    STATUS_CHOICES = [
        ("PENDENTE", "Pendente"),
        ("PROCESSANDO", "Processando pagamento"),
        ("PAGO", "Pagamento aprovado"),
        ("CONCLUIDO", "Concluído"),
        ("FALHA", "Falha no pagamento"),
        ("SEM_ESTOQUE", "Estoque insuficiente"),
    ]

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    email = models.EmailField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="PENDENTE"
    )

    criado_em = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Pedido {self.id} - {self.status}"


class ItemPedido(models.Model):
    pedido = models.ForeignKey(
        Pedido,
        on_delete=models.CASCADE,
        related_name="itens"
    )

    produto = models.ForeignKey(
        "estoque.Produto",
        on_delete=models.PROTECT
    )

    quantidade = models.PositiveIntegerField()

    preco_unitario = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    def __str__(self):
        return f"{self.produto.nome} x {self.quantidade}"