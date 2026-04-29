import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.authtoken.models import Token


@csrf_exempt
@require_http_methods(["POST"])
def obter_token(request):
    """
    Login: aceita JSON ou form. Retorna {"token": "..."} ou 400/401.
    Sem CSRF para o frontend poder chamar.
    """
    username = None
    password = None
    content_type = request.headers.get("Content-Type", "")

    if "application/json" in content_type:
        try:
            body = json.loads(request.body)
            username = body.get("username")
            password = body.get("password")
        except (json.JSONDecodeError, TypeError):
            return JsonResponse(
                {"erro": "Corpo inválido"},
                status=400,
            )
    else:
        username = request.POST.get("username")
        password = request.POST.get("password")

    if not username or not password:
        return JsonResponse(
            {"erro": "Usuário e senha obrigatórios"},
            status=400,
        )

    user = authenticate(request, username=username, password=password)
    if not user:
        return JsonResponse(
            {"erro": "Usuário ou senha incorretos"},
            status=401,
        )

    token, _ = Token.objects.get_or_create(user=user)
    return JsonResponse({"token": token.key})


class ApiRootView(APIView):

    def get(self, request):

        return Response({
            "sistema": "API Avaliação de Fornecedores",
            "versao": "1.0",
            "endpoints": {
                "usuarios": "/api/usuarios/",
                "fornecedores": "/api/fornecedores/",
                "contratos": "/api/contratos/",
                "avaliacoes": "/api/avaliacoes/"
            }
        })


class HealthCheckView(APIView):

    def get(self, request):

        return Response({
            "status": "ok",
            "mensagem": "API funcionando corretamente"
        })


class MeView(APIView):
    """Retorna o usuário logado e seu perfil (avaliador/gestor/admin)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        perfil = getattr(user, "perfil", None)
        nome_completo = None
        if perfil and getattr(perfil, "nome_completo", None):
            nome_completo = perfil.nome_completo
        else:
            # fallback para o próprio User (superuser/admin sem perfil, por exemplo)
            nome_completo = user.get_full_name() or user.username
        return Response({
            "id": user.id,
            "username": user.username,
            "nome_completo": nome_completo,
            "is_superuser": bool(user.is_superuser),
            "perfil": {
                "perfil": perfil.perfil if perfil else None,
                "nome_completo": perfil.nome_completo if perfil else None,
                "setor": perfil.setor if perfil else None,
                "cargo": perfil.cargo if perfil else None,
                "status": perfil.status if perfil else None,
                "ativo": bool(perfil.ativo) if perfil else None,
                "cpf": perfil.cpf if perfil else None,
            } if perfil else None,
        })


class AlterarSenhaView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        senha_atual = request.data.get("senha_atual", "")
        nova_senha = request.data.get("nova_senha", "")
        confirmar_senha = request.data.get("confirmar_senha", "")

        if not senha_atual or not nova_senha or not confirmar_senha:
            return Response(
                {"erro": "Preencha senha atual, nova senha e confirmação."},
                status=400
            )

        user = request.user
        if not user.check_password(senha_atual):
            return Response({"erro": "Senha atual incorreta."}, status=400)

        if nova_senha != confirmar_senha:
            return Response({"erro": "A confirmação da nova senha não confere."}, status=400)

        if senha_atual == nova_senha:
            return Response({"erro": "A nova senha deve ser diferente da senha atual."}, status=400)

        try:
            validate_password(nova_senha, user=user)
        except ValidationError as exc:
            return Response({"erro": " ".join(exc.messages)}, status=400)

        user.set_password(nova_senha)
        user.save(update_fields=["password"])
        return Response({"mensagem": "Senha alterada com sucesso."})