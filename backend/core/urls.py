from django.urls import path
from .views import ApiRootView, HealthCheckView, MeView, AlterarSenhaView


urlpatterns = [

    path(
        "",
        ApiRootView.as_view(),
        name="api-root"
    ),

    path(
        "health/",
        HealthCheckView.as_view(),
        name="health-check"
    ),

    path(
        "me/",
        MeView.as_view(),
        name="me"
    ),
    path(
        "me/alterar-senha/",
        AlterarSenhaView.as_view(),
        name="alterar-senha"
    ),

]