"""Agregações de elegibilidade por mês para o dashboard de avaliações.

Usa ``FornecedorElegibilidadeMensal`` (snapshots gravados quando o vínculo é salvo) e faz
fallback para ``FornecedorResponsavel.ativo_avaliacao_mes_corrente`` quando não há linha
naquele mês (deploy antigo ou mês sem alteração gravada).
"""
from __future__ import annotations

from collections import defaultdict
from typing import Iterable

from django.db.models import QuerySet
from django.db.models.functions import ExtractMonth, ExtractYear

from avaliacoes.models import AvaliacaoFornecedor

from notificacoes.models import FornecedorElegibilidadeMensal, FornecedorResponsavel


def _mapa_snapshots(anomes: Iterable[tuple[int, int]]) -> dict[tuple[int, int, int], bool]:
    """Chave ``(fornecedor_id, ano, mes)`` → elegível."""
    por_ano: dict[int, set[int]] = defaultdict(set)
    for ano, mes in anomes:
        por_ano[ano].add(mes)
    out: dict[tuple[int, int, int], bool] = {}
    for ano, meses_set in por_ano.items():
        for r in FornecedorElegibilidadeMensal.objects.filter(
            ano=ano, mes__in=sorted(meses_set)
        ).iterator():
            out[(r.fornecedor_id, ano, r.mes)] = r.elegivel
    return out


def _fallback_responsavel() -> dict[int, bool]:
    return dict(
        FornecedorResponsavel.objects.values_list(
            "fornecedor_id", "ativo_avaliacao_mes_corrente"
        )
    )


def elegivel_no_mes_calendario(
    fornecedor_id: int,
    ano: int,
    mes: int,
    snaps: dict[tuple[int, int, int], bool],
    resp_fallback: dict[int, bool],
) -> bool:
    raw = snaps.get((fornecedor_id, ano, mes))
    if raw is not None:
        return bool(raw)
    return bool(resp_fallback.get(fornecedor_id, False))


def fornecedor_ids_elegiveis_uniao_meses(ano: int, meses: list[int]) -> set[int]:
    """Fornecedores com vínculo que aparecem como elegíveis em pelo menos um dos meses."""

    if not meses:
        return set()
    snaps = _mapa_snapshots([(ano, m) for m in meses])
    resp_fallback = _fallback_responsavel()
    vinculos = set(
        FornecedorResponsavel.objects.values_list("fornecedor_id", flat=True)
    )
    out: set[int] = set()
    for fid in vinculos:
        if any(
            elegivel_no_mes_calendario(fid, ano, mes, snaps, resp_fallback)
            for mes in meses
        ):
            out.add(fid)
    return out


def combos_ano_mes_em_qs(qs: QuerySet[AvaliacaoFornecedor]) -> set[tuple[int, int]]:
    """Distinct (ano, mês civil) das ``data_criacao`` no queryset."""
    rows = (
        qs.annotate(y=ExtractYear("data_criacao"), mo=ExtractMonth("data_criacao"))
        .values_list("y", "mo")
        .distinct()
    )
    return {(int(y), int(m)) for y, m in rows if y is not None and m is not None}


def fornecedores_avaliados_elegiveis_por_snapshot(
    qs: QuerySet[AvaliacaoFornecedor],
) -> set[int]:
    """Fornecedores distintos com ≥1 avaliação no ``qs`` cuja data cai em mês em que
    o snapshot (ou fallback) indica elegível na rodada."""

    combos = combos_ano_mes_em_qs(qs)
    if not combos:
        return set()
    snaps = _mapa_snapshots(combos)
    resp_fallback = _fallback_responsavel()
    vistos: set[int] = set()
    for fid, d in qs.values_list("fornecedor_id", "data_criacao"):
        # Localtime month/year (DB retorna aware)
        ano, mes = d.year, d.month
        if elegivel_no_mes_calendario(int(fid), ano, mes, snaps, resp_fallback):
            vistos.add(int(fid))
    return vistos
