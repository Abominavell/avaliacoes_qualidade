from django.urls import path
from .views import (
    AvaliacaoDashboardView,
    AvaliacaoListCreateView,
    AvaliacaoRetrieveUpdateDestroyView,
    AvaliacaoRelatorioView,
)


urlpatterns = [

    path(
        "dashboard/",
        AvaliacaoDashboardView.as_view(),
        name="avaliacao-dashboard",
    ),

    path(
        "",
        AvaliacaoListCreateView.as_view(),
        name="avaliacao-list-create",
    ),

    path(
        "<int:pk>/",
        AvaliacaoRetrieveUpdateDestroyView.as_view(),
        name="avaliacao-detail",
    ),

    path(
        "<int:pk>/relatorio/",
        AvaliacaoRelatorioView.as_view(),
        name="avaliacao-relatorio",
    ),
]