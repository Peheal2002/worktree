from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/pedidos/", include("pedidos.urls")),
    path("professor/", include("professor.urls")),
]