"""Mostra por que agendamentos podem não gerar e-mail (apoio a suporte).

Exemplos::

    python manage.py diagnostico_notificacoes
    python manage.py diagnostico_notificacoes --agendamento 12
"""
from __future__ import annotations

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from notificacoes.models import (
    AgendamentoNotificacao,
    FilaEmail,
    FornecedorResponsavel,
    StatusFila,
)
from usuarios.models import PerfilUsuario


class Command(BaseCommand):
    help = "Diagnóstico de notificações: worker, SMTP, responsáveis e fila."

    def add_arguments(self, parser):
        parser.add_argument(
            "--agendamento",
            type=int,
            default=None,
            help="ID de um agendamento específico (opcional).",
        )

    def handle(self, *args, **options):
        ag_id = options.get("agendamento")
        agora = timezone.now()

        self.stdout.write(self.style.NOTICE("=== Ambiente ==="))
        self.stdout.write(f"TIME_ZONE={settings.TIME_ZONE!r}  agora={agora.isoformat()}")
        self.stdout.write(f"EMAIL_BACKEND={settings.EMAIL_BACKEND!r}")
        self.stdout.write(f"DEFAULT_FROM_EMAIL={getattr(settings, 'DEFAULT_FROM_EMAIL', '')!r}")
        self.stdout.write("")

        self.stdout.write(self.style.NOTICE("=== Delegação (destinos do envio global) ==="))
        vinculos = FornecedorResponsavel.objects.select_related(
            "gestor__user", "fiscal__user", "fornecedor"
        )
        self.stdout.write(f"FornecedorResponsavel: {vinculos.count()} registro(s).")
        ids: set[int] = set()
        for r in vinculos:
            if r.gestor_id:
                ids.add(r.gestor_id)
            if r.fiscal_id:
                ids.add(r.fiscal_id)
        self.stdout.write(f"Perfis únicos (gestor/fiscal): {len(ids)}")
        sem_email = []
        for pk in sorted(ids):
            p = PerfilUsuario.objects.select_related("user").filter(pk=pk).first()
            if not p:
                continue
            em = (p.user.email or "").strip() if p.user_id else ""
            st = "ok" if em else "SEM E-MAIL NO USER"
            if not em:
                sem_email.append(pk)
            self.stdout.write(
                f"  perfil id={pk} ativo={p.esta_ativo} email={em!r} ({st})"
            )
        if sem_email:
            self.stdout.write(
                self.style.WARNING(
                    f"\nPerfis sem User.email: {sem_email} — ninguém recebe até corrigir.\n"
                )
            )
        self.stdout.write("")

        self.stdout.write(self.style.NOTICE("=== Agendamentos ativos já vencidos (deveriam ser processados) ==="))
        vencidos = AgendamentoNotificacao.objects.filter(
            ativo=True, data_envio__lte=agora
        ).select_related("template")
        if ag_id:
            vencidos = AgendamentoNotificacao.objects.filter(pk=ag_id)
        self.stdout.write(f"Total listado: {vencidos.count()}")
        for a in vencidos[:20]:
            self.stdout.write(
                f"  id={a.pk} ativo={a.ativo} data_envio={a.data_envio.isoformat()} "
                f"template={a.template_id} recorrencia={a.tipo_recorrencia}"
            )
        self.stdout.write("")

        self.stdout.write(self.style.NOTICE("=== Fila de e-mail (pendentes) ==="))
        pendentes = FilaEmail.objects.filter(status=StatusFila.PENDENTE).count()
        self.stdout.write(f"PENDENTE: {pendentes}")
        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(
                "Lembrete: os e-mails só são processados ao executar:\n"
                "  python manage.py processar_notificacoes --uma-vez\n"
                "ou cron/loop contínuo. Cadastrar na interface não dispara envio sozinho.\n"
            )
        )
