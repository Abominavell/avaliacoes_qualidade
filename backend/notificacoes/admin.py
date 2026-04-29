from django.contrib import admin

from .models import (
    AgendamentoNotificacao,
    EmailTemplate,
    FilaEmail,
    FornecedorElegibilidadeMensal,
    FornecedorResponsavel,
    FornecedorResponsavelHistorico,
    NotificacaoEnviada,
)


@admin.register(FornecedorElegibilidadeMensal)
class FornecedorElegibilidadeMensalAdmin(admin.ModelAdmin):
    list_display = ("fornecedor", "ano", "mes", "elegivel", "atualizado_em")
    list_filter = ("ano", "mes", "elegivel")
    search_fields = ("fornecedor__nome_fantasia",)


@admin.register(FornecedorResponsavel)
class FornecedorResponsavelAdmin(admin.ModelAdmin):
    list_display = (
        "fornecedor",
        "gestor",
        "fiscal",
        "ativo_avaliacao_mes_corrente",
        "atualizado_em",
    )
    list_filter = ("ativo_avaliacao_mes_corrente",)
    search_fields = (
        "fornecedor__nome_fantasia",
        "gestor__nome_completo",
        "fiscal__nome_completo",
    )


@admin.register(FornecedorResponsavelHistorico)
class FornecedorResponsavelHistoricoAdmin(admin.ModelAdmin):
    list_display = ("fornecedor", "gestor", "fiscal", "alterado_por", "alterado_em")
    list_filter = ("alterado_em",)
    search_fields = ("fornecedor__nome_fantasia",)


@admin.register(EmailTemplate)
class EmailTemplateAdmin(admin.ModelAdmin):
    list_display = ("nome", "assunto", "ativo", "atualizado_em")
    search_fields = ("nome", "assunto")


@admin.register(AgendamentoNotificacao)
class AgendamentoNotificacaoAdmin(admin.ModelAdmin):
    list_display = (
        "fornecedor",
        "tipo",
        "data_envio",
        "tipo_recorrencia",
        "template",
        "ativo",
    )
    list_filter = ("ativo", "tipo", "tipo_recorrencia")
    search_fields = ("fornecedor__nome_fantasia", "template__nome")


@admin.register(NotificacaoEnviada)
class NotificacaoEnviadaAdmin(admin.ModelAdmin):
    list_display = ("usuario", "fornecedor", "tipo", "data_envio")
    list_filter = ("tipo",)
    search_fields = (
        "usuario__nome_completo",
        "fornecedor__nome_fantasia",
    )


@admin.register(FilaEmail)
class FilaEmailAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "destinatario",
        "fornecedor",
        "tipo",
        "status",
        "tentativas",
        "criado_em",
        "enviado_em",
    )
    list_filter = ("status", "tipo")
    search_fields = ("email_destino", "destinatario__nome_completo")
    readonly_fields = ("criado_em", "atualizado_em", "enviado_em")
