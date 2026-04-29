"""
Testes do dashboard de avaliações e snapshots de elegibilidade mensal.

Valida:
  - gravação em ``FornecedorElegibilidadeMensal`` ao salvar ``FornecedorResponsavel``;
  - totais de avaliações no período (histórico) independentes da flag atual;
  - KPI elegíveis / cobertura com snapshot explícito no mês vs fallback no vínculo.
"""
from __future__ import annotations

import datetime as dt
from unittest import mock

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from avaliacoes.dashboard_service import construir_payload
from avaliacoes.models import AvaliacaoFornecedor
from contratos.models import Contrato
from fornecedores.models import Fornecedor
from notificacoes.models import (
    FornecedorElegibilidadeMensal,
    FornecedorResponsavel,
)
from usuarios.models import PerfilUsuario


def _make_aware(d: dt.datetime) -> dt.datetime:
    tz = timezone.get_current_timezone()
    if timezone.is_naive(d):
        return timezone.make_aware(d, tz)
    return d


def _agora_mai_2026():
    """Simula que a desmarcação ocorre em maio (não sobrescreve snapshot de abril)."""
    return _make_aware(dt.datetime(2026, 5, 12, 14, 30, 0))


class DashboardElegibilidadeTests(TestCase):
    """Cenários com 3 fornecedores e avaliações em abril/2026."""

    def setUp(self):
        self.seq = 0

    def _cpf(self) -> str:
        self.seq += 1
        return f"{self.seq:011d}"

    def _cnpj(self) -> str:
        self.seq += 1
        return f"{self.seq:02d}.000.000/0001-00"

    def _criar_perfil(self, label: str) -> tuple[User, PerfilUsuario]:
        u = User.objects.create_user(username=f"t_{label}_{self.seq}", password="test")
        p = PerfilUsuario.objects.create(
            user=u,
            nome_completo=f"Nome {label}",
            cpf=self._cpf(),
            perfil=PerfilUsuario.PERFIL_USUARIO,
        )
        return u, p

    def _criar_fornecedor(self, nome: str) -> Fornecedor:
        return Fornecedor.objects.create(
            nome_fantasia=nome,
            cnpj=self._cnpj(),
        )

    def _criar_vinculo(
        self,
        fornecedor: Fornecedor,
        gestor: PerfilUsuario,
        fiscal: PerfilUsuario,
        *,
        ativo_mes: bool = True,
    ) -> FornecedorResponsavel:
        return FornecedorResponsavel.objects.create(
            fornecedor=fornecedor,
            gestor=gestor,
            fiscal=fiscal,
            ativo_avaliacao_mes_corrente=ativo_mes,
        )

    def _criar_avaliacao(
        self,
        *,
        avaliador: User,
        fornecedor: Fornecedor,
        contrato: Contrato,
        data_criacao,
    ) -> AvaliacaoFornecedor:
        a = AvaliacaoFornecedor.objects.create(
            avaliador=avaliador,
            fornecedor=fornecedor,
            contrato=contrato,
            fiscal_contrato="Fiscal teste",
            periodo_inicio=dt.date(2026, 4, 1),
            periodo_fim=dt.date(2026, 4, 30),
            status="APROVADO",
            ct81_a1=100,
            ct81_a2=100,
            ct81_a3=100,
            ct81_b1=100,
            ct81_b2=100,
            ct81_c1=100,
        )
        AvaliacaoFornecedor.objects.filter(pk=a.pk).update(data_criacao=data_criacao)
        return AvaliacaoFornecedor.objects.get(pk=a.pk)

    def _seed_snapshots_abril_2026(self, fornecedores: list[Fornecedor], elegivel: bool):
        """Simula histórico gravado para abril (antes de mexer na flag atual)."""
        for f in fornecedores:
            FornecedorElegibilidadeMensal.objects.update_or_create(
                fornecedor=f,
                ano=2026,
                mes=4,
                defaults={"elegivel": elegivel},
            )

    # ------------------------------------------------------------------

    def test_signal_grava_snapshot_ao_criar_vinculo(self):
        _, gestor = self._criar_perfil("g")
        _, fiscal = self._criar_perfil("f")
        fornecedor = self._criar_fornecedor("F A")
        self._criar_vinculo(fornecedor, gestor, fiscal, ativo_mes=True)

        now = timezone.now()
        row = FornecedorElegibilidadeMensal.objects.get(
            fornecedor=fornecedor, ano=now.year, mes=now.month
        )
        self.assertTrue(row.elegivel)

    def test_total_avaliacoes_periodo_nao_some_ao_desligar_flag_atual(self):
        """
        Histórico: com 3 avaliações em abril, total_avaliacoes permanece 3
        mesmo após um vínculo ficar ``ativo_avaliacao_mes_corrente=False``.
        """
        ua, _ = self._criar_perfil("av")
        _, gestor = self._criar_perfil("g")
        _, fiscal = self._criar_perfil("fi")
        contrato = Contrato.objects.create(
            codigo_contrato="CT-SEL", nome_contrato="Contrato teste"
        )

        fs = [
            self._criar_fornecedor("A"),
            self._criar_fornecedor("B"),
            self._criar_fornecedor("C"),
        ]
        vinculos = []
        for f in fs:
            vinculos.append(self._criar_vinculo(f, gestor, fiscal, ativo_mes=True))

        abril = _make_aware(dt.datetime(2026, 4, 15, 12, 0, 0))
        for f in fs:
            self._criar_avaliacao(
                avaliador=ua,
                fornecedor=f,
                contrato=contrato,
                data_criacao=abril,
            )

        payload_antes = construir_payload(ano=2026, meses=[4])
        self.assertEqual(payload_antes["totais"]["total_avaliacoes"], 3)

        v0 = FornecedorResponsavel.objects.get(pk=vinculos[0].pk)
        v0.ativo_avaliacao_mes_corrente = False
        with mock.patch("django.utils.timezone.now", return_value=_agora_mai_2026()):
            v0.save()

        payload_depois = construir_payload(ano=2026, meses=[4])
        self.assertEqual(payload_depois["totais"]["total_avaliacoes"], 3)

    def test_kpi_abril_fixa_com_snapshot_mesmo_com_flag_desligada_hoje(self):
        """
        Com linhas explícitas de abril marcando os 3 como elegíveis, o KPI e a pizza
        continuam como 3 / 3 após desligar apenas a flag atual no vínculo.
        """
        ua, _ = self._criar_perfil("av2")
        _, gestor = self._criar_perfil("g2")
        _, fiscal = self._criar_perfil("fi2")
        contrato = Contrato.objects.create(
            codigo_contrato="CT-KPI", nome_contrato="Contrato KPI"
        )

        fs = [
            self._criar_fornecedor("K1"),
            self._criar_fornecedor("K2"),
            self._criar_fornecedor("K3"),
        ]
        vinculos = []
        for f in fs:
            vinculos.append(self._criar_vinculo(f, gestor, fiscal, ativo_mes=True))

        abril = _make_aware(dt.datetime(2026, 4, 10, 9, 0, 0))
        for f in fs:
            self._criar_avaliacao(
                avaliador=ua,
                fornecedor=f,
                contrato=contrato,
                data_criacao=abril,
            )

        self._seed_snapshots_abril_2026(fs, elegivel=True)

        v0 = FornecedorResponsavel.objects.get(pk=vinculos[0].pk)
        v0.ativo_avaliacao_mes_corrente = False
        with mock.patch("django.utils.timezone.now", return_value=_agora_mai_2026()):
            v0.save()

        p = construir_payload(ano=2026, meses=[4])
        tot = p["totais"]

        self.assertEqual(tot["fornecedores_ativos"], 3)
        self.assertEqual(tot["fornecedores_avaliados_no_periodo"], 3)
        self.assertEqual(tot["fornecedores_ativos_nao_avaliados"], 0)
        self.assertEqual(p["graficos"]["pizza_avaliados"][0]["value"], 3)
        self.assertEqual(p["graficos"]["pizza_avaliados"][1]["value"], 0)

    def test_kpi_abril_sem_snapshot_usa_fallback_vinculo(self):
        """
        Sem linha FEM para abril e com flag atual falsa para um vínculo, o denominador/numerador
        usam fallback e o fornecedor desmarcado sai do KPI (comportamento esperado quando não há
        histórico mensal gravado para aquele mês).
        """
        ua, _ = self._criar_perfil("av3")
        _, gestor = self._criar_perfil("g3")
        _, fiscal = self._criar_perfil("fi3")
        contrato = Contrato.objects.create(
            codigo_contrato="CT-FB", nome_contrato="Contrato fallback"
        )

        fs = [
            self._criar_fornecedor("F1"),
            self._criar_fornecedor("F2"),
            self._criar_fornecedor("F3"),
        ]
        vr = []
        for f in fs:
            vr.append(self._criar_vinculo(f, gestor, fiscal, ativo_mes=True))

        abril = _make_aware(dt.datetime(2026, 4, 20, 11, 0, 0))
        for f in fs:
            self._criar_avaliacao(
                avaliador=ua,
                fornecedor=f,
                contrato=contrato,
                data_criacao=abril,
            )

        # Garantir ausência explícita de snapshot abril (exceto vínculos atuais)
        FornecedorElegibilidadeMensal.objects.filter(ano=2026, mes=4).delete()

        v0 = FornecedorResponsavel.objects.get(pk=vr[0].pk)
        v0.ativo_avaliacao_mes_corrente = False
        with mock.patch("django.utils.timezone.now", return_value=_agora_mai_2026()):
            v0.save()

        p = construir_payload(ano=2026, meses=[4])
        tot = p["totais"]

        self.assertEqual(tot["total_avaliacoes"], 3)
        self.assertEqual(tot["fornecedores_ativos"], 2)
        self.assertEqual(tot["fornecedores_avaliados_no_periodo"], 2)
        self.assertEqual(tot["fornecedores_ativos_nao_avaliados"], 0)

    def test_dashboard_ignora_avaliacao_pendente_na_contagem(self):
        """Somente avaliações aprovadas entram nas métricas do dashboard."""
        ua, _ = self._criar_perfil("av4")
        _, gestor = self._criar_perfil("g4")
        _, fiscal = self._criar_perfil("fi4")
        contrato = Contrato.objects.create(
            codigo_contrato="CT-PEND", nome_contrato="Contrato pend"
        )

        fs = [
            self._criar_fornecedor("P-A"),
            self._criar_fornecedor("P-B"),
        ]
        self._criar_vinculo(fs[0], gestor, fiscal, ativo_mes=True)
        self._criar_vinculo(fs[1], gestor, fiscal, ativo_mes=True)

        abril = _make_aware(dt.datetime(2026, 4, 5, 10, 0, 0))
        a_ok = AvaliacaoFornecedor.objects.create(
            avaliador=ua,
            fornecedor=fs[0],
            contrato=contrato,
            fiscal_contrato="FC",
            periodo_inicio=dt.date(2026, 4, 1),
            periodo_fim=dt.date(2026, 4, 30),
            status="APROVADO",
            ct81_a1=100,
            ct81_a2=100,
            ct81_a3=100,
            ct81_b1=100,
            ct81_b2=100,
            ct81_c1=100,
        )
        AvaliacaoFornecedor.objects.filter(pk=a_ok.pk).update(data_criacao=abril)

        pend = AvaliacaoFornecedor.objects.create(
            avaliador=ua,
            fornecedor=fs[1],
            contrato=contrato,
            fiscal_contrato="FC",
            periodo_inicio=dt.date(2026, 4, 1),
            periodo_fim=dt.date(2026, 4, 30),
            status="PENDENTE",
            ct81_a1=100,
            ct81_a2=100,
            ct81_a3=100,
            ct81_b1=100,
            ct81_b2=100,
            ct81_c1=100,
        )
        AvaliacaoFornecedor.objects.filter(pk=pend.pk).update(data_criacao=abril)

        payload = construir_payload(ano=2026, meses=[4])
        self.assertEqual(payload["totais"]["total_avaliacoes"], 1)
