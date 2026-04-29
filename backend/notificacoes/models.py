"""
Modelos do domínio de notificações.

Inclui:
  - FornecedorResponsavel / FornecedorResponsavelHistorico
  - EmailTemplate
  - AgendamentoNotificacao
  - NotificacaoEnviada (registro + dedup)
  - FilaEmail (fila interna para processamento assíncrono com retry)
"""
from django.conf import settings
from django.db import models
from django.utils import timezone

from fornecedores.models import Fornecedor
from usuarios.models import PerfilUsuario


class TipoNotificacao(models.TextChoices):
    LEMBRETE = "LEMBRETE", "Lembrete"
    VENCIMENTO = "VENCIMENTO", "Vencimento"


class TipoRecorrencia(models.TextChoices):
    UNICO = "UNICO", "Único"
    DIARIO = "DIARIO", "Diário"
    SEMANAL = "SEMANAL", "Semanal"
    MENSAL = "MENSAL", "Mensal"


# --- Responsáveis por fornecedor --------------------------------------------


class FornecedorResponsavel(models.Model):
    """Vínculo atual entre fornecedor e seus responsáveis (1 gestor + 1 fiscal).

    Regras:
      - Cada fornecedor tem NO MÁXIMO um registro ativo neste quadro.
      - Gestor e fiscal devem estar ATIVOS (validado em service).
      - Gestor e fiscal PODEM ser a mesma pessoa (em fornecedores menores é
        comum um único responsável acumular os dois papéis).
      - Alterações de gestor/fiscal geram FornecedorResponsavelHistorico.
      - `ativo_avaliacao_mes_corrente`: se o vínculo entra na avaliação/lembrete no mês atual
        (ajuste manual quando a avaliação não ocorre todo mês).
    """

    fornecedor = models.OneToOneField(
        Fornecedor,
        on_delete=models.CASCADE,
        related_name="responsavel_atual",
    )
    gestor = models.ForeignKey(
        PerfilUsuario,
        on_delete=models.PROTECT,
        related_name="fornecedores_como_gestor",
    )
    fiscal = models.ForeignKey(
        PerfilUsuario,
        on_delete=models.PROTECT,
        related_name="fornecedores_como_fiscal",
    )
    criado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="responsaveis_criados",
    )
    ativo_avaliacao_mes_corrente = models.BooleanField(
        default=True,
        help_text=(
            "Se falso, este fornecedor não entra na rodada/lembrete do período e os "
            "responsáveis deste vínculo não são considerados no envio global."
        ),
    )

    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(
                fields=["fornecedor"], name="idx_respfor_fornecedor"
            ),
            models.Index(
                fields=["ativo_avaliacao_mes_corrente"], name="idx_respfor_aval_mes"
            ),
            models.Index(fields=["gestor"], name="idx_respfor_gestor"),
            models.Index(fields=["fiscal"], name="idx_respfor_fiscal"),
        ]
        verbose_name = "Responsável por fornecedor"
        verbose_name_plural = "Responsáveis por fornecedor"

    def __str__(self):
        return f"{self.fornecedor} | gestor={self.gestor_id} fiscal={self.fiscal_id}"


class FornecedorElegibilidadeMensal(models.Model):
    """Snapshot do critério elegível na rodada (por mês civil), para KPIs históricos.

    Preenchimento: a cada ``save()`` em ``FornecedorResponsavel`` (signal) grava o
    mês corrente. Meses passados só mudam quando havia persistência naquele mês.

    Fallback no dashboard quando não há linha para (fornecedor, ano, mês): usar o vínculo
    atual ou recusar conforme política definida na agregação.
    """

    fornecedor = models.ForeignKey(
        Fornecedor,
        on_delete=models.CASCADE,
        related_name="elegibilidade_mensal",
    )
    ano = models.PositiveIntegerField(db_index=True)
    mes = models.PositiveSmallIntegerField()  # 1–12
    elegivel = models.BooleanField(default=True)

    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["fornecedor", "ano", "mes"],
                name="uniq_forn_ecivil_elegibilidade",
            ),
        ]
        indexes = [
            models.Index(fields=["ano", "mes"], name="idx_eleg_ano_mes"),
        ]
        verbose_name = "Elegibilidade mensal (snapshot)"
        verbose_name_plural = "Elegibilidades mensais (snapshots)"

    def __str__(self):
        return f"{self.fornecedor_id} · {self.mes:02d}/{self.ano} → {self.elegivel}"


class FornecedorResponsavelHistorico(models.Model):
    """Histórico de mudanças de responsáveis (auditoria)."""

    fornecedor = models.ForeignKey(
        Fornecedor,
        on_delete=models.CASCADE,
        related_name="historico_responsaveis",
    )
    gestor = models.ForeignKey(
        PerfilUsuario,
        on_delete=models.PROTECT,
        related_name="+",
        null=True,
        blank=True,
    )
    fiscal = models.ForeignKey(
        PerfilUsuario,
        on_delete=models.PROTECT,
        related_name="+",
        null=True,
        blank=True,
    )
    alterado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )
    alterado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["fornecedor"], name="idx_hist_resp_forn"),
            models.Index(fields=["alterado_em"], name="idx_hist_resp_data"),
        ]
        ordering = ["-alterado_em"]
        verbose_name = "Histórico de responsável"
        verbose_name_plural = "Histórico de responsáveis"


# --- Templates de e-mail ----------------------------------------------------


class EmailTemplate(models.Model):
    """Texto reutilizável para lembretes por e-mail (envio global).

    Só existe envio com mensagem idêntica: o mesmo assunto e o mesmo HTML para
    todos os responsáveis. Não use trechos que dependam de pessoa ou fornecedor
    específico; em conteúdos legados, marcadores do tipo chaves duplas são
    ignorados (substituídos por vazio) no envio.
    """

    nome = models.CharField(max_length=120, unique=True)
    assunto = models.CharField(max_length=255)
    corpo_html = models.TextField()
    ativo = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Template de e-mail"
        verbose_name_plural = "Templates de e-mail"

    def __str__(self):
        return self.nome


# --- Agendamentos -----------------------------------------------------------


class AgendamentoNotificacao(models.Model):
    """Agendamento configurado pelo ADMIN para envio de notificações.

    Sempre envia a **mesma mensagem** (template) para todos os gestores e fiscais
    delegados em `FornecedorResponsavel`. O campo `fornecedor` é opcional e serve
    apenas para identificar o agendamento na listagem.

    `data_envio` unifica data e hora (TIMESTAMP). O worker busca agendamentos
    com `ativo=True` e `data_envio <= NOW()` e os processa.
    """

    fornecedor = models.ForeignKey(
        Fornecedor,
        on_delete=models.CASCADE,
        related_name="agendamentos_notificacao",
        null=True,
        blank=True,
    )
    tipo = models.CharField(
        max_length=20,
        choices=TipoNotificacao.choices,
        default=TipoNotificacao.LEMBRETE,
    )
    data_envio = models.DateTimeField()
    tipo_recorrencia = models.CharField(
        max_length=10,
        choices=TipoRecorrencia.choices,
        default=TipoRecorrencia.UNICO,
    )
    template = models.ForeignKey(
        EmailTemplate,
        on_delete=models.PROTECT,
        related_name="agendamentos",
    )
    ativo = models.BooleanField(default=True)
    criado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="agendamentos_criados",
    )
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        # Índices obrigatórios (performance do worker).
        indexes = [
            models.Index(fields=["data_envio"], name="idx_agend_data_envio"),
            models.Index(fields=["ativo"], name="idx_agend_ativo"),
            models.Index(
                fields=["ativo", "data_envio"], name="idx_agend_ativo_data"
            ),
            models.Index(fields=["fornecedor"], name="idx_agend_fornecedor"),
        ]
        verbose_name = "Agendamento de notificação"
        verbose_name_plural = "Agendamentos de notificação"

    def __str__(self):
        ref = self.fornecedor.nome_fantasia if self.fornecedor_id else "Todos"
        return f"{ref} | {self.tipo} @ {self.data_envio:%d/%m/%Y %H:%M}"


# --- Registro de envios ------------------------------------------------------


class NotificacaoEnviada(models.Model):
    """Registro de cada e-mail efetivamente enviado.

    Serve como idempotência/dedup. A constraint única
    (usuario, fornecedor, tipo, data_envio) garante que um mesmo e-mail
    não seja registrado duas vezes para a mesma janela de agendamento.
    """

    usuario = models.ForeignKey(
        PerfilUsuario,
        on_delete=models.PROTECT,
        related_name="notificacoes_recebidas",
    )
    fornecedor = models.ForeignKey(
        Fornecedor,
        on_delete=models.PROTECT,
        related_name="notificacoes",
        null=True,
        blank=True,
    )
    tipo = models.CharField(max_length=20, choices=TipoNotificacao.choices)
    data_envio = models.DateTimeField()
    agendamento = models.ForeignKey(
        AgendamentoNotificacao,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="envios",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["usuario", "fornecedor", "tipo", "data_envio"],
                name="uq_notif_dedup",
                condition=models.Q(fornecedor__isnull=False),
            ),
            models.UniqueConstraint(
                fields=["usuario", "agendamento", "tipo", "data_envio"],
                name="uq_notif_dedup_consolidado",
                condition=models.Q(fornecedor__isnull=True) & models.Q(agendamento__isnull=False),
            ),
        ]
        indexes = [
            models.Index(
                fields=["usuario", "fornecedor"],
                name="idx_notif_user_forn",
            ),
            models.Index(fields=["tipo"], name="idx_notif_tipo"),
            models.Index(fields=["data_envio"], name="idx_notif_data"),
        ]
        verbose_name = "Notificação enviada"
        verbose_name_plural = "Notificações enviadas"

    def __str__(self):
        if self.fornecedor_id:
            return f"{self.usuario_id} <- {self.fornecedor_id} ({self.tipo})"
        return f"{self.usuario_id} <- consolidado #{self.agendamento_id} ({self.tipo})"


# --- Fila interna para processamento assíncrono -----------------------------


class StatusFila(models.TextChoices):
    PENDENTE = "PENDENTE", "Pendente"
    PROCESSANDO = "PROCESSANDO", "Processando"
    ENVIADO = "ENVIADO", "Enviado"
    ERRO = "ERRO", "Erro"
    DESCARTADO = "DESCARTADO", "Descartado"


class FilaEmail(models.Model):
    """Fila persistida (tabela) para envio assíncrono.

    Regra crítica: a requisição principal NUNCA envia e-mail. Ela apenas
    enfileira aqui. O worker (management command `processar_notificacoes`)
    consome esta fila com retry e registra sucesso em NotificacaoEnviada.
    """

    MAX_TENTATIVAS_PADRAO = 3

    agendamento = models.ForeignKey(
        AgendamentoNotificacao,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="itens_fila",
    )
    destinatario = models.ForeignKey(
        PerfilUsuario,
        on_delete=models.PROTECT,
        related_name="emails_enfileirados",
    )
    fornecedor = models.ForeignKey(
        Fornecedor,
        on_delete=models.PROTECT,
        related_name="emails_enfileirados",
        null=True,
        blank=True,
    )
    tipo = models.CharField(max_length=20, choices=TipoNotificacao.choices)

    email_destino = models.EmailField()
    assunto = models.CharField(max_length=255)
    corpo_html = models.TextField()

    data_referencia = models.DateTimeField(
        help_text="Data do agendamento que originou o envio (usada para dedup).",
    )

    status = models.CharField(
        max_length=15,
        choices=StatusFila.choices,
        default=StatusFila.PENDENTE,
        db_index=True,
    )
    tentativas = models.PositiveIntegerField(default=0)
    max_tentativas = models.PositiveIntegerField(default=MAX_TENTATIVAS_PADRAO)
    ultimo_erro = models.TextField(blank=True, null=True)

    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)
    enviado_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["status"], name="idx_fila_status"),
            models.Index(
                fields=["status", "criado_em"], name="idx_fila_status_data"
            ),
            models.Index(
                fields=["destinatario", "fornecedor", "tipo", "data_referencia"],
                name="idx_fila_dedup",
            ),
        ]
        verbose_name = "E-mail na fila"
        verbose_name_plural = "Fila de e-mails"

    def marcar_enviado(self):
        self.status = StatusFila.ENVIADO
        self.enviado_em = timezone.now()
        self.save(update_fields=["status", "enviado_em", "atualizado_em"])

    def marcar_erro(self, mensagem: str):
        self.tentativas += 1
        self.ultimo_erro = (mensagem or "")[:2000]
        if self.tentativas >= self.max_tentativas:
            self.status = StatusFila.ERRO
        else:
            self.status = StatusFila.PENDENTE
        self.save(
            update_fields=[
                "status",
                "tentativas",
                "ultimo_erro",
                "atualizado_em",
            ]
        )
