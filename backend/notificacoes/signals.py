"""Snapshot mensal da flag ``ativo_avaliacao_mes_corrente`` (elegível na rodada)."""

from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from .models import FornecedorElegibilidadeMensal, FornecedorResponsavel


@receiver(post_save, sender=FornecedorResponsavel)
def registrar_elegibilidade_mensal_corrente(
    sender,
    instance: FornecedorResponsavel,
    **kwargs,
):
    """Registra/atualiza o mês corrente; meses passados ficam preservados."""
    now = timezone.now()
    ano, mes = now.year, now.month
    FornecedorElegibilidadeMensal.objects.update_or_create(
        fornecedor_id=instance.fornecedor_id,
        ano=ano,
        mes=mes,
        defaults={"elegivel": instance.ativo_avaliacao_mes_corrente},
    )
