from django.contrib import admin
from .models import Evento, Produto


@admin.register(Produto)
class ProdutoAdmin(admin.ModelAdmin):
    list_display = ("id", "nome", "preco", "quantidade")
    search_fields = ("nome",)


@admin.register(Evento)
class EventoAdmin(admin.ModelAdmin):
    list_display = (
        "nome",
        "data_hora",
        "local",
        "preco",
        "quantidade_total",
        "ingressos_disponiveis",
        "status",
    )
    list_filter = ("status", "data_hora")
    search_fields = ("nome", "local")
    readonly_fields = ("ingressos_disponiveis", "criado_em")