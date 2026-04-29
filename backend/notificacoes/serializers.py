from rest_framework import serializers

from fornecedores.models import Fornecedor
from usuarios.models import PerfilUsuario

from .models import (
    AgendamentoNotificacao,
    EmailTemplate,
    FornecedorResponsavel,
    FornecedorResponsavelHistorico,
    NotificacaoEnviada,
)


class UsuarioResumoSerializer(serializers.ModelSerializer):
    """Representação enxuta para seleção de gestor/fiscal (ADMIN UI)."""

    email = serializers.SerializerMethodField()
    status = serializers.CharField(read_only=True)

    class Meta:
        model = PerfilUsuario
        fields = [
            "id",
            "nome_completo",
            "cpf",
            "cargo",
            "setor",
            "perfil",
            "status",
            "email",
        ]

    def get_email(self, obj):
        return obj.email_contato


class FornecedorResumoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Fornecedor
        fields = ["id", "nome_fantasia", "cnpj", "ativo"]


class EmailTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmailTemplate
        fields = [
            "id",
            "nome",
            "assunto",
            "corpo_html",
            "ativo",
            "criado_em",
            "atualizado_em",
        ]
        read_only_fields = ["criado_em", "atualizado_em"]


class FornecedorResponsavelAtivoMesSerializer(serializers.ModelSerializer):
    """Patch apenas da flag (UI Vínculos atuais)."""

    class Meta:
        model = FornecedorResponsavel
        fields = ["ativo_avaliacao_mes_corrente"]


class FornecedorResponsavelSerializer(serializers.ModelSerializer):
    gestor_detalhe = UsuarioResumoSerializer(source="gestor", read_only=True)
    fiscal_detalhe = UsuarioResumoSerializer(source="fiscal", read_only=True)
    fornecedor_detalhe = FornecedorResumoSerializer(
        source="fornecedor", read_only=True
    )

    class Meta:
        model = FornecedorResponsavel
        fields = [
            "id",
            "fornecedor",
            "gestor",
            "fiscal",
            "ativo_avaliacao_mes_corrente",
            "fornecedor_detalhe",
            "gestor_detalhe",
            "fiscal_detalhe",
            "criado_em",
            "atualizado_em",
        ]
        read_only_fields = ["criado_em", "atualizado_em"]


class DefinirResponsaveisInputSerializer(serializers.Serializer):
    fornecedor = serializers.IntegerField()
    gestor = serializers.IntegerField()
    fiscal = serializers.IntegerField()
    ativo_avaliacao_mes_corrente = serializers.BooleanField(
        required=False,
        allow_null=True,
    )

    # Observação: gestor e fiscal PODEM ser a mesma pessoa. Em fornecedores
    # menores é comum o mesmo responsável acumular ambos os papéis.


class FornecedorResponsavelHistoricoSerializer(serializers.ModelSerializer):
    gestor_detalhe = UsuarioResumoSerializer(source="gestor", read_only=True)
    fiscal_detalhe = UsuarioResumoSerializer(source="fiscal", read_only=True)
    alterado_por_username = serializers.CharField(
        source="alterado_por.username", read_only=True, default=None
    )

    class Meta:
        model = FornecedorResponsavelHistorico
        fields = [
            "id",
            "fornecedor",
            "gestor",
            "fiscal",
            "gestor_detalhe",
            "fiscal_detalhe",
            "alterado_por",
            "alterado_por_username",
            "alterado_em",
        ]


class AgendamentoNotificacaoSerializer(serializers.ModelSerializer):
    fornecedor_detalhe = FornecedorResumoSerializer(
        source="fornecedor", read_only=True
    )
    template_detalhe = EmailTemplateSerializer(
        source="template", read_only=True
    )

    class Meta:
        model = AgendamentoNotificacao
        fields = [
            "id",
            "fornecedor",
            "fornecedor_detalhe",
            "tipo",
            "data_envio",
            "tipo_recorrencia",
            "template",
            "template_detalhe",
            "ativo",
            "criado_em",
            "atualizado_em",
        ]
        read_only_fields = ["criado_em", "atualizado_em"]

    def validate(self, attrs):
        if not FornecedorResponsavel.objects.exists():
            raise serializers.ValidationError(
                {
                    "non_field_errors": [
                        "Não há fornecedores com gestor e fiscal delegados. "
                        "Defina responsáveis antes de criar agendamentos."
                    ]
                }
            )
        fornecedor = attrs.get("fornecedor", serializers.empty)
        if fornecedor is serializers.empty and self.instance is not None:
            fornecedor = self.instance.fornecedor
        if fornecedor and not FornecedorResponsavel.objects.filter(
            fornecedor=fornecedor
        ).exists():
            raise serializers.ValidationError(
                {
                    "fornecedor": (
                        "Defina 1 gestor e 1 fiscal para este fornecedor antes "
                        "de vinculá-lo a um agendamento."
                    )
                }
            )
        return attrs


class NotificacaoEnviadaSerializer(serializers.ModelSerializer):
    usuario_nome = serializers.CharField(
        source="usuario.nome_completo", read_only=True
    )
    fornecedor_nome = serializers.SerializerMethodField()

    def get_fornecedor_nome(self, obj):
        if obj.fornecedor_id:
            return obj.fornecedor.nome_fantasia
        return "Todos (mensagem global)"

    class Meta:
        model = NotificacaoEnviada
        fields = [
            "id",
            "usuario",
            "usuario_nome",
            "fornecedor",
            "fornecedor_nome",
            "tipo",
            "data_envio",
            "agendamento",
        ]
