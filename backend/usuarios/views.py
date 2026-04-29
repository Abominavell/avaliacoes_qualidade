from rest_framework import generics
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAdminUser
from django.contrib.auth.models import User
from django.db import transaction
from django.conf import settings
from urllib import request as urllib_request
from urllib import error as urllib_error
import json
import base64

from .models import PerfilUsuario
from .serializers import (
    UserSerializer,
    PerfilUsuarioSerializer,
    FiscalContratoInputSerializer,
)


class UserListCreateView(generics.ListCreateAPIView):

    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAdminUser]


class UserRetrieveUpdateDestroyView(
    generics.RetrieveUpdateDestroyAPIView
):

    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAdminUser]


class PerfilUsuarioListCreateView(generics.ListCreateAPIView):

    queryset = PerfilUsuario.objects.all()
    serializer_class = PerfilUsuarioSerializer
    permission_classes = [IsAdminUser]


class PerfilUsuarioRetrieveUpdateDestroyView(
    generics.RetrieveUpdateDestroyAPIView
):

    queryset = PerfilUsuario.objects.all()
    serializer_class = PerfilUsuarioSerializer
    permission_classes = [IsAdminUser]


class ImportarFiscaisContratoView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        payload = request.data
        muitos = isinstance(payload, list)
        serializer = FiscalContratoInputSerializer(data=payload, many=muitos)
        serializer.is_valid(raise_exception=True)

        fiscais = serializer.validated_data if muitos else [serializer.validated_data]
        resultados = self._upsert_fiscais(fiscais)

        return Response(
            {
                "total": len(resultados),
                "resultados": resultados,
            },
            status=status.HTTP_200_OK,
        )

    def _upsert_fiscais(self, fiscais):
        resultados = []

        with transaction.atomic():
            for fiscal in fiscais:
                chapa = fiscal["CHAPA"]
                cpf = fiscal["CPF"]

                perfil_usuario = (
                    PerfilUsuario.objects.select_related("user")
                    .filter(cpf=cpf)
                    .first()
                )
                if not perfil_usuario:
                    perfil_usuario = (
                        PerfilUsuario.objects.select_related("user")
                        .filter(chapa=chapa)
                        .first()
                    )
                if perfil_usuario:
                    user = perfil_usuario.user
                    criado = False
                else:
                    user, criado = User.objects.get_or_create(
                        username=cpf,
                        defaults={
                            "first_name": fiscal["NOME"][:150],
                            "is_active": True,
                        },
                    )
                    perfil_usuario, _ = PerfilUsuario.objects.get_or_create(
                        user=user,
                        defaults={
                            "nome_completo": fiscal["NOME"],
                            "chapa": chapa,
                            "cpf": cpf,
                            "perfil": "avaliador",
                            "ativo": True,
                        },
                    )

                # Regra de acesso: login e senha com CPF.
                user.username = cpf
                user.first_name = fiscal["NOME"][:150]
                user.is_active = True
                user.set_password(cpf)
                user.save(update_fields=["username", "first_name", "is_active", "password"])

                perfil_usuario.nome_completo = fiscal["NOME"]
                perfil_usuario.chapa = chapa
                perfil_usuario.cpf = cpf
                perfil_usuario.cargo = fiscal.get("FUNCAO", "")
                perfil_usuario.setor = fiscal.get("SETOR", "")
                perfil_usuario.ativo = True
                if not perfil_usuario.perfil:
                    perfil_usuario.perfil = "avaliador"
                perfil_usuario.save()

                resultados.append(
                    {
                        "id": perfil_usuario.id,
                        "user_id": user.id,
                        "login": user.username,
                        "chapa": perfil_usuario.chapa,
                        "cpf": perfil_usuario.cpf,
                        "nome_completo": perfil_usuario.nome_completo,
                        "status": "criado" if criado else "atualizado",
                    }
                )
        return resultados


class SincronizarFiscaisContratoView(ImportarFiscaisContratoView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        if not settings.FISCAIS_API_URL:
            return Response(
                {"detail": "Configure FISCAIS_API_URL no ambiente."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        http_request = urllib_request.Request(
            settings.FISCAIS_API_URL,
            method="GET",
            headers={"Accept": "application/json"},
        )

        if settings.FISCAIS_API_USERNAME and settings.FISCAIS_API_PASSWORD:
            credenciais = f"{settings.FISCAIS_API_USERNAME}:{settings.FISCAIS_API_PASSWORD}"
            token = base64.b64encode(credenciais.encode("utf-8")).decode("utf-8")
            http_request.add_header("Authorization", f"Basic {token}")

        try:
            with urllib_request.urlopen(http_request, timeout=settings.FISCAIS_API_TIMEOUT) as response:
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
            fiscais = self._extrair_registros(conteudo)
        except ValueError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        serializer = FiscalContratoInputSerializer(data=fiscais, many=True)
        serializer.is_valid(raise_exception=True)
        resultados = self._upsert_fiscais(serializer.validated_data)

        return Response(
            {
                "total_recebido": len(fiscais),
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
        raise ValueError("Formato de resposta nao suportado para lista de fiscais.")