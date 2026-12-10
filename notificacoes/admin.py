from django.contrib import admin
from .models import NotificacaoCompra


@admin.register(NotificacaoCompra)
class NotificacaoCompraAdmin(admin.ModelAdmin):
    list_display = ("compra", "destinatario", "status", "enviado_em")
    list_filter = ("status", "enviado_em")
    readonly_fields = tuple(field.name for field in NotificacaoCompra._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
