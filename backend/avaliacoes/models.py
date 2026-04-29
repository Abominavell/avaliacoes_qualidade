from django.db import models
from django.contrib.auth.models import User

from fornecedores.models import Fornecedor
from contratos.models import Contrato


class AvaliacaoFornecedor(models.Model):

    NOTA_CHOICES = [
        (0, "Péssimo - 0%"),
        (25, "Ruim - 25%"),
        (50, "Bom - 50%"),
        (100, "Ótimo - 100%"),
    ]

    STATUS_CHOICES = [
        ("PENDENTE", "Pendente"),
        ("APROVADO", "Aprovado"),
        ("REPROVADO", "Reprovado"),
    ]

    avaliador = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="avaliacoes_criadas",
    )

    validador = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="avaliacoes_validadas",
        null=True,
        blank=True,
    )

    fornecedor = models.ForeignKey(
        Fornecedor,
        on_delete=models.PROTECT,
    )

    contrato = models.ForeignKey(
        Contrato,
        on_delete=models.PROTECT,
    )

    fiscal_contrato = models.CharField(max_length=200)

    periodo_inicio = models.DateField()
    periodo_fim = models.DateField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="PENDENTE",
    )

    ct81_a1 = models.IntegerField(choices=NOTA_CHOICES, default=0)
    ct81_a2 = models.IntegerField(choices=NOTA_CHOICES, default=0)
    ct81_a3 = models.IntegerField(choices=NOTA_CHOICES, default=0)

    ct81_b1 = models.IntegerField(choices=NOTA_CHOICES, default=0)
    ct81_b2 = models.IntegerField(choices=NOTA_CHOICES, default=0)

    ct81_c1 = models.IntegerField(choices=NOTA_CHOICES, default=0)

    observacoes = models.TextField(blank=True, null=True)

    data_criacao = models.DateTimeField(auto_now_add=True)
    data_validacao = models.DateTimeField(null=True, blank=True)

    # Pesos: A1=7, A2=7, A3=5, B1=3, B2=3, C1=1
    PESOS_CT81 = {"ct81_a1": 7, "ct81_a2": 7, "ct81_a3": 5, "ct81_b1": 3, "ct81_b2": 3, "ct81_c1": 1}

    @property
    def pontuacao_total(self):
        total = (
            7 * (self.ct81_a1 or 0)
            + 7 * (self.ct81_a2 or 0)
            + 5 * (self.ct81_a3 or 0)
            + 3 * (self.ct81_b1 or 0)
            + 3 * (self.ct81_b2 or 0)
            + 1 * (self.ct81_c1 or 0)
        )
        return total

    @property
    def classificacao(self):
        pt = self.pontuacao_total
        if pt == 0:
            return "INSUFICIENTE"
        if pt <= 1000:
            return "INSATISFATÓRIO"
        if pt <= 1299:
            return "SATISFATÓRIO COM RESTRIÇÕES"
        if pt <= 2000:
            return "SATISFATÓRIO"
        if pt <= 2600:
            return "EXCELENTE"
        return "EXCELENTE"
    def __str__(self):
        return f"{self.fornecedor} - {self.contrato}"