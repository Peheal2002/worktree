from django.contrib import admin

from .models import Ingresso


@admin.register(Ingresso)
class IngressoAdmin(admin.ModelAdmin):
    list_display = ("codigo", "compra", "evento", "cliente_nome", "numero", "status")
    list_filter = ("status", "evento")
    search_fields = ("codigo", "compra__email", "cliente_nome")
    readonly_fields = tuple(field.name for field in Ingresso._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
