import base64
import json
from urllib import error as urllib_error
from urllib import request as urllib_request
from django.conf import settings
from django.db import transaction
from rest_framework import generics, serializers, status
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Contrato
from .serializers import ContratoSerializer


class ContratoListCreateView(generics.ListCreateAPIView):

    queryset = Contrato.objects.all()
    serializer_class = ContratoSerializer


class ContratoRetrieveUpdateDestroyView(
    generics.RetrieveUpdateDestroyAPIView
):

    queryset = Contrato.objects.all()
    serializer_class = ContratoSerializer


class ContratoInputSerializer(serializers.Serializer):
    CODIGO_CONTRATO = serializers.CharField(max_length=50)
    NOME_CONTRATO = serializers.CharField(max_length=255)
    ATIVO = serializers.BooleanField(required=False, default=True)


class ImportarContratosView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        payload = request.data
        muitos = isinstance(payload, list)
        serializer = ContratoInputSerializer(data=payload, many=muitos)
        serializer.is_valid(raise_exception=True)
        contratos = serializer.validated_data if muitos else [serializer.validated_data]
        resultados = self._upsert_contratos(contratos)
        return Response(
            {
                "total": len(resultados),
                "resultados": resultados,
            },
            status=status.HTTP_200_OK,
        )

    def _upsert_contratos(self, contratos):
        resultados = []
        with transaction.atomic():
            for item in contratos:
                contrato, criado = Contrato.objects.get_or_create(
                    codigo_contrato=item["CODIGO_CONTRATO"][:50],
                    defaults={
                        "nome_contrato": item["NOME_CONTRATO"][:255],
                        "ativo": item.get("ATIVO", True),
                    },
                )
                contrato.nome_contrato = item["NOME_CONTRATO"][:255]
                contrato.ativo = item.get("ATIVO", True)
                contrato.save(update_fields=["nome_contrato", "ativo"])

                resultados.append(
                    {
                        "id": contrato.id,
                        "codigo_contrato": contrato.codigo_contrato,
                        "nome_contrato": contrato.nome_contrato,
                        "status": "criado" if criado else "atualizado",
                    }
                )
        return resultados


class SincronizarContratosView(ImportarContratosView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        if not settings.CONTRATOS_API_URL:
            return Response(
                {"detail": "Configure CONTRATOS_API_URL no ambiente."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        http_request = urllib_request.Request(
            settings.CONTRATOS_API_URL,
            method="GET",
            headers={"Accept": "application/json"},
        )

        if settings.CONTRATOS_API_USERNAME and settings.CONTRATOS_API_PASSWORD:
            credenciais = f"{settings.CONTRATOS_API_USERNAME}:{settings.CONTRATOS_API_PASSWORD}"
            token = base64.b64encode(credenciais.encode("utf-8")).decode("utf-8")
            http_request.add_header("Authorization", f"Basic {token}")

        try:
            with urllib_request.urlopen(http_request, timeout=settings.CONTRATOS_API_TIMEOUT) as response:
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
            contratos = self._normalizar_registros(self._extrair_registros(conteudo))
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        serializer = ContratoInputSerializer(data=contratos, many=True)
        serializer.is_valid(raise_exception=True)
        resultados = self._upsert_contratos(serializer.validated_data)
        return Response(
            {
                "total_recebido": len(contratos),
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
        raise ValueError("Formato de resposta nao suportado para lista de contratos.")

    def _normalizar_registros(self, registros):
        normalizados = []
        for idx, item in enumerate(registros):
            if not isinstance(item, dict):
                raise ValueError(f"Registro de contrato invalido no indice {idx}.")
            codigo = self._first(item, "CODIGO_CONTRATO", "CODIGOCONTRATO", "CODCONTRATO", "NUMERO_CONTRATO", "NUMCONTRATO", "ID_CONTRATO", "CONTRATO")
            nome = self._first(item, "NOME_CONTRATO", "NOMECONTRATO", "DESCRICAO", "DESCRICAOCONTRATO", "OBJETO", "NOME")
            if not codigo or not nome:
                raise ValueError(f"Contrato sem dados obrigatorios no indice {idx}.")
            ativo_raw = self._first(item, "ATIVO", "STATUS", "SITUACAO")
            ativo = self._to_bool(ativo_raw, default=True)
            normalizados.append(
                {
                    "CODIGO_CONTRATO": str(codigo).strip(),
                    "NOME_CONTRATO": str(nome).strip(),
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