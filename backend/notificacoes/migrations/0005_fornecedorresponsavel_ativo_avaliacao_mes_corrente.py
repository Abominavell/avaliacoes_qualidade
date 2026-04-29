# Generated manually

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("notificacoes", "0004_remove_envio_modos"),
    ]

    operations = [
        migrations.AddField(
            model_name="fornecedorresponsavel",
            name="ativo_avaliacao_mes_corrente",
            field=models.BooleanField(
                default=True,
                help_text=(
                    "Se falso, o fornecedor não entra na rodada/lembrete do mês; "
                    "gestor/fiscal deste vínculo deixam de ser considerados no envio global "
                    "(útil quando a avaliação não ocorre em todos os meses)."
                ),
            ),
        ),
        migrations.AddIndex(
            model_name="fornecedorresponsavel",
            index=models.Index(
                fields=["ativo_avaliacao_mes_corrente"],
                name="idx_respfor_aval_mes",
            ),
        ),
    ]
