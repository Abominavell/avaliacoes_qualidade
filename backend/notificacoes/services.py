"""
Camada de serviços do módulo de notificações.

Centraliza regras de negócio: atualização de responsáveis (com transação e
auditoria), composição/enfileiramento de e-mails (sem I/O SMTP) e cálculo
da próxima data de recorrência.

Envio efetivo de SMTP vive em `worker.py` e é executado pelo management
command `processar_notificacoes`.
"""
from __future__ import annotations

import logging
import re
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from fornecedores.models import Fornecedor
from usuarios.models import PerfilUsuario

from .models import (
    AgendamentoNotificacao,
    EmailTemplate,
    FilaEmail,
    FornecedorResponsavel,
    FornecedorResponsavelHistorico,
    NotificacaoEnviada,
    StatusFila,
    TipoRecorrencia,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Responsáveis por fornecedor
# ---------------------------------------------------------------------------


class ResponsavelInvalidoError(Exception):
    """Erro de validação ao delegar responsáveis."""


@transaction.atomic
def definir_responsaveis(
    fornecedor_id: int,
    gestor_id: int,
    fiscal_id: int,
    *,
    ativo_avaliacao_mes_corrente: bool | None = None,
    alterado_por=None,
) -> FornecedorResponsavel:
    """Define/atualiza gestor e fiscal de um fornecedor.

    Regras:
      - Ambos obrigatórios.
      - Devem estar ATIVOS.
      - gestor e fiscal PODEM ser a mesma pessoa (em fornecedores menores é
        comum um único responsável acumular os dois papéis).
      - Registra histórico a cada alteração.
      - Tudo em uma única transação.
    """
    if not gestor_id or not fiscal_id:
        raise ResponsavelInvalidoError(
            "É obrigatório informar 1 gestor e 1 fiscal."
        )

    fornecedor = Fornecedor.objects.select_for_update().get(pk=fornecedor_id)

    if int(gestor_id) == int(fiscal_id):
        # Mesma pessoa nos dois papéis: uma única trava/validação basta.
        gestor = PerfilUsuario.objects.select_for_update().get(pk=gestor_id)
        fiscal = gestor
        if not gestor.esta_ativo:
            raise ResponsavelInvalidoError(
                "O responsável selecionado está inativo e não pode ser vinculado."
            )
    else:
        gestor = PerfilUsuario.objects.select_for_update().get(pk=gestor_id)
        fiscal = PerfilUsuario.objects.select_for_update().get(pk=fiscal_id)

        for papel, perfil in (("gestor", gestor), ("fiscal", fiscal)):
            if not perfil.esta_ativo:
                raise ResponsavelInvalidoError(
                    f"O {papel} selecionado está inativo e não pode ser vinculado."
                )

    inicial_flag = (
        True if ativo_avaliacao_mes_corrente is None else ativo_avaliacao_mes_corrente
    )

    responsavel, _ = FornecedorResponsavel.objects.select_for_update().get_or_create(
        fornecedor=fornecedor,
        defaults={
            "gestor": gestor,
            "fiscal": fiscal,
            "criado_por": alterado_por if getattr(alterado_por, "is_authenticated", False) else None,
            "ativo_avaliacao_mes_corrente": inicial_flag,
        },
    )

    mudou = (
        responsavel.gestor_id != gestor.id
        or responsavel.fiscal_id != fiscal.id
    )

    responsavel.gestor = gestor
    responsavel.fiscal = fiscal
    if ativo_avaliacao_mes_corrente is not None:
        responsavel.ativo_avaliacao_mes_corrente = ativo_avaliacao_mes_corrente
    if getattr(alterado_por, "is_authenticated", False) and not responsavel.criado_por_id:
        responsavel.criado_por = alterado_por
    responsavel.save()

    if mudou:
        FornecedorResponsavelHistorico.objects.create(
            fornecedor=fornecedor,
            gestor=gestor,
            fiscal=fiscal,
            alterado_por=alterado_por if getattr(alterado_por, "is_authenticated", False) else None,
        )

    return responsavel


# ---------------------------------------------------------------------------
# Template / composição de e-mail
# ---------------------------------------------------------------------------


_VARIAVEIS_SUPORTADAS = (
    "nome",
    "fornecedor",
    "fornecedores",
    "fornecedores_lista",
)

_padrao_variavel = re.compile(r"{{\s*(\w+)\s*}}")


def renderizar_template(texto: str, contexto: dict) -> str:
    """Substitui {{variavel}} por valores do contexto (inóquas quando faltar)."""
    def _repl(match):
        chave = match.group(1).lower()
        return str(contexto.get(chave, "")) if chave in _VARIAVEIS_SUPORTADAS else match.group(0)

    return _padrao_variavel.sub(_repl, texto or "")


def montar_mensagem_global_identica(template: EmailTemplate) -> tuple[str, str]:
    """Mesma mensagem para todos: assunto e corpo iguais; variáveis viram vazias."""
    vazio = {k: "" for k in _VARIAVEIS_SUPORTADAS}
    return (
        renderizar_template(template.assunto, vazio),
        renderizar_template(template.corpo_html, vazio),
    )


# ---------------------------------------------------------------------------
# Enfileiramento (chamado pelo worker, NUNCA pela request)
# ---------------------------------------------------------------------------


def _ja_enviado_consolidado(
    destinatario_id, agendamento_id, tipo, data_envio
) -> bool:
    return NotificacaoEnviada.objects.filter(
        usuario_id=destinatario_id,
        agendamento_id=agendamento_id,
        tipo=tipo,
        data_envio=data_envio,
        fornecedor__isnull=True,
    ).exists()


def _ja_enfileirado_consolidado(
    destinatario_id, agendamento_id, tipo, data_referencia
) -> bool:
    return FilaEmail.objects.filter(
        destinatario_id=destinatario_id,
        agendamento_id=agendamento_id,
        tipo=tipo,
        data_referencia=data_referencia,
        fornecedor__isnull=True,
        status__in=[StatusFila.PENDENTE, StatusFila.PROCESSANDO, StatusFila.ENVIADO],
    ).exists()


def _enfileirar_mensagem_global(agendamento: AgendamentoNotificacao) -> int:
    """Uma mesma mensagem (template) para todos os gestores e fiscais delegados."""
    vinculos = FornecedorResponsavel.objects.select_related(
        "fornecedor", "gestor__user", "fiscal__user"
    )

    ids_destinatarios: set[int] = set()
    for r in vinculos:
        if not r.ativo_avaliacao_mes_corrente:
            continue
        if r.gestor_id:
            ids_destinatarios.add(r.gestor_id)
        if r.fiscal_id:
            ids_destinatarios.add(r.fiscal_id)

    if not ids_destinatarios:
        logger.warning(
            "Agendamento id=%s: nenhum gestor/fiscal em FornecedorResponsavel; "
            "nada a enfileirar. Configure em Admin → Delegação de responsáveis.",
            agendamento.pk,
        )
        _avancar_recorrencia(agendamento)
        return 0

    template = agendamento.template
    assunto, corpo = montar_mensagem_global_identica(template)
    data_referencia = agendamento.data_envio
    ag_id = agendamento.id
    tipo = agendamento.tipo

    enfileirados = 0
    for perfil_id in sorted(ids_destinatarios):
        destinatario = (
            PerfilUsuario.objects.select_related("user")
            .filter(pk=perfil_id)
            .first()
        )
        if not destinatario or not destinatario.esta_ativo:
            continue
        email = destinatario.email_contato
        if not email:
            continue

        if _ja_enviado_consolidado(
            destinatario.id, ag_id, tipo, data_referencia
        ):
            continue
        if _ja_enfileirado_consolidado(
            destinatario.id, ag_id, tipo, data_referencia
        ):
            continue

        FilaEmail.objects.create(
            agendamento=agendamento,
            destinatario=destinatario,
            fornecedor=None,
            tipo=tipo,
            email_destino=email,
            assunto=assunto,
            corpo_html=corpo,
            data_referencia=data_referencia,
        )
        enfileirados += 1

    if enfileirados == 0:
        logger.warning(
            "Agendamento id=%s: %s perfil(is) elegível(is), mas nenhum e-mail "
            "enfileirado (User.email vazio, inativos ou já enviado/enfileirado).",
            agendamento.pk,
            len(ids_destinatarios),
        )

    _avancar_recorrencia(agendamento)
    return enfileirados


@transaction.atomic
def enfileirar_agendamento(agendamento: AgendamentoNotificacao) -> int:
    """Enfileira a mesma mensagem (template) para todos os gestores e fiscais delegados."""
    # Trava o agendamento para evitar processamento concorrente
    agendamento = AgendamentoNotificacao.objects.select_for_update().get(
        pk=agendamento.pk
    )

    if not agendamento.ativo:
        return 0

    return _enfileirar_mensagem_global(agendamento)


def _avancar_recorrencia(agendamento: AgendamentoNotificacao) -> None:
    if agendamento.tipo_recorrencia == TipoRecorrencia.UNICO:
        agendamento.ativo = False
        agendamento.save(update_fields=["ativo", "atualizado_em"])
        return

    atual = agendamento.data_envio
    if agendamento.tipo_recorrencia == TipoRecorrencia.DIARIO:
        proxima = atual + timedelta(days=1)
    elif agendamento.tipo_recorrencia == TipoRecorrencia.SEMANAL:
        proxima = atual + timedelta(weeks=1)
    elif agendamento.tipo_recorrencia == TipoRecorrencia.MENSAL:
        proxima = _somar_meses(atual, 1)
    else:
        proxima = atual

    # Pula janelas atrasadas: avança até ficar no futuro.
    agora = timezone.now()
    while proxima <= agora:
        if agendamento.tipo_recorrencia == TipoRecorrencia.DIARIO:
            proxima = proxima + timedelta(days=1)
        elif agendamento.tipo_recorrencia == TipoRecorrencia.SEMANAL:
            proxima = proxima + timedelta(weeks=1)
        elif agendamento.tipo_recorrencia == TipoRecorrencia.MENSAL:
            proxima = _somar_meses(proxima, 1)
        else:
            break

    agendamento.data_envio = proxima
    agendamento.save(update_fields=["data_envio", "atualizado_em"])


def _somar_meses(dt, meses: int):
    ano = dt.year + (dt.month - 1 + meses) // 12
    mes = (dt.month - 1 + meses) % 12 + 1
    # Ajusta dia para fim de mês quando necessário
    dia = min(dt.day, _ultimo_dia_mes(ano, mes))
    return dt.replace(year=ano, month=mes, day=dia)


def _ultimo_dia_mes(ano: int, mes: int) -> int:
    if mes == 12:
        return 31
    from calendar import monthrange
    return monthrange(ano, mes)[1]
