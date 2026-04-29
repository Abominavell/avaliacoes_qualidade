import json

from django.core.management.base import BaseCommand, CommandError

from contratos.views import SincronizarContratosView
from fornecedores.views import SincronizarFornecedoresView
from usuarios.views import SincronizarFiscaisContratoView


class Command(BaseCommand):
    help = "Sincroniza fiscais, fornecedores e contratos a partir das APIs TOTVS."

    def add_arguments(self, parser):
        parser.add_argument(
            "--somente",
            choices=["fiscais", "fornecedores", "contratos", "todos"],
            default="todos",
            help="Executa apenas uma sincronizacao especifica.",
        )
        parser.add_argument(
            "--falhar-rapido",
            action="store_true",
            help="Interrompe o comando na primeira falha.",
        )

    def handle(self, *args, **options):
        somente = options["somente"]
        falhar_rapido = options["falhar_rapido"]

        pipeline = {
            "fiscais": [("fiscais", SincronizarFiscaisContratoView)],
            "fornecedores": [("fornecedores", SincronizarFornecedoresView)],
            "contratos": [("contratos", SincronizarContratosView)],
            "todos": [
                ("fiscais", SincronizarFiscaisContratoView),
                ("fornecedores", SincronizarFornecedoresView),
                ("contratos", SincronizarContratosView),
            ],
        }[somente]

        resultados = []
        houve_falha = False

        for nome, view_cls in pipeline:
            self.stdout.write(self.style.NOTICE(f"Iniciando sincronizacao: {nome}"))
            try:
                response = view_cls().post(request=None)
                status_code = getattr(response, "status_code", 0)
                data = getattr(response, "data", {}) or {}
            except Exception as exc:
                status_code = 0
                data = {"detail": str(exc)}

            resultado = {
                "recurso": nome,
                "status_code": status_code,
                "detail": data.get("detail"),
                "total_recebido": data.get("total_recebido"),
                "total_processado": data.get("total_processado"),
                "total": data.get("total"),
            }
            resultados.append(resultado)

            if status_code == 200:
                resumo = {
                    "total_recebido": resultado["total_recebido"],
                    "total_processado": resultado["total_processado"],
                    "total": resultado["total"],
                }
                self.stdout.write(
                    self.style.SUCCESS(
                        f"[ok] {nome} ({status_code}) {json.dumps(resumo, ensure_ascii=True)}"
                    )
                )
            else:
                houve_falha = True
                self.stderr.write(
                    self.style.ERROR(
                        f"[erro] {nome} ({status_code}) {resultado.get('detail')}"
                    )
                )
                if falhar_rapido:
                    break

        self.stdout.write(json.dumps(resultados, ensure_ascii=True))

        if houve_falha:
            raise CommandError("Sincronizacao finalizada com falhas.")
