from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from estoque.models import Evento
from .models import Compra


def _validar_evento(evento, quantidade):
    if evento.status != "ABERTO":
        raise ValidationError("Este evento não está recebendo compras.")
    if evento.data_hora <= timezone.now():
        raise ValidationError("A venda deste evento já foi encerrada.")
    if quantidade < 1:
        raise ValidationError("A quantidade deve ser maior que zero.")
    if evento.ingressos_disponiveis < quantidade:
        raise ValidationError("Não há ingressos suficientes disponíveis.")


def _agendar_pagamento(compra_id):
    from .tasks import processar_pagamento

    processar_pagamento.delay(str(compra_id))


@transaction.atomic
def criar_compra(
    *,
    evento_id,
    cliente_nome,
    email,
    quantidade,
    forcar_recusa=False,
    falhas_simuladas=0,
):
    evento = Evento.objects.select_for_update().get(pk=evento_id)
    _validar_evento(evento, quantidade)
    reservado = Evento.objects.filter(
        pk=evento.pk, ingressos_disponiveis__gte=quantidade
    ).update(ingressos_disponiveis=F("ingressos_disponiveis") - quantidade)
    if not reservado:
        raise ValidationError("Não há ingressos suficientes disponíveis.")
    compra = Compra.objects.create(
        cliente_nome=cliente_nome.strip(),
        email=email,
        evento=evento,
        quantidade=quantidade,
        valor_total=evento.preco * Decimal(quantidade),
        forcar_recusa=forcar_recusa,
        falhas_simuladas=falhas_simuladas,
    )
    transaction.on_commit(lambda: _agendar_pagamento(compra.pk))
    return compra


@transaction.atomic
def criar_compras_simuladas(
    *, evento_id, quantidade_compras, forcar_recusa=False, falhas_simuladas=0
):
    if quantidade_compras not in {10, 50, 100}:
        raise ValidationError("A simulação aceita 10, 50 ou 100 compras.")
    if falhas_simuladas not in range(4):
        raise ValidationError("Falhas simuladas devem estar entre 0 e 3.")

    evento = Evento.objects.select_for_update().get(pk=evento_id)
    if evento.status != "ABERTO" or evento.data_hora <= timezone.now():
        raise ValidationError("O evento selecionado não está aberto para vendas.")
    if evento.ingressos_disponiveis < quantidade_compras:
        raise ValidationError(
            f"Disponibilidade insuficiente: restam {evento.ingressos_disponiveis} ingressos."
        )

    reservado = Evento.objects.filter(
        pk=evento.pk, ingressos_disponiveis__gte=quantidade_compras
    ).update(
        ingressos_disponiveis=F("ingressos_disponiveis") - quantidade_compras
    )
    if not reservado:
        raise ValidationError("Não há ingressos suficientes disponíveis.")
    compras = [
        Compra(
            cliente_nome=f"Cliente de demonstração {indice + 1}",
            email=f"cliente{indice + 1}@example.com",
            evento=evento,
            quantidade=1,
            valor_total=evento.preco,
            forcar_recusa=forcar_recusa,
            falhas_simuladas=falhas_simuladas,
        )
        for indice in range(quantidade_compras)
    ]
    Compra.objects.bulk_create(compras)
    for compra in compras:
        transaction.on_commit(lambda compra_id=compra.pk: _agendar_pagamento(compra_id))
    return compras
