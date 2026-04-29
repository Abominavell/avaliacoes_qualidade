from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("notificacoes", "0006_remove_fornecedorresponsavel_avaliacao_mes"),
    ]

    operations = [
        migrations.AddField(
            model_name="fornecedorresponsavel",
            name="ativo_avaliacao_mes_corrente",
            field=models.BooleanField(
                default=True,
                help_text=(
                    "Se falso, este fornecedor não entra na rodada/lembrete do período e os "
                    "responsáveis deste vínculo não são considerados no envio global."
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
