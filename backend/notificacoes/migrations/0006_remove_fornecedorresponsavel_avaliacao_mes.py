# Reverte 0005 — remove flag de avaliação no mês.

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("notificacoes", "0005_fornecedorresponsavel_ativo_avaliacao_mes_corrente"),
    ]

    operations = [
        migrations.RemoveIndex(
            model_name="fornecedorresponsavel",
            name="idx_respfor_aval_mes",
        ),
        migrations.RemoveField(
            model_name="fornecedorresponsavel",
            name="ativo_avaliacao_mes_corrente",
        ),
    ]
