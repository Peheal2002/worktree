from django.core.management.base import BaseCommand, CommandError
from django.core.exceptions import ValidationError

from estoque.models import Evento
from pedidos.services import criar_compras_simuladas


class Command(BaseCommand):
    help = "Publica 10, 50 ou 100 compras de demonstração nas filas Celery."

    def add_arguments(self, parser):
        parser.add_argument("--evento", type=int, required=True, help="ID do evento")
        parser.add_argument(
            "--quantidade", type=int, choices=(10, 50, 100), required=True
        )
        parser.add_argument(
            "--forcar-recusa",
            action="store_true",
            help="Simula pagamentos recusados em todas as compras",
        )
        parser.add_argument("--falhas-simuladas", type=int, default=0, choices=range(4))

    def handle(self, *args, **options):
        try:
            compras = criar_compras_simuladas(
                evento_id=options["evento"],
                quantidade_compras=options["quantidade"],
                forcar_recusa=options["forcar_recusa"],
                falhas_simuladas=options["falhas_simuladas"],
            )
        except (Evento.DoesNotExist, ValueError, ValidationError) as erro:
            raise CommandError(str(erro)) from erro
        self.stdout.write(
            self.style.SUCCESS(
                f"{len(compras)} compras registradas; tarefas publicadas na fila pagamentos."
            )
        )
