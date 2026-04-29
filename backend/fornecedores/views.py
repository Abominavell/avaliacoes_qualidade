import base64
import json
from urllib import error as urllib_error
from urllib import request as urllib_request
from django.conf import settings
from django.db import transaction
from rest_framework import generics, serializers, status
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Fornecedor
from .serializers import FornecedorSerializer
from usuarios.permissions import (
    IsAdminPerfil,
    PodeAcessarFornecedor,
    is_admin_perfil,
)


class FornecedorListCreateView(generics.ListCreateAPIView):
    """Lista/cria fornecedores respeitando o controle de acesso.

    - ADMIN vê todos.
    - Demais usuários veem apenas fornecedores onde são gestor ou fiscal.
    - Criação restrita a ADMIN.
    """

    serializer_class = FornecedorSerializer

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated(), IsAdminPerfil()]
        return [IsAuthenticated()]

    def get_queryset(self):
        """Fornecedores visíveis ao usuário atual.

        Filtros opcionais (querystring):
          ?papel=fiscal → só fornecedores onde o usuário é FISCAL (útil para
                         a tela de "Nova avaliação": quem cria é o fiscal).
          ?papel=gestor → só fornecedores onde o usuário é GESTOR.
        """
        user = self.request.user
        papel = (self.request.query_params.get("papel") or "").strip().lower()

        if is_admin_perfil(user):
            qs = Fornecedor.objects.all()
            if papel in ("fiscal", "gestor"):
                from notificacoes.models import FornecedorResponsavel
                campo = "fiscal_id" if papel == "fiscal" else "gestor_id"
                fornecedores_com_delegacao = (
                    FornecedorResponsavel.objects.filter(
                        **{f"{campo}__isnull": False}
                    ).values_list("fornecedor_id", flat=True)
                )
                # ADMIN com ?papel=fiscal vê todos os fornecedores que têm
                # fiscal delegado (útil só se ele quiser simular o filtro).
                qs = qs.filter(pk__in=list(fornecedores_com_delegacao))
            return qs.order_by("nome_fantasia")

        perfil = getattr(user, "perfil", None)
        if not perfil or not perfil.esta_ativo:
            return Fornecedor.objects.none()

        # FornecedorResponsavel é importado dentro do método para evitar ciclo
        from notificacoes.models import FornecedorResponsavel
        from django.db.models import Q

        if papel == "fiscal":
            filtro = Q(fiscal_id=perfil.id)
        elif papel == "gestor":
            filtro = Q(gestor_id=perfil.id)
        else:
            filtro = Q(gestor_id=perfil.id) | Q(fiscal_id=perfil.id)

        vinculos = FornecedorResponsavel.objects.filter(filtro).values_list(
            "fornecedor_id", flat=True
        )
        return Fornecedor.objects.filter(pk__in=list(vinculos)).order_by(
            "nome_fantasia"
        )


class FornecedorRetrieveUpdateDestroyView(
    generics.RetrieveUpdateDestroyAPIView
):

    queryset = Fornecedor.objects.all()
    serializer_class = FornecedorSerializer
    permission_classes = [IsAuthenticated, PodeAcessarFornecedor]


class FornecedorInputSerializer(serializers.Serializer):
    NOME_FANTASIA = serializers.CharField(max_length=255)
    CNPJ = serializers.CharField(max_length=18)
    ATIVO = serializers.BooleanField(required=False, default=True)


class ImportarFornecedoresView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        payload = request.data
        muitos = isinstance(payload, list)
        serializer = FornecedorInputSerializer(data=payload, many=muitos)
        serializer.is_valid(raise_exception=True)
        fornecedores = serializer.validated_data if muitos else [serializer.validated_data]
        resultados = self._upsert_fornecedores(fornecedores)
        return Response(
            {
                "total": len(resultados),
                "resultados": resultados,
            },
            status=status.HTTP_200_OK,
        )

    def _upsert_fornecedores(self, fornecedores):
        resultados = []
        with transaction.atomic():
            for item in fornecedores:
                cnpj = "".join(ch for ch in item["CNPJ"] if ch.isdigit())
                fornecedor, criado = Fornecedor.objects.get_or_create(
                    cnpj=cnpj,
                    defaults={
                        "nome_fantasia": item["NOME_FANTASIA"][:255],
                        "ativo": item.get("ATIVO", True),
                    },
                )
                fornecedor.nome_fantasia = item["NOME_FANTASIA"][:255]
                fornecedor.ativo = item.get("ATIVO", True)
                fornecedor.save(update_fields=["nome_fantasia", "ativo"])
                resultados.append(
                    {
                        "id": fornecedor.id,
                        "cnpj": fornecedor.cnpj,
                        "nome_fantasia": fornecedor.nome_fantasia,
                        "status": "criado" if criado else "atualizado",
                    }
                )
        return resultados


class SincronizarFornecedoresView(ImportarFornecedoresView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        if not settings.FORNECEDORES_API_URL:
            return Response(
                {"detail": "Configure FORNECEDORES_API_URL no ambiente."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        http_request = urllib_request.Request(
            settings.FORNECEDORES_API_URL,
            method="GET",
            headers={"Accept": "application/json"},
        )

        if settings.FORNECEDORES_API_USERNAME and settings.FORNECEDORES_API_PASSWORD:
            credenciais = f"{settings.FORNECEDORES_API_USERNAME}:{settings.FORNECEDORES_API_PASSWORD}"
            token = base64.b64encode(credenciais.encode("utf-8")).decode("utf-8")
            http_request.add_header("Authorization", f"Basic {token}")

        try:
            with urllib_request.urlopen(http_request, timeout=settings.FORNECEDORES_API_TIMEOUT) as response:
                body = response.read().decode("utf-8")
        except urllib_error.HTTPError as exc:
            return Response(
                {"detail": f"Erro HTTP na API externa: {exc.code}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        except urllib_error.URLError as exc:
            return Response(
                {"detail": f"Falha de conexao com API externa: {exc.reason}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        try:
            conteudo = json.loads(body)
        except json.JSONDecodeError:
            return Response(
                {"detail": "Resposta da API externa nao esta em JSON valido."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        try:
            fornecedores = self._normalizar_registros(self._extrair_registros(conteudo))
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        serializer = FornecedorInputSerializer(data=fornecedores, many=True)
        serializer.is_valid(raise_exception=True)
        resultados = self._upsert_fornecedores(serializer.validated_data)
        return Response(
            {
                "total_recebido": len(fornecedores),
                "total_processado": len(resultados),
                "resultados": resultados,
            },
            status=status.HTTP_200_OK,
        )

    def _extrair_registros(self, conteudo):
        if isinstance(conteudo, list):
            return conteudo
        if isinstance(conteudo, dict):
            for chave in ("data", "Data", "items", "Items", "result", "Resultado", "values", "Values"):
                valor = conteudo.get(chave)
                if isinstance(valor, list):
                    return valor
        raise ValueError("Formato de resposta nao suportado para lista de fornecedores.")

    def _normalizar_registros(self, registros):
        normalizados = []
        for idx, item in enumerate(registros):
            if not isinstance(item, dict):
                raise ValueError(f"Registro de fornecedor invalido no indice {idx}.")
            nome = self._first(item, "NOME_FANTASIA", "NOMEFANTASIA", "RAZAO_SOCIAL", "RAZAOSOCIAL", "NOME", "FORNECEDOR", "NOMEFORNECEDOR")
            cnpj = self._first(item, "CNPJ", "CGCCFO", "CNPJCPF", "DOCUMENTO")
            if not nome or not cnpj:
                raise ValueError(f"Fornecedor sem nome/cnpj no indice {idx}.")
            ativo_raw = self._first(item, "ATIVO", "STATUS", "SITUACAO")
            ativo = self._to_bool(ativo_raw, default=True)
            normalizados.append(
                {
                    "NOME_FANTASIA": str(nome).strip(),
                    "CNPJ": str(cnpj).strip(),
                    "ATIVO": ativo,
                }
            )
        return normalizados

    @staticmethod
    def _first(item, *keys):
        for key in keys:
            if key in item and item[key] not in (None, ""):
                return item[key]
        return None

    @staticmethod
    def _to_bool(value, default=True):
        if value is None:
            return default
        if isinstance(value, bool):
            return value
        texto = str(value).strip().lower()
        if texto in {"1", "true", "t", "sim", "s", "ativo"}:
            return True
        if texto in {"0", "false", "f", "nao", "não", "n", "inativo"}:
            return False
        return default