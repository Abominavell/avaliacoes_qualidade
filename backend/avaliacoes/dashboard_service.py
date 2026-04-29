"""
Métricas agregadas do dashboard de avaliações de fornecedores.

Taxa de satisfação (regra de negócio):
  1) Somar as pontuações CT-81 de todas as avaliações no período.
  2) Dividir pelo número de avaliações (média aritmética das notas brutas).
  3) Converter para %: (média / 2600) × 100.

Filtros de data usam intervalos com fuso do Django (evita erro de ano/mês em UTC).

Regras:
  - **Conjunto analisado:** somente avaliações com ``status='APROVADO'`` (homologadas pelo gestor).
  - **Histórico das notas** (média, classificações, série mensal, totais): essas avaliações no período por
    ``data_criacao``, independentemente da flag de elegibilidade atual.
  - **Cobertura "elegíveis avaliados / total elegível":** usa ``FornecedorElegibilidadeMensal``
    (snapshot gravado quando o vínculo é salvo) para cada ano/mês civil; sem linha faz-se fallback
    ao vínculo atual. O total elegível no recorte são os com ``elegivel`` na união dos meses
    filtrados; os avaliados são aqueles que têm avaliação no período **e** estavam elegíveis no
    mês da criação da avaliação. **Período total:** conjunto = vínculos com flag ativa hoje.
"""
from __future__ import annotations

import calendar
import datetime as dt
from dataclasses import dataclass
from typing import Any

from django.db.models import (
    Case,
    CharField,
    Count,
    F,
    FloatField,
    IntegerField,
    Q,
    Sum,
    Value,
    When,
)
from django.db.models.functions import ExtractYear, TruncMonth
from django.db.models.expressions import ExpressionWrapper
from django.utils import timezone

from notificacoes.elegibilidade_dashboard import (
    fornecedor_ids_elegiveis_uniao_meses,
    fornecedores_avaliados_elegiveis_por_snapshot,
)
from notificacoes.models import FornecedorResponsavel

from .models import AvaliacaoFornecedor


def _qs_responsavel_vinculo_mes_ativo():
    """Registros de Vínculos atuais com flag mensal ligada."""
    return FornecedorResponsavel.objects.filter(ativo_avaliacao_mes_corrente=True)


def _qs_avaliacoes_dashboard():
    """Apenas avaliações aprovadas — base das métricas consolidadas."""
    return AvaliacaoFornecedor.objects.filter(status="APROVADO")

# Mesmos pesos do modelo + soma máxima se todos os itens forem 100.
MAX_PONTUACAO = 2600.0
META_SATISFACAO_PERCENTUAL = 75.0
LIMIAR_PONTUACAO_META = MAX_PONTUACAO * (META_SATISFACAO_PERCENTUAL / 100.0)

# Ordem e rótulos no dashboard (4 faixas; pontuação 0 entra em Insatisfatório, sem categoria apartada).
ORDEM_CLASSIFICACAO_CT81: tuple[tuple[str, str], ...] = (
    ("INSATISFATÓRIO", "Insatisfatório"),
    ("SATISFATÓRIO COM RESTRIÇÕES", "Satisfatório com restrições"),
    ("SATISFATÓRIO", "Satisfatório"),
    ("EXCELENTE", "Excelente"),
)


def _annotate_classificacao_ct81(qs):
    """Faixas CT-81 como no relatório; 0 pontos conta como Insatisfatório para o agrupamento do dashboard."""
    pontos_tot = ExpressionWrapper(_pontos_expr(), output_field=IntegerField())
    return qs.annotate(p_ct81=pontos_tot).annotate(
        classificacao_ct81=Case(
            When(p_ct81__lte=1000, then=Value("INSATISFATÓRIO")),
            When(p_ct81__lte=1299, then=Value("SATISFATÓRIO COM RESTRIÇÕES")),
            When(p_ct81__lte=2000, then=Value("SATISFATÓRIO")),
            When(p_ct81__lte=2600, then=Value("EXCELENTE")),
            default=Value("EXCELENTE"),
            output_field=CharField(max_length=40),
        )
    )


MESES_PT = (
    "Jan",
    "Fev",
    "Mar",
    "Abr",
    "Mai",
    "Jun",
    "Jul",
    "Ago",
    "Set",
    "Out",
    "Nov",
    "Dez",
)


def _pontos_expr():
    return (
        F("ct81_a1") * 7
        + F("ct81_a2") * 7
        + F("ct81_a3") * 5
        + F("ct81_b1") * 3
        + F("ct81_b2") * 3
        + F("ct81_c1")
    )


def _percentual_nota_expr():
    return ExpressionWrapper(
        _pontos_expr() * 100.0 / MAX_PONTUACAO,
        output_field=FloatField(),
    )


@dataclass
class FiltroPeriodo:
    """Representação do filtro para a resposta da API."""

    periodo_total: bool
    ano: int | None
    meses: list[int]


def _limites_fuso():
    return timezone.get_current_timezone()


def _aware(d: dt.datetime) -> dt.datetime:
    tz = _limites_fuso()
    if timezone.is_naive(d):
        return timezone.make_aware(d, tz)
    return d


def _intervalo_ano_civil(ano: int) -> tuple[dt.datetime, dt.datetime]:
    ini = _aware(dt.datetime(ano, 1, 1, 0, 0, 0))
    fim = _aware(dt.datetime(ano, 12, 31, 23, 59, 59, 999999))
    return ini, fim


def _intervalo_mes(ano: int, mes: int) -> tuple[dt.datetime, dt.datetime]:
    _, ultimo = calendar.monthrange(ano, mes)
    ini = _aware(dt.datetime(ano, mes, 1, 0, 0, 0))
    fim = _aware(dt.datetime(ano, mes, ultimo, 23, 59, 59, 999999))
    return ini, fim


def _aplicar_filtro_temporal(qs, ano: int | None, meses: list[int]):
    """Restringe `data_criacao` com intervalos no fuso configurado."""
    if ano is None and not meses:
        return qs
    if ano is not None and meses:
        qfilt = Q()
        for mes in meses:
            ini, fim = _intervalo_mes(ano, mes)
            qfilt |= Q(data_criacao__gte=ini, data_criacao__lte=fim)
        return qs.filter(qfilt)
    if ano is not None:
        ini, fim = _intervalo_ano_civil(ano)
        return qs.filter(data_criacao__gte=ini, data_criacao__lte=fim)
    if meses:
        ano_f = timezone.now().year
        qfilt = Q()
        for mes in meses:
            ini, fim = _intervalo_mes(ano_f, mes)
            qfilt |= Q(data_criacao__gte=ini, data_criacao__lte=fim)
        return qs.filter(qfilt)
    return qs


def _label_mes(dt) -> str:
    if dt is None:
        return ""
    return f"{MESES_PT[dt.month - 1]}/{dt.year}"


def construir_payload(
    ano: int | None = None,
    meses: list[int] | None = None,
) -> dict[str, Any]:
    """
    Calcula todos os KPIs e séries para o dashboard.

    - Período total: nem `ano` nem `meses` (lista vazia).
    - Só ano: todo o ano civil.
    - Ano + meses: meses específicos daquele ano.
    """
    meses = [m for m in (meses or []) if 1 <= m <= 12]
    meses = sorted(set(meses))

    if ano is None and meses:
        ano = timezone.now().year

    filt = FiltroPeriodo(
        periodo_total=(ano is None and not meses),
        ano=ano,
        meses=meses,
    )

    vinculos_mes_ok = _qs_responsavel_vinculo_mes_ativo()

    # Histórico de notas: período só por data de criação (apenas aprovadas).
    qs = _aplicar_filtro_temporal(_qs_avaliacoes_dashboard(), ano, meses)

    avaliados_elegiveis_snapshot = fornecedores_avaliados_elegiveis_por_snapshot(qs)

    if filt.periodo_total:
        elegiveis_conjunto = set(
            vinculos_mes_ok.values_list("fornecedor_id", flat=True),
        )
    elif ano is not None and meses:
        elegiveis_conjunto = fornecedor_ids_elegiveis_uniao_meses(ano, meses)
    elif ano is not None:
        elegiveis_conjunto = fornecedor_ids_elegiveis_uniao_meses(ano, list(range(1, 13)))
    else:
        elegiveis_conjunto = set(
            vinculos_mes_ok.values_list("fornecedor_id", flat=True),
        )

    total_fornecedores_ativos = len(elegiveis_conjunto)
    fornecedores_avaliados = len(elegiveis_conjunto & avaliados_elegiveis_snapshot)
    fornecedores_ativos_nao_avaliados = len(elegiveis_conjunto - avaliados_elegiveis_snapshot)

    total_avaliacoes = qs.count()

    pct_fornecedores_avaliados = (
        round(100.0 * fornecedores_avaliados / total_fornecedores_ativos, 2)
        if total_fornecedores_ativos
        else 0.0
    )

    pontos_wrapped = ExpressionWrapper(_pontos_expr(), output_field=IntegerField())
    qs_anot = qs.annotate(pct=_percentual_nota_expr())
    soma_agg = qs.aggregate(soma_pontos=Sum(pontos_wrapped), n=Count("id"))
    n_av = int(soma_agg["n"] or 0)
    soma = int(soma_agg["soma_pontos"] or 0)
    if n_av > 0:
        media_pontos = soma / float(n_av)
        taxa_satisfacao = round(media_pontos / MAX_PONTUACAO * 100.0, 2)
    else:
        media_pontos = 0.0
        taxa_satisfacao = 0.0

    avaliacoes_acima_meta = qs_anot.filter(
        pct__gte=META_SATISFACAO_PERCENTUAL
    ).count()
    avaliacoes_abaixo_meta = max(0, total_avaliacoes - avaliacoes_acima_meta)

    pct_avaliacoes_acima_meta = (
        round(100.0 * avaliacoes_acima_meta / total_avaliacoes, 2)
        if total_avaliacoes
        else 0.0
    )

    contagens_cls = {
        row["classificacao_ct81"]: row["quantidade"]
        for row in (
            _annotate_classificacao_ct81(qs)
            .values("classificacao_ct81")
            .annotate(quantidade=Count("id"))
        )
    }
    por_classificacao = [
        {
            "chave": chave,
            "label": etiqueta,
            "quantidade": int(contagens_cls.get(chave, 0)),
        }
        for chave, etiqueta in ORDEM_CLASSIFICACAO_CT81
    ]

    barra_classificacao = [
        {"name": row["label"], "value": row["quantidade"]}
        for row in por_classificacao
    ]

    pizza_avaliados = [
        {
            "name": "Elegíveis com avaliação no período",
            "value": fornecedores_avaliados,
        },
        {
            "name": "Elegíveis sem avaliação no período",
            "value": fornecedores_ativos_nao_avaliados,
        },
    ]

    barra_meta = [
        {"name": "Acima da meta (≥75%)", "value": avaliacoes_acima_meta},
        {"name": "Abaixo da meta (<75%)", "value": avaliacoes_abaixo_meta},
    ]

    linha_mensal: list[dict[str, Any]] = []
    tz = _limites_fuso()
    monthly = (
        qs.annotate(mes_trunc=TruncMonth("data_criacao", tzinfo=tz))
        .values("mes_trunc")
        .annotate(total=Count("id"))
        .order_by("mes_trunc")
    )
    for row in monthly:
        m = row["mes_trunc"]
        if m is None:
            continue
        label = _label_mes(m)
        if hasattr(m, "date"):
            chave = m.date().isoformat()
        else:
            chave = str(m)
        linha_mensal.append(
            {
                "periodo": chave,
                "label": label,
                "total": row["total"],
            }
        )

    # Anos que possuem avaliações aprovadas (filtro ano no front)
    anos_qs = (
        _qs_avaliacoes_dashboard()
        .annotate(y=ExtractYear("data_criacao"))
        .values_list("y", flat=True)
        .distinct()
        .order_by("y")
    )
    anos_disponiveis = list(anos_qs)

    ano_atual = timezone.now().year
    if ano_atual not in anos_disponiveis:
        anos_disponiveis.append(ano_atual)
    anos_disponiveis = sorted(set(anos_disponiveis))

    descricao_periodo = "Período total (avaliações aprovadas)"
    if ano is not None and meses:
        nomes_m = ", ".join(MESES_PT[m - 1] for m in meses)
        descricao_periodo = f"{nomes_m} de {ano}"
    elif ano is not None:
        descricao_periodo = f"Ano {ano}"

    return {
        "filtros": {
            "periodo_total": filt.periodo_total,
            "ano": ano,
            "meses": meses,
            "descricao_periodo": descricao_periodo,
        },
        "anos_disponiveis": anos_disponiveis,
        "totais": {
            "fornecedores_ativos": total_fornecedores_ativos,
            "fornecedores_ativos_nao_avaliados": fornecedores_ativos_nao_avaliados,
            "total_avaliacoes": total_avaliacoes,
            "fornecedores_avaliados_no_periodo": fornecedores_avaliados,
            "percentual_fornecedores_avaliados": pct_fornecedores_avaliados,
            "soma_notas_ct81": soma if n_av else 0,
            "media_pontos_ct81": round(media_pontos, 2) if n_av else 0.0,
            "taxa_satisfacao_percentual": taxa_satisfacao,
            "meta_satisfacao_percentual": META_SATISFACAO_PERCENTUAL,
            "avaliacoes_acima_meta": avaliacoes_acima_meta,
            "avaliacoes_abaixo_meta": avaliacoes_abaixo_meta,
            "percentual_avaliacoes_acima_meta": pct_avaliacoes_acima_meta,
            "por_classificacao": por_classificacao,
        },
        "graficos": {
            "pizza_avaliados": pizza_avaliados,
            "barra_meta": barra_meta,
            "barra_classificacao": barra_classificacao,
            "linha_mensal": linha_mensal,
        },
    }
