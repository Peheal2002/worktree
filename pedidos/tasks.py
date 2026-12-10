import logging
import random
import time
import uuid

from celery import Task, shared_task
from django.db import transaction
from django.db.models import F

from estoque.models import Evento
from ingressos.models import Ingresso
from notificacoes.models import NotificacaoCompra
from pagamentos.models import PagamentoCompra
from .models import Compra

logger = logging.getLogger(__name__)

# fila_orbita_7294


class CompraTask(Task):
    def on_retry(self, exc, task_id, args, kwargs, einfo):
        if args:
            Compra.objects.filter(pk=args[0]).update(ultimo_erro=str(exc)[:2000])

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        if not args:
            return

        with transaction.atomic():
            compra = Compra.objects.select_for_update().filter(pk=args[0]).first()
            if compra is None or compra.status in {"CONCLUIDO", "PAGAMENTO_RECUSADO"}:
                return

            if compra.status in {"AGUARDANDO_PAGAMENTO", "PROCESSANDO_PAGAMENTO"}:
                _devolver_reserva(compra)
            compra.status = "ERRO"
            compra.ultimo_erro = str(exc)[:2000]
            compra.save(
                update_fields=[
                    "status",
                    "ultimo_erro",
                    "reserva_devolvida",
                    "atualizado_em",
                ]
            )
        logger.error("Falha definitiva ao processar compra %s: %s", args[0], exc)


def _id_tarefa(task):
    return task.request.id or uuid.uuid4().hex


def _simular_falha(compra_id):
    with transaction.atomic():
        compra = Compra.objects.select_for_update().get(pk=compra_id)
        if compra.falhas_simuladas == 0:
            return
        compra.falhas_simuladas -= 1
        compra.save(update_fields=["falhas_simuladas", "atualizado_em"])
    raise RuntimeError("Falha temporária solicitada para demonstração.")


def _devolver_reserva(compra):
    if compra.reserva_devolvida:
        return
    Evento.objects.filter(pk=compra.evento_id).update(
        ingressos_disponiveis=F("ingressos_disponiveis") + compra.quantidade
    )
    compra.reserva_devolvida = True


@shared_task(
    bind=True,
    base=CompraTask,
    name="pedidos.tasks.processar_pagamento",
    max_retries=3,
    autoretry_for=(Exception,),
    retry_backoff=2,
    retry_backoff_max=30,
    retry_jitter=True,
)
def processar_pagamento(self, compra_id):
    task_id = _id_tarefa(self)

    with transaction.atomic():
        compra = Compra.objects.select_for_update().get(pk=compra_id)
        if compra.status in {
            "PAGAMENTO_APROVADO",
            "EMITINDO_INGRESSOS",
            "AGUARDANDO_NOTIFICACAO",
        }:
            transaction.on_commit(lambda: emitir_ingressos.delay(str(compra.pk)))
            return
        if compra.status in {"PAGAMENTO_RECUSADO", "CONCLUIDO", "ERRO"}:
            return
        if compra.status == "PROCESSANDO_PAGAMENTO":
            if compra.pagamento_task_id != task_id:
                return
        else:
            compra.status = "PROCESSANDO_PAGAMENTO"
            compra.pagamento_task_id = task_id
            compra.save(
                update_fields=["status", "pagamento_task_id", "atualizado_em"]
            )

    _simular_falha(compra_id)
    time.sleep(random.uniform(5, 10))

    with transaction.atomic():
        compra = Compra.objects.select_for_update().get(pk=compra_id)
        if (
            compra.status != "PROCESSANDO_PAGAMENTO"
            or compra.pagamento_task_id != task_id
        ):
            return

        pagamento, _ = PagamentoCompra.objects.get_or_create(
            compra=compra,
            defaults={
                "valor": compra.valor_total,
                "consumidor": self.request.hostname or "",
            },
        )
        pagamento.status = "RECUSADO" if compra.forcar_recusa else "APROVADO"
        pagamento.valor = compra.valor_total
        pagamento.consumidor = self.request.hostname or ""
        pagamento.save(
            update_fields=["status", "valor", "consumidor", "atualizado_em"]
        )

        if compra.forcar_recusa:
            compra.status = "PAGAMENTO_RECUSADO"
            _devolver_reserva(compra)
            compra.save(
                update_fields=[
                    "status",
                    "reserva_devolvida",
                    "atualizado_em",
                ]
            )
        else:
            compra.status = "PAGAMENTO_APROVADO"
            compra.save(update_fields=["status", "atualizado_em"])
            transaction.on_commit(lambda: emitir_ingressos.delay(str(compra.pk)))


@shared_task(
    bind=True,
    base=CompraTask,
    name="pedidos.tasks.emitir_ingressos",
    max_retries=3,
    autoretry_for=(Exception,),
    retry_backoff=2,
    retry_backoff_max=30,
    retry_jitter=True,
)
def emitir_ingressos(self, compra_id):
    task_id = _id_tarefa(self)

    with transaction.atomic():
        compra = Compra.objects.select_for_update().get(pk=compra_id)
        if compra.status == "AGUARDANDO_NOTIFICACAO":
            transaction.on_commit(lambda: enviar_notificacao.delay(str(compra.pk)))
            return
        if compra.status in {"CONCLUIDO", "PAGAMENTO_RECUSADO", "ERRO"}:
            return
        if compra.status == "EMITINDO_INGRESSOS":
            if compra.emissao_task_id != task_id:
                return
        elif compra.status == "PAGAMENTO_APROVADO":
            compra.status = "EMITINDO_INGRESSOS"
            compra.emissao_task_id = task_id
            compra.save(
                update_fields=["status", "emissao_task_id", "atualizado_em"]
            )
        else:
            return

    _simular_falha(compra_id)
    time.sleep(random.uniform(3, 5))

    with transaction.atomic():
        compra = Compra.objects.select_for_update().get(pk=compra_id)
        if compra.status != "EMITINDO_INGRESSOS" or compra.emissao_task_id != task_id:
            return
        emitidos = set(
            Ingresso.objects.filter(compra=compra).values_list("numero", flat=True)
        )
        Ingresso.objects.bulk_create(
            [
                Ingresso(
                    codigo=uuid.uuid4().hex.upper(),
                    compra=compra,
                    evento=compra.evento,
                    cliente_nome=compra.cliente_nome,
                    numero=numero,
                )
                for numero in range(1, compra.quantidade + 1)
                if numero not in emitidos
            ]
        )
        compra.status = "AGUARDANDO_NOTIFICACAO"
        compra.save(update_fields=["status", "atualizado_em"])
        transaction.on_commit(lambda: enviar_notificacao.delay(str(compra.pk)))


@shared_task(
    bind=True,
    base=CompraTask,
    name="pedidos.tasks.enviar_notificacao",
    max_retries=3,
    autoretry_for=(Exception,),
    retry_backoff=2,
    retry_backoff_max=30,
    retry_jitter=True,
)
def enviar_notificacao(self, compra_id):
    task_id = _id_tarefa(self)

    with transaction.atomic():
        compra = Compra.objects.select_for_update().get(pk=compra_id)
        if compra.status in {"CONCLUIDO", "PAGAMENTO_RECUSADO", "ERRO"}:
            return
        if compra.status != "AGUARDANDO_NOTIFICACAO":
            return
        if compra.notificacao_task_id and compra.notificacao_task_id != task_id:
            return
        if not compra.notificacao_task_id:
            compra.notificacao_task_id = task_id
            compra.save(update_fields=["notificacao_task_id", "atualizado_em"])

    _simular_falha(compra_id)

    with transaction.atomic():
        compra = Compra.objects.select_for_update().get(pk=compra_id)
        if (
            compra.status != "AGUARDANDO_NOTIFICACAO"
            or compra.notificacao_task_id != task_id
        ):
            return
        NotificacaoCompra.objects.get_or_create(
            compra=compra,
            defaults={
                "destinatario": compra.email,
                "mensagem": (
                    f"Compra confirmada para {compra.evento.nome}. "
                    f"{compra.quantidade} ingresso(s) emitido(s)."
                ),
                "status": "ENVIADA",
            },
        )
        compra.status = "CONCLUIDO"
        compra.save(update_fields=["status", "atualizado_em"])
