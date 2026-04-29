from django.db import models


class Contrato(models.Model):

    codigo_contrato = models.CharField(
        max_length=50,
        unique=True
    )

    nome_contrato = models.CharField(
        max_length=255
    )

    ativo = models.BooleanField(
        default=True
    )

    criado_em = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.codigo_contrato} - {self.nome_contrato}"