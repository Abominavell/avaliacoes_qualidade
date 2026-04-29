from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("usuarios", "0002_alter_perfilusuario_chapa_alter_perfilusuario_perfil"),
    ]

    operations = [
        migrations.AddField(
            model_name="perfilusuario",
            name="setor",
            field=models.CharField(max_length=100, blank=True, null=True),
        ),
        migrations.AddField(
            model_name="perfilusuario",
            name="cargo",
            field=models.CharField(max_length=100, blank=True, null=True),
        ),
    ]

