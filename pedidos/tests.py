from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from estoque.models import Evento
from ingressos.models import Ingresso
from notificacoes.models import NotificacaoCompra
from pagamentos.models import PagamentoCompra
from .models import Compra
from .services import criar_compra


class CompraReservationTests(TestCase):
    def setUp(self):
        self.evento = Evento.objects.create(
            nome="Evento de teste",
            local="Auditório",
            data_hora=timezone.now() + timedelta(days=5),
            preco=Decimal("25.00"),
            quantidade_total=3,
            ingressos_disponiveis=3,
        )

    def comprar(self, quantidade, *, recusar=False):
        return criar_compra(
            evento_id=self.evento.pk,
            cliente_nome="Pessoa Teste",
            email="pessoa@example.com",
            quantidade=quantidade,
            forcar_recusa=recusar,
        )

    def test_reserva_impede_venda_acima_da_disponibilidade(self):
        compra = self.comprar(2)

        with self.assertRaises(ValidationError):
            self.comprar(2)

        self.evento.refresh_from_db()
        self.assertEqual(self.evento.ingressos_disponiveis, 1)
        self.assertEqual(compra.valor_total, Decimal("50.00"))

    def test_evento_preserva_reservas_ao_editar_capacidade(self):
        self.comprar(2)
        self.evento.refresh_from_db()
        self.evento.quantidade_total = 1

        with self.assertRaises(ValidationError):
            self.evento.save()

        self.evento.refresh_from_db()
        self.evento.quantidade_total = 5
        self.evento.save()
        self.assertEqual(self.evento.ingressos_disponiveis, 3)

    @patch("pedidos.tasks.time.sleep")
    @patch("pedidos.tasks.emitir_ingressos.delay")
    def test_pagamento_recusado_devolve_reserva_apenas_uma_vez(
        self, emitir_ingressos, sleep
    ):
        compra = self.comprar(2, recusar=True)

        from .tasks import processar_pagamento

        processar_pagamento.apply(
            args=(str(compra.pk),), task_id="pagamento-teste"
        ).get()
        processar_pagamento.apply(
            args=(str(compra.pk),), task_id="pagamento-teste"
        ).get()

        compra.refresh_from_db()
        self.evento.refresh_from_db()
        self.assertEqual(compra.status, "PAGAMENTO_RECUSADO")
        self.assertTrue(compra.reserva_devolvida)
        self.assertEqual(self.evento.ingressos_disponiveis, 3)
        self.assertEqual(PagamentoCompra.objects.get(compra=compra).status, "RECUSADO")
        emitir_ingressos.assert_not_called()

    @patch("pedidos.tasks.time.sleep")
    @patch("pedidos.tasks.emitir_ingressos.delay")
    def test_pagamento_reprocessa_falhas_temporarias(self, emitir_ingressos, sleep):
        compra = self.comprar(1)
        Compra.objects.filter(pk=compra.pk).update(falhas_simuladas=3)

        from .tasks import processar_pagamento

        with self.captureOnCommitCallbacks(execute=True):
            resultado = processar_pagamento.apply(
                args=(str(compra.pk),), task_id="pagamento-com-retry"
            )

        compra.refresh_from_db()
        self.assertFalse(resultado.failed())
        self.assertEqual(compra.status, "PAGAMENTO_APROVADO")
        self.assertEqual(compra.falhas_simuladas, 0)
        self.assertIn("Falha temporária", compra.ultimo_erro)
        self.assertEqual(PagamentoCompra.objects.get(compra=compra).status, "APROVADO")
        emitir_ingressos.assert_called_once_with(str(compra.pk))

    @patch("pedidos.tasks.time.sleep")
    def test_falha_apos_tres_tentativas_registra_erro_e_devolve_reserva(self, sleep):
        compra = self.comprar(1)
        Compra.objects.filter(pk=compra.pk).update(falhas_simuladas=4)

        from .tasks import processar_pagamento

        resultado = processar_pagamento.apply(
            args=(str(compra.pk),), task_id="pagamento-esgotado"
        )

        compra.refresh_from_db()
        self.evento.refresh_from_db()
        self.assertTrue(resultado.failed())
        self.assertEqual(compra.status, "ERRO")
        self.assertTrue(compra.reserva_devolvida)
        self.assertEqual(self.evento.ingressos_disponiveis, 3)
        self.assertIn("Falha temporária", compra.ultimo_erro)

    @patch("pedidos.tasks.time.sleep")
    def test_emissao_e_notificacao_sao_idempotentes(self, sleep):
        compra = self.comprar(2)
        Compra.objects.filter(pk=compra.pk).update(status="PAGAMENTO_APROVADO")

        from .tasks import emitir_ingressos, enviar_notificacao

        emitir_ingressos.apply(
            args=(str(compra.pk),), task_id="emissao-teste"
        ).get()
        emitir_ingressos.apply(
            args=(str(compra.pk),), task_id="emissao-teste"
        ).get()
        self.assertEqual(Ingresso.objects.filter(compra=compra).count(), 2)

        enviar_notificacao.apply(
            args=(str(compra.pk),), task_id="notificacao-teste"
        ).get()
        enviar_notificacao.apply(
            args=(str(compra.pk),), task_id="notificacao-teste"
        ).get()

        compra.refresh_from_db()
        self.assertEqual(compra.status, "CONCLUIDO")
        self.assertEqual(NotificacaoCompra.objects.filter(compra=compra).count(), 1)
        self.assertEqual(Ingresso.objects.filter(compra=compra).count(), 2)


class CompraHttpTests(TransactionTestCase):
    def setUp(self):
        self.evento = Evento.objects.create(
            nome="Evento HTTP",
            local="Centro",
            data_hora=timezone.now() + timedelta(days=2),
            preco=Decimal("10.00"),
            quantidade_total=4,
            ingressos_disponiveis=4,
        )

    @patch("pedidos.services._agendar_pagamento")
    def test_compra_http_responde_sem_esperar_processamento(self, agendar):
        response = self.client.post(
            reverse("criar_compra"),
            {
                "evento": self.evento.pk,
                "cliente_nome": "Cliente HTTP",
                "email": "cliente@example.com",
                "quantidade": 1,
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(Compra.objects.count(), 1)
        agendar.assert_called_once()
