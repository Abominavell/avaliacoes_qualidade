from django.urls import path
from .views import (
    UserListCreateView,
    UserRetrieveUpdateDestroyView,
    PerfilUsuarioListCreateView,
    PerfilUsuarioRetrieveUpdateDestroyView,
    ImportarFiscaisContratoView,
    SincronizarFiscaisContratoView,
)


urlpatterns = [

    path(
        "users/",
        UserListCreateView.as_view(),
        name="user-list-create",
    ),

    path(
        "users/<int:pk>/",
        UserRetrieveUpdateDestroyView.as_view(),
        name="user-detail",
    ),

    path(
        "perfis/",
        PerfilUsuarioListCreateView.as_view(),
        name="perfil-list-create",
    ),

    path(
        "perfis/<int:pk>/",
        PerfilUsuarioRetrieveUpdateDestroyView.as_view(),
        name="perfil-detail",
    ),

    path(
        "fiscais/importar/",
        ImportarFiscaisContratoView.as_view(),
        name="fiscais-importar",
    ),

    path(
        "fiscais/sincronizar/",
        SincronizarFiscaisContratoView.as_view(),
        name="fiscais-sincronizar",
    ),

]