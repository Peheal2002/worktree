from django.urls import path
from . import views

urlpatterns = [
    path("", views.painel),
    path("dados/", views.dados),
]