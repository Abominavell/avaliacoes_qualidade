from rest_framework import serializers

from usuarios.permissions import pode_validar_avaliacao
from .models import AvaliacaoFornecedor


class AvaliacaoSerializer(serializers.ModelSerializer):

    fornecedor_nome = serializers.CharField(
        source="fornecedor.nome_fantasia", read_only=True
    )
    contrato_nome = serializers.SerializerMethodField()
    pontuacao_total = serializers.SerializerMethodField()
    classificacao = serializers.SerializerMethodField()
    pode_validar = serializers.SerializerMethodField()

    class Meta:
        model = AvaliacaoFornecedor
        fields = "__all__"
        read_only_fields = [
            "avaliador",
            "status",
            "validador",
            "data_criacao",
            "data_validacao",
        ]

    def get_contrato_nome(self, obj):
        if not obj.contrato_id:
            return ""
        return f"{obj.contrato.codigo_contrato} - {obj.contrato.nome_contrato}"

    def get_pontuacao_total(self, obj):
        return obj.pontuacao_total

    def get_classificacao(self, obj):
        return obj.classificacao

    def get_pode_validar(self, obj):
        """Flag para a UI: indica se o usuário atual pode aprovar/reprovar.

        Considera status == PENDENTE e usa a regra canônica do backend,
        garantindo uma única fonte da verdade.
        """
        if obj.status != "PENDENTE":
            return False
        request = self.context.get("request") if self.context else None
        if not request or not request.user:
            return False
        return pode_validar_avaliacao(request.user, obj)
