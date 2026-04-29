"""API REST do módulo ADMIN de notificações.

Todas as rotas exigem perfil ADMIN (ou superuser).
"""
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from django.shortcuts import get_object_or_404

from fornecedores.models import Fornecedor
from usuarios.models import PerfilUsuario
from usuarios.permissions import (
    IsAdminPerfil,
    is_admin_perfil,
    pode_acessar_fornecedor,
)

from .models import (
    AgendamentoNotificacao,
    EmailTemplate,
    FornecedorResponsavel,
    FornecedorResponsavelHistorico,
    NotificacaoEnviada,
)
from .serializers import (
    AgendamentoNotificacaoSerializer,
    DefinirResponsaveisInputSerializer,
    EmailTemplateSerializer,
    FornecedorResponsavelAtivoMesSerializer,
    FornecedorResponsavelHistoricoSerializer,
    FornecedorResponsavelSerializer,
    NotificacaoEnviadaSerializer,
    UsuarioResumoSerializer,
)
from .services import ResponsavelInvalidoError, definir_responsaveis


# ---------------------------------------------------------------------------
# Seleção de usuários e fornecedores (dropdowns da UI do ADMIN)
# ---------------------------------------------------------------------------


class UsuariosSelecaoView(generics.ListAPIView):
    """Lista usuários ATIVOS para seleção como gestor/fiscal."""

    serializer_class = UsuarioResumoSerializer
    permission_classes = [IsAuthenticated, IsAdminPerfil]

    def get_queryset(self):
        return (
            PerfilUsuario.objects.select_related("user")
            .filter(ativo=True)
            .order_by("nome_completo")
        )


# ---------------------------------------------------------------------------
# Responsáveis
# ---------------------------------------------------------------------------


class FornecedorResponsavelListView(generics.ListAPIView):
    """Lista os vínculos atuais (gestor/fiscal) de todos os fornecedores."""

    serializer_class = FornecedorResponsavelSerializer
    permission_classes = [IsAuthenticated, IsAdminPerfil]
    queryset = (
        FornecedorResponsavel.objects.select_related(
            "fornecedor", "gestor__user", "fiscal__user"
        ).order_by("fornecedor__nome_fantasia")
    )


class DefinirResponsaveisView(APIView):
    """Atribui/atualiza gestor + fiscal de um fornecedor (somente ADMIN)."""

    permission_classes = [IsAuthenticated, IsAdminPerfil]

    def post(self, request):
        serializer = DefinirResponsaveisInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        dados = serializer.validated_data

        try:
            # None = não alterar vínculo já existente; boolean = define (novo ou troca).
            flag = dados.get("ativo_avaliacao_mes_corrente")
            responsavel = definir_responsaveis(
                fornecedor_id=dados["fornecedor"],
                gestor_id=dados["gestor"],
                fiscal_id=dados["fiscal"],
                ativo_avaliacao_mes_corrente=flag,
                alterado_por=request.user,
            )
        except Fornecedor.DoesNotExist:
            return Response(
                {"detail": "Fornecedor não encontrado."},
                status=status.HTTP_404_NOT_FOUND,
            )
        except PerfilUsuario.DoesNotExist:
            return Response(
                {"detail": "Usuário (gestor/fiscal) não encontrado."},
                status=status.HTTP_404_NOT_FOUND,
            )
        except ResponsavelInvalidoError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            FornecedorResponsavelSerializer(responsavel).data,
            status=status.HTTP_200_OK,
        )


class FornecedorResponsavelAtivoMesPatchView(APIView):
    """Altera apenas a flag de avaliação no mês (tabela Vínculos atuais)."""

    permission_classes = [IsAuthenticated, IsAdminPerfil]

    def patch(self, request, pk):
        qs = (
            FornecedorResponsavel.objects.select_related(
                "fornecedor", "gestor__user", "fiscal__user"
            )
        )
        inst = get_object_or_404(qs, pk=pk)
        ser = FornecedorResponsavelAtivoMesSerializer(
            inst, data=request.data, partial=True
        )
        ser.is_valid(raise_exception=True)
        ser.save()
        inst.refresh_from_db()
        out = (
            FornecedorResponsavel.objects.select_related(
                "fornecedor", "gestor__user", "fiscal__user"
            )
            .get(pk=pk)
        )
        return Response(FornecedorResponsavelSerializer(out).data)


class FornecedorResponsavelHistoricoView(generics.ListAPIView):
    serializer_class = FornecedorResponsavelHistoricoSerializer
    permission_classes = [IsAuthenticated, IsAdminPerfil]

    def get_queryset(self):
        qs = FornecedorResponsavelHistorico.objects.select_related(
            "fornecedor", "gestor__user", "fiscal__user", "alterado_por"
        ).order_by("-alterado_em")
        fornecedor_id = self.request.query_params.get("fornecedor")
        if fornecedor_id:
            qs = qs.filter(fornecedor_id=fornecedor_id)
        return qs


# ---------------------------------------------------------------------------
# Templates de e-mail
# ---------------------------------------------------------------------------


class EmailTemplateViewSet(viewsets.ModelViewSet):
    queryset = EmailTemplate.objects.all().order_by("nome")
    serializer_class = EmailTemplateSerializer
    permission_classes = [IsAuthenticated, IsAdminPerfil]


# ---------------------------------------------------------------------------
# Agendamentos
# ---------------------------------------------------------------------------


class AgendamentoNotificacaoViewSet(viewsets.ModelViewSet):
    serializer_class = AgendamentoNotificacaoSerializer
    permission_classes = [IsAuthenticated, IsAdminPerfil]

    def get_queryset(self):
        qs = (
            AgendamentoNotificacao.objects.select_related(
                "fornecedor", "template"
            )
            .order_by("-data_envio")
        )
        fornecedor_id = self.request.query_params.get("fornecedor")
        if fornecedor_id:
            qs = qs.filter(fornecedor_id=fornecedor_id)
        ativo = self.request.query_params.get("ativo")
        if ativo in ("true", "1"):
            qs = qs.filter(ativo=True)
        elif ativo in ("false", "0"):
            qs = qs.filter(ativo=False)
        return qs

    def perform_create(self, serializer):
        serializer.save(criado_por=self.request.user)

    @action(detail=True, methods=["post"])
    def ativar(self, request, pk=None):
        ag = self.get_object()
        ag.ativo = True
        ag.save(update_fields=["ativo", "atualizado_em"])
        return Response(self.get_serializer(ag).data)

    @action(detail=True, methods=["post"])
    def desativar(self, request, pk=None):
        ag = self.get_object()
        ag.ativo = False
        ag.save(update_fields=["ativo", "atualizado_em"])
        return Response(self.get_serializer(ag).data)


# ---------------------------------------------------------------------------
# Histórico de envios (auditoria ADMIN)
# ---------------------------------------------------------------------------


class NotificacaoEnviadaListView(generics.ListAPIView):
    serializer_class = NotificacaoEnviadaSerializer
    permission_classes = [IsAuthenticated, IsAdminPerfil]

    def get_queryset(self):
        qs = NotificacaoEnviada.objects.select_related(
            "usuario", "fornecedor", "agendamento"
        ).order_by("-data_envio")
        fornecedor_id = self.request.query_params.get("fornecedor")
        if fornecedor_id:
            qs = qs.filter(fornecedor_id=fornecedor_id)
        return qs


# ---------------------------------------------------------------------------
# Endpoint utilitário usado pelo frontend para exibir fornecedores
# que o usuário logado pode ver.
# ---------------------------------------------------------------------------


class FornecedoresAcessiveisView(APIView):
    """Lista fornecedores que o usuário logado pode acessar.

    ADMIN recebe todos. Demais recebem apenas aqueles onde são gestor/fiscal.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        if is_admin_perfil(request.user):
            fornecedores = Fornecedor.objects.all().order_by("nome_fantasia")
        else:
            perfil = getattr(request.user, "perfil", None)
            if not perfil:
                fornecedores = Fornecedor.objects.none()
            else:
                fornecedores = Fornecedor.objects.filter(
                    responsavel_atual__in=FornecedorResponsavel.objects.filter(
                        models_q_gestor_fiscal(perfil.id)
                    )
                ).order_by("nome_fantasia")

        from fornecedores.serializers import FornecedorSerializer
        return Response(FornecedorSerializer(fornecedores, many=True).data)


def models_q_gestor_fiscal(perfil_id):
    """Helper de query inline para evitar circular imports."""
    from django.db.models import Q
    return Q(gestor_id=perfil_id) | Q(fiscal_id=perfil_id)
