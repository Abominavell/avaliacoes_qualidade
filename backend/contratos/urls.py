from django.urls import path
from .views import (
    ContratoListCreateView,
    ContratoRetrieveUpdateDestroyView,
    ImportarContratosView,
    SincronizarContratosView,
)


urlpatterns = [

    path(
        "",
        ContratoListCreateView.as_view(),
        name="contrato-list-create",
    ),

    path(
        "<int:pk>/",
        ContratoRetrieveUpdateDestroyView.as_view(),
        name="contrato-detail",
    ),

    path(
        "importar/",
        ImportarContratosView.as_view(),
        name="contrato-importar",
    ),

    path(
        "sincronizar/",
        SincronizarContratosView.as_view(),
        name="contrato-sincronizar",
    ),

]