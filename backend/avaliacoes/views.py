from django.utils import timezone
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from usuarios.permissions import (
    IsAdminPerfil,
    IsAvaliador,
    eh_gestor_do_fornecedor,
    is_admin_perfil,
    pode_criar_avaliacao_para_fornecedor,
    pode_validar_avaliacao,
)
from .dashboard_service import construir_payload
from .models import AvaliacaoFornecedor
from .serializers import AvaliacaoSerializer
from .reports import gerar_pdf_avaliacoes


def _parse_meses_csv(raw):
    if not raw:
        return []
    out = []
    for part in str(raw).split(","):
        part = part.strip()
        if not part.isdigit():
            continue
        m = int(part)
        if 1 <= m <= 12:
            out.append(m)
    return out


class AvaliacaoDashboardView(APIView):
    """Métricas agregadas e séries para o dashboard administrativo."""

    permission_classes = [IsAuthenticated, IsAdminPerfil]

    def get(self, request):
        ano = request.query_params.get("ano")
        meses_raw = request.query_params.get("meses")

        ano_int = None
        if ano is not None and str(ano).strip() != "":
            try:
                ano_int = int(ano)
            except (TypeError, ValueError):
                return Response(
                    {"detail": "Parâmetro 'ano' inválido."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        meses = _parse_meses_csv(meses_raw)
        payload = construir_payload(ano=ano_int, meses=meses)
        return Response(payload)


class AvaliacaoListCreateView(generics.ListCreateAPIView):

    serializer_class = AvaliacaoSerializer
    permission_classes = [IsAuthenticated]

    def get_permissions(self):

        # POST (criar avaliação) exige avaliador autenticado
        if self.request.method == "POST":
            return [IsAuthenticated(), IsAvaliador()]

        # GET (listar) exige apenas usuário autenticado;
        # o filtro por perfil é feito em get_queryset
        return [IsAuthenticated()]

    def get_queryset(self):
        """Regra canônica de visibilidade de avaliações.

        - ADMIN ou perfil legado "gestor" → vê todas.
        - Demais usuários ativos → veem:
            * avaliações que eles mesmos criaram (histórico pessoal); e
            * avaliações dos fornecedores em que são gestor ou fiscal
              (FornecedorResponsavel), para poder acompanhar/validar.

        Isso preserva a compatibilidade com perfis legados e já atende ao
        novo modelo de acesso por fornecedor.
        """
        user = self.request.user
        base = AvaliacaoFornecedor.objects.select_related(
            "fornecedor", "contrato"
        )

        if is_admin_perfil(user):
            return base.all()

        perfil_obj = getattr(user, "perfil", None)
        perfil = getattr(perfil_obj, "perfil", None) if perfil_obj else None

        # Perfil legado "gestor" mantém acesso total (retrocompatibilidade).
        if perfil == "gestor":
            return base.all()

        if not perfil_obj or not perfil_obj.esta_ativo:
            return base.none()

        from django.db.models import Q
        from notificacoes.models import FornecedorResponsavel

        vinculos = list(
            FornecedorResponsavel.objects.filter(
                Q(gestor_id=perfil_obj.id) | Q(fiscal_id=perfil_obj.id)
            ).values_list("fornecedor_id", flat=True)
        )

        return base.filter(
            Q(avaliador=user) | Q(fornecedor_id__in=vinculos)
        ).distinct()

    def perform_create(self, serializer):
        user = self.request.user
        perfil_obj = getattr(user, "perfil", None)

        if not perfil_obj or not perfil_obj.esta_ativo:
            raise PermissionDenied("Usuário inativo.")

        # Regra canônica: somente o FISCAL delegado (ou ADMIN) pode criar
        # avaliações para um fornecedor. O GESTOR apenas valida/reprova.
        fornecedor = serializer.validated_data.get("fornecedor")
        if fornecedor is None:
            raise PermissionDenied("Fornecedor é obrigatório.")

        if not pode_criar_avaliacao_para_fornecedor(user, fornecedor.id):
            # Mensagem específica: gestor tentando criar.
            if eh_gestor_do_fornecedor(user, fornecedor.id):
                raise PermissionDenied(
                    "Gestores não criam avaliações — apenas aprovam ou "
                    "reprovam. Quem deve registrar a avaliação é o fiscal "
                    "delegado a este fornecedor."
                )
            raise PermissionDenied(
                "Você não é o fiscal delegado deste fornecedor e, portanto, "
                "não pode registrar avaliações para ele."
            )

        serializer.save(avaliador=user)


class AvaliacaoRetrieveUpdateDestroyView(
    generics.RetrieveUpdateDestroyAPIView
):

    queryset = AvaliacaoFornecedor.objects.all()
    serializer_class = AvaliacaoSerializer
    permission_classes = [IsAuthenticated]

    def get_permissions(self):

        # A regra fina de quem pode validar exige acesso ao objeto e ao
        # fornecedor vinculado. Isso é verificado dentro de `update`.
        return [IsAuthenticated()]

    def update(self, request, *args, **kwargs):

        avaliacao = self.get_object()

        if not pode_validar_avaliacao(request.user, avaliacao):
            return Response(
                {
                    "erro": (
                        "Apenas o gestor responsável pelo fornecedor desta "
                        "avaliação (ou um ADMIN) pode aprová-la/reprová-la."
                    )
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        novo_status = request.data.get("status")

        # Validador só pode aprovar ou reprovar
        if novo_status not in ["APROVADO", "REPROVADO"]:
            return Response(
                {"erro": "Status inválido"},
                status=status.HTTP_400_BAD_REQUEST
            )

        avaliacao.status = novo_status
        avaliacao.validador = request.user
        avaliacao.data_validacao = timezone.now()
        avaliacao.save()

        return Response(
            {"mensagem": f"Avaliação {novo_status.lower()} com sucesso"}
        )

    def destroy(self, request, *args, **kwargs):

        return Response(
            {"erro": "Avaliações não podem ser excluídas"},
            status=status.HTTP_403_FORBIDDEN
        )


class AvaliacaoRelatorioView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        avaliacao = AvaliacaoFornecedor.objects.select_related(
            "fornecedor", "contrato", "avaliador"
        ).get(pk=pk)

        return gerar_pdf_avaliacoes(request, [avaliacao])
