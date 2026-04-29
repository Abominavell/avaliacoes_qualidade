"""
Worker de notificações.

Fluxo:
  1) Coleta agendamentos com `ativo=True` e `data_envio <= NOW()` e
     enfileira itens em FilaEmail (via service `enfileirar_agendamento`).
  2) Processa a fila: envia e-mails pendentes, aplica retry (mínimo 3
     tentativas), registra em NotificacaoEnviada (dedup) e loga erros.

Este módulo é stateless: pode ser chamado por um management command em
loop, por um cron job ou por um worker de fila externo.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

from django.core.mail import EmailMultiAlternatives
from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import (
    AgendamentoNotificacao,
    FilaEmail,
    NotificacaoEnviada,
    StatusFila,
)
from .services import enfileirar_agendamento

logger = logging.getLogger("notificacoes.worker")


@dataclass
class ResultadoCiclo:
    agendamentos_processados: int
    itens_enfileirados: int
    emails_enviados: int
    emails_falhos: int

    def as_dict(self):
        return {
            "agendamentos_processados": self.agendamentos_processados,
            "itens_enfileirados": self.itens_enfileirados,
            "emails_enviados": self.emails_enviados,
            "emails_falhos": self.emails_falhos,
        }


def coletar_agendamentos_vencidos() -> int:
    """Converte agendamentos vencidos em itens de fila.

    Retorna quantidade total de itens enfileirados.
    """
    agora = timezone.now()
    agendamentos = AgendamentoNotificacao.objects.filter(
        ativo=True,
        data_envio__lte=agora,
    ).select_related("fornecedor", "template").order_by("data_envio")

    total_enfileirados = 0
    total_processados = 0
    for agendamento in agendamentos:
        try:
            total_enfileirados += enfileirar_agendamento(agendamento)
            total_processados += 1
        except Exception:
            logger.exception(
                "Erro enfileirando agendamento id=%s", agendamento.pk
            )
    return total_enfileirados, total_processados


def processar_fila(limite: int = 50) -> tuple[int, int]:
    """Envia emails pendentes na fila.

    Retorna (enviados, falhos).
    """
    pendentes = list(
        FilaEmail.objects.filter(
            status__in=[StatusFila.PENDENTE],
        ).order_by("criado_em")[:limite]
    )

    enviados = 0
    falhos = 0

    for item in pendentes:
        try:
            # Trava o item para impedir processamento concorrente.
            with transaction.atomic():
                item_locked = (
                    FilaEmail.objects.select_for_update(skip_locked=True)
                    .filter(pk=item.pk, status=StatusFila.PENDENTE)
                    .first()
                )
                if not item_locked:
                    continue
                item_locked.status = StatusFila.PROCESSANDO
                item_locked.save(update_fields=["status", "atualizado_em"])
                item = item_locked
        except Exception:
            logger.exception("Erro ao travar item id=%s", item.pk)
            continue

        try:
            _enviar_email(item)
            _registrar_envio(item)
            item.marcar_enviado()
            enviados += 1
        except Exception as exc:  # noqa: BLE001
            logger.exception(
                "Falha ao enviar e-mail id=%s para %s",
                item.pk,
                item.email_destino,
            )
            item.marcar_erro(str(exc))
            falhos += 1

    return enviados, falhos


def executar_ciclo(limite: int = 50) -> ResultadoCiclo:
    """Executa um ciclo completo: coleta + processamento."""
    itens_enfileirados, agendamentos_proc = coletar_agendamentos_vencidos()
    enviados, falhos = processar_fila(limite=limite)
    return ResultadoCiclo(
        agendamentos_processados=agendamentos_proc,
        itens_enfileirados=itens_enfileirados,
        emails_enviados=enviados,
        emails_falhos=falhos,
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _enviar_email(item: FilaEmail) -> None:
    """Envia o e-mail via backend configurado em settings.

    Não verificamos novamente destinatário inativo aqui — a regra é aplicada
    no momento do enfileiramento; itens já na fila para um usuário que
    tenha sido inativado entre coleta e processamento serão descartados.
    """
    destinatario = item.destinatario
    if not destinatario or not destinatario.esta_ativo:
        item.status = StatusFila.DESCARTADO
        item.ultimo_erro = "Destinatário inativo no momento do envio."
        item.save(
            update_fields=["status", "ultimo_erro", "atualizado_em"]
        )
        raise RuntimeError("Destinatário inativo.")

    mensagem = EmailMultiAlternatives(
        subject=item.assunto,
        body="Este e-mail é em HTML. Abra em um cliente compatível.",
        to=[item.email_destino],
    )
    mensagem.attach_alternative(item.corpo_html, "text/html")
    mensagem.send(fail_silently=False)


def _registrar_envio(item: FilaEmail) -> None:
    """Registra envio com dedup via UniqueConstraint."""
    try:
        NotificacaoEnviada.objects.create(
            usuario=item.destinatario,
            fornecedor=item.fornecedor,
            tipo=item.tipo,
            data_envio=item.data_referencia,
            agendamento=item.agendamento,
        )
    except IntegrityError:
        # Outro worker já registrou o mesmo envio; não é erro.
        logger.info(
            "Envio duplicado ignorado: usuario=%s fornecedor=%s tipo=%s data=%s",
            item.destinatario_id,
            item.fornecedor_id,
            item.tipo,
            item.data_referencia,
        )
