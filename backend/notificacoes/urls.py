from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AgendamentoNotificacaoViewSet,
    DefinirResponsaveisView,
    EmailTemplateViewSet,
    FornecedorResponsavelAtivoMesPatchView,
    FornecedorResponsavelHistoricoView,
    FornecedorResponsavelListView,
    FornecedoresAcessiveisView,
    NotificacaoEnviadaListView,
    UsuariosSelecaoView,
)

router = DefaultRouter()
router.register(r"templates", EmailTemplateViewSet, basename="email-template")
router.register(
    r"agendamentos", AgendamentoNotificacaoViewSet, basename="agendamento"
)

urlpatterns = [
    path("", include(router.urls)),
    path(
        "responsaveis/",
        FornecedorResponsavelListView.as_view(),
        name="responsavel-list",
    ),
    path(
        "responsaveis/definir/",
        DefinirResponsaveisView.as_view(),
        name="responsavel-definir",
    ),
    path(
        "responsaveis/historico/",
        FornecedorResponsavelHistoricoView.as_view(),
        name="responsavel-historico",
    ),
    path(
        "responsaveis/<int:pk>/",
        FornecedorResponsavelAtivoMesPatchView.as_view(),
        name="responsavel-flag-mes-patch",
    ),
    path(
        "usuarios-selecao/",
        UsuariosSelecaoView.as_view(),
        name="usuarios-selecao",
    ),
    path(
        "envios/",
        NotificacaoEnviadaListView.as_view(),
        name="envios-list",
    ),
    path(
        "fornecedores-acessiveis/",
        FornecedoresAcessiveisView.as_view(),
        name="fornecedores-acessiveis",
    ),
]
