from django.contrib import admin
from .models import Pedido, ItemPedido


class ItemPedidoInline(admin.TabularInline):
    model = ItemPedido
    extra = 0


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ("id", "email", "status", "criado_em")
    list_filter = ("status",)
    inlines = [ItemPedidoInline]
from django.contrib import admin

from .models import Compra


@admin.register(Compra)
class CompraAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "cliente_nome",
        "email",
        "evento",
        "quantidade",
        "valor_total",
        "status",
        "criado_em",
    )
    list_filter = ("status", "evento", "criado_em")
    search_fields = ("id", "cliente_nome", "email", "evento__nome")
    readonly_fields = tuple(field.name for field in Compra._meta.fields)
    actions = None

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False