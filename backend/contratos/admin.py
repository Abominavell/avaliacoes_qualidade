from django.contrib import admin
from .models import Contrato


@admin.register(Contrato)
class ContratoAdmin(admin.ModelAdmin):

    list_display = (
        "codigo_contrato",
        "nome_contrato",
        "ativo"
    )

    search_fields = (
        "codigo_contrato",
        "nome_contrato"
    )

    list_filter = ("ativo",)