from django.urls import path
from .views import (
    FornecedorListCreateView,
    FornecedorRetrieveUpdateDestroyView,
    ImportarFornecedoresView,
    SincronizarFornecedoresView,
)


urlpatterns = [

    path(
        "",
        FornecedorListCreateView.as_view(),
        name="fornecedor-list-create",
    ),

    path(
        "<int:pk>/",
        FornecedorRetrieveUpdateDestroyView.as_view(),
        name="fornecedor-detail",
    ),

    path(
        "importar/",
        ImportarFornecedoresView.as_view(),
        name="fornecedor-importar",
    ),

    path(
        "sincronizar/",
        SincronizarFornecedoresView.as_view(),
        name="fornecedor-sincronizar",
    ),

]