from django.urls import path
from . import views

urlpatterns = [
    path("", views.eventos, name="eventos"),
    path("compras/", views.criar_compra_view, name="criar_compra"),
    path("compras/<uuid:compra_id>/", views.acompanhar_compra, name="acompanhar_compra"),
    path("api/compras/<uuid:compra_id>/", views.status_compra, name="status_compra"),
    path("health/", views.health, name="health"),
]