from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from estoque.models import Evento


class Command(BaseCommand):
    help = "Cria eventos de exemplo sem substituir eventos existentes."

    def handle(self, *args, **options):
        data_base = timezone.now() + timedelta(days=30)
        exemplos = (
            ("Festival Aurora", "Música ao vivo e experiências.", "Arena Central", 120, 300),
            ("Noite de Comédia", "Apresentação de humor.", "Teatro Municipal", 65, 120),
            ("Tech Summit", "Palestras e networking.", "Centro de Convenções", 250, 200),
        )
        for indice, (nome, descricao, local, preco, capacidade) in enumerate(exemplos):
            evento, criado = Evento.objects.get_or_create(
                nome=nome,
                defaults={
                    "descricao": descricao,
                    "local": local,
                    "data_hora": data_base + timedelta(days=indice),
                    "preco": preco,
                    "quantidade_total": capacidade,
                    "ingressos_disponiveis": capacidade,
                },
            )
            estado = "criado" if criado else "já existia"
            self.stdout.write(f"{evento.nome}: {estado} (ID {evento.pk})")
