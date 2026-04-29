"""Tratamento centralizado de exceções da API REST."""

import logging

from django.db import DatabaseError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

logger = logging.getLogger(__name__)


def exception_handler(exc, context):
    """Envolve o handler padrão do DRF e cobre erros ORM com resposta JSON útil.

    Principal caso: ambiente com código novo e banco sem migrações (coluna inexistente).
    Sem isso, o cliente recebe HTML genérico de 500 e só aparece "Internal Server Error".
    """
    response = drf_exception_handler(exc, context)
    if response is not None:
        return response

    if isinstance(exc, DatabaseError):
        logger.exception("Erro de base de dados na API REST")
        return Response(
            {
                "detail": (
                    "Falha ao consultar o banco de dados. Isso costuma significar que "
                    "as migrações não foram aplicadas neste ambiente. No servidor, execute: "
                    "`python manage.py migrate` e reinicie o serviço da API."
                ),
                "code": "database_error",
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    return None
