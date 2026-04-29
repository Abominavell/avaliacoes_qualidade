from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("usuarios", "0003_add_setor_cargo_to_perfilusuario"),
    ]

    operations = [
        migrations.AddField(
            model_name="perfilusuario",
            name="cpf",
            field=models.CharField(max_length=11, unique=True, blank=True, null=True),
        ),
    ]

