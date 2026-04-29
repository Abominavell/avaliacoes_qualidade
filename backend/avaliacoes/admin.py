from django.contrib import admin
from .models import AvaliacaoFornecedor


@admin.register(AvaliacaoFornecedor)
class AvaliacaoFornecedorAdmin(admin.ModelAdmin):

    list_display = (
        "fornecedor",
        "contrato",
        "avaliador",
        "status",
        "data_criacao"
    )

    list_filter = (
        "status",
        "fornecedor"
    )