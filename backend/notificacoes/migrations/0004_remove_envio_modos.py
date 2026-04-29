# Generated manually — apenas envio global (remove flags antigas)

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("notificacoes", "0003_envio_global"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="agendamentonotificacao",
            name="envio_consolidado",
        ),
        migrations.RemoveField(
            model_name="agendamentonotificacao",
            name="envio_global",
        ),
    ]
