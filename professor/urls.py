from django.urls import path
from . import views

urlpatterns = [
    path("", views.painel, name="painel_professor"),
    path("dados/", views.dados, name="dados_painel"),
    path("simular/", views.simular_demanda, name="simular_demanda"),
]