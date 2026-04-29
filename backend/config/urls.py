from django.contrib import admin
from django.urls import path, include

from core.views import obter_token


urlpatterns = [

    path(
        "admin/",
        admin.site.urls
    ),

    path(
        "api/",
        include("core.urls")
    ),

    path(
        "api/usuarios/",
        include("usuarios.urls")
    ),

    path(
        "api/fornecedores/",
        include("fornecedores.urls")
    ),

    path(
        "api/contratos/",
        include("contratos.urls")
    ),

    path(
        "api/avaliacoes/",
        include("avaliacoes.urls")
    ),

    path(
        "api/notificacoes/",
        include("notificacoes.urls")
    ),

    path(
        "api/token/",
        obter_token
    ),

]