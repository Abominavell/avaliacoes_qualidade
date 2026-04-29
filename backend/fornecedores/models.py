from django.db import models


class Fornecedor(models.Model):

    nome_fantasia = models.CharField(
        max_length=255
    )

    cnpj = models.CharField(
        max_length=18,
        unique=True
    )

    ativo = models.BooleanField(
        default=True
    )

    criado_em = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.nome_fantasia