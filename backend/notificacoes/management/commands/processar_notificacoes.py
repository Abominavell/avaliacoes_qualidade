"""Worker de processamento de notificações.

Modos de uso:

    # Loop contínuo (recomendado em servidor dedicado)
    python manage.py processar_notificacoes --intervalo 30

    # Execução única (ideal para cron job a cada minuto)
    python manage.py processar_notificacoes --uma-vez
"""
from __future__ import annotations

import logging
import signal
import time

from django.core.management.base import BaseCommand

from notificacoes.worker import executar_ciclo

logger = logging.getLogger("notificacoes.command")


class Command(BaseCommand):
    help = "Processa agendamentos de notificação e envia e-mails pendentes."

    def add_arguments(self, parser):
        parser.add_argument(
            "--intervalo",
            type=int,
            default=30,
            help="Intervalo entre ciclos (segundos) no modo contínuo. Padrão: 30.",
        )
        parser.add_argument(
            "--uma-vez",
            action="store_true",
            help="Executa apenas um ciclo e encerra (ideal para cron).",
        )
        parser.add_argument(
            "--limite",
            type=int,
            default=50,
            help="Máximo de e-mails processados por ciclo. Padrão: 50.",
        )

    def handle(self, *args, **options):
        intervalo = options["intervalo"]
        uma_vez = options["uma_vez"]
        limite = options["limite"]

        self._deve_parar = False
        signal.signal(signal.SIGINT, self._pedir_parada)
        signal.signal(signal.SIGTERM, self._pedir_parada)

        if uma_vez:
            resultado = executar_ciclo(limite=limite)
            self.stdout.write(self.style.SUCCESS(f"Ciclo concluído: {resultado.as_dict()}"))
            return

        self.stdout.write(
            self.style.WARNING(
                f"Worker iniciado (intervalo={intervalo}s, limite={limite})."
            )
        )
        while not self._deve_parar:
            try:
                resultado = executar_ciclo(limite=limite)
                if any(
                    [
                        resultado.itens_enfileirados,
                        resultado.emails_enviados,
                        resultado.emails_falhos,
                    ]
                ):
                    self.stdout.write(str(resultado.as_dict()))
            except Exception:
                logger.exception("Erro inesperado no ciclo do worker")

            for _ in range(intervalo):
                if self._deve_parar:
                    break
                time.sleep(1)

        self.stdout.write(self.style.SUCCESS("Worker encerrado."))

    def _pedir_parada(self, *_args):
        self._deve_parar = True
