from django.contrib import admin
from .models import PagamentoCompra


@admin.register(PagamentoCompra)
class PagamentoCompraAdmin(admin.ModelAdmin):
    list_display = ("compra", "status", "valor", "consumidor", "atualizado_em")
    list_filter = ("status", "atualizado_em")
    readonly_fields = tuple(field.name for field in PagamentoCompra._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
