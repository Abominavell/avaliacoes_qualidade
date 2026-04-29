from django.db import migrations


def convert_old_ct81_values_forward(apps, schema_editor):
    AvaliacaoFornecedor = apps.get_model("avaliacoes", "AvaliacaoFornecedor")

    mapping = {
        1: 0,
        2: 25,
        3: 50,
        4: 100,
    }

    fields = ["ct81_a1", "ct81_a2", "ct81_a3", "ct81_b1", "ct81_b2", "ct81_c1"]

    for obj in AvaliacaoFornecedor.objects.all():
        changed = False
        for field in fields:
            old_value = getattr(obj, field, None)
            if old_value in mapping:
                setattr(obj, field, mapping[old_value])
                changed = True
        if changed:
            obj.save(update_fields=fields)


def convert_old_ct81_values_backward(apps, schema_editor):
    # Não é trivial reverter exatamente os valores antigos (1, 2, 3, 4)
    # a partir de 0, 25, 50, 100, então deixamos como no-op.
    # Se precisar de rollback perfeito, implementar o mapa inverso aqui.
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("avaliacoes", "0006_alter_avaliacaofornecedor_ct81_default"),
    ]

    operations = [
        migrations.RunPython(
            convert_old_ct81_values_forward,
            convert_old_ct81_values_backward,
        ),
    ]

