"""
Permissões e autorização centralizadas.

Contém:
  - pode_acessar_fornecedor(usuario, fornecedor_id): função canônica de
    autorização por fornecedor. ADMIN tem acesso total; demais precisam ser
    gestor ou fiscal vinculados ao fornecedor.
  - Permissões DRF reaproveitáveis.
"""
from rest_framework.permissions import BasePermission


def get_perfil(user):
    if not user or not getattr(user, "is_authenticated", False):
        return None
    return getattr(user, "perfil", None)


def is_admin_perfil(user) -> bool:
    """True quando o usuário tem perfil de ADMIN do sistema.

    Consideramos ADMIN: perfil == 'admin' OU superuser do Django
    (para manter compatibilidade com contas criadas via createsuperuser).
    """
    if not user or not getattr(user, "is_authenticated", False):
        return False
    if getattr(user, "is_superuser", False):
        return True
    perfil = get_perfil(user)
    return bool(perfil and getattr(perfil, "is_admin", False))


def pode_acessar_fornecedor(user, fornecedor_id) -> bool:
    """Regra canônica de acesso a um fornecedor.

    - ADMIN → acesso total
    - Demais → verificar se é gestor ou fiscal no FornecedorResponsavel ativo

    Esta função centraliza a autorização e deve ser usada em todas as
    camadas (views, services, filtros de queryset).
    """
    if not user or not getattr(user, "is_authenticated", False):
        return False

    if is_admin_perfil(user):
        return True

    perfil = get_perfil(user)
    if not perfil or not getattr(perfil, "esta_ativo", False):
        return False

    # Import local evita ciclo (notificacoes depende de usuarios).
    from django.db.models import Q
    from notificacoes.models import FornecedorResponsavel

    return FornecedorResponsavel.objects.filter(
        fornecedor_id=fornecedor_id,
    ).filter(
        Q(gestor_id=perfil.id) | Q(fiscal_id=perfil.id)
    ).exists()


def eh_gestor_do_fornecedor(user, fornecedor_id) -> bool:
    """True quando o usuário é GESTOR (responsável) do fornecedor informado.

    Considera apenas o vínculo em ``FornecedorResponsavel.gestor``; o fiscal
    não valida a avaliação, apenas a registra.
    """
    if not user or not getattr(user, "is_authenticated", False):
        return False

    perfil = get_perfil(user)
    if not perfil or not getattr(perfil, "esta_ativo", False):
        return False

    from notificacoes.models import FornecedorResponsavel

    return FornecedorResponsavel.objects.filter(
        fornecedor_id=fornecedor_id,
        gestor_id=perfil.id,
    ).exists()


def eh_fiscal_do_fornecedor(user, fornecedor_id) -> bool:
    """True quando o usuário é FISCAL (responsável) do fornecedor informado.

    Considera apenas o vínculo em ``FornecedorResponsavel.fiscal``.
    """
    if not user or not getattr(user, "is_authenticated", False):
        return False

    perfil = get_perfil(user)
    if not perfil or not getattr(perfil, "esta_ativo", False):
        return False

    from notificacoes.models import FornecedorResponsavel

    return FornecedorResponsavel.objects.filter(
        fornecedor_id=fornecedor_id,
        fiscal_id=perfil.id,
    ).exists()


def pode_criar_avaliacao_para_fornecedor(user, fornecedor_id) -> bool:
    """Regra canônica: quem pode CRIAR uma avaliação para um fornecedor.

    Separação de funções:
      - ADMIN: sempre pode (exceção administrativa).
      - Fornecedor COM delegação (FornecedorResponsavel existe):
          somente o **fiscal** delegado pode criar avaliações. O gestor
          NÃO cria; ele apenas aprova/reprova.
      - Fornecedor SEM delegação: fallback retrocompatível — perfil legado
          ``avaliador`` ativo continua podendo criar, para não quebrar o
          fluxo enquanto os fornecedores não são delegados.
    """
    if not user or not getattr(user, "is_authenticated", False):
        return False

    if is_admin_perfil(user):
        return True

    perfil = get_perfil(user)
    if not perfil or not getattr(perfil, "esta_ativo", False):
        return False

    from notificacoes.models import FornecedorResponsavel

    delegacao = FornecedorResponsavel.objects.filter(
        fornecedor_id=fornecedor_id
    ).only("gestor_id", "fiscal_id").first()

    if delegacao is not None:
        # Com delegação: apenas o fiscal pode criar.
        return delegacao.fiscal_id == perfil.id

    # Sem delegação: retrocompatibilidade com perfil legado 'avaliador'.
    return perfil.perfil == "avaliador"


def pode_validar_avaliacao(user, avaliacao) -> bool:
    """Regra canônica de quem pode aprovar/reprovar uma avaliação.

    Autorizados:
      - ADMIN (perfil ou superuser)
      - Perfil legado GESTOR (compatibilidade)
      - Usuário vinculado como GESTOR do fornecedor da avaliação
        (via FornecedorResponsavel)

    Regra de auto-validação:
      O avaliador (quem criou) NÃO pode validar a própria avaliação, com
      duas exceções:
        - é ADMIN; ou
        - é gestor E fiscal do mesmo fornecedor (papéis acumulados,
          intencionalmente delegados), caso em que não haveria quem mais
          validar a avaliação.
    """
    if not user or not getattr(user, "is_authenticated", False):
        return False
    if avaliacao is None:
        return False

    if is_admin_perfil(user):
        return True

    perfil = get_perfil(user)
    if not perfil or not getattr(perfil, "esta_ativo", False):
        return False

    # Bloqueia auto-validação, exceto quando o usuário acumula os dois
    # papéis (gestor + fiscal do MESMO fornecedor).
    avaliador_id = getattr(avaliacao, "avaliador_id", None)
    if avaliador_id and avaliador_id == getattr(user, "id", None):
        if not (
            eh_gestor_do_fornecedor(user, avaliacao.fornecedor_id)
            and eh_fiscal_do_fornecedor(user, avaliacao.fornecedor_id)
        ):
            return False

    if perfil.perfil == "gestor":
        return True

    return eh_gestor_do_fornecedor(user, avaliacao.fornecedor_id)


class IsAdminPerfil(BasePermission):
    """Permite apenas usuários com perfil ADMIN (ou superuser)."""

    message = "Apenas administradores podem executar esta ação."

    def has_permission(self, request, view):
        return is_admin_perfil(request.user)


class PodeAcessarFornecedor(BasePermission):
    """Autoriza com base em `pode_acessar_fornecedor`.

    Espera encontrar o `fornecedor_id` em:
      - kwargs da rota (`fornecedor_id` ou `fornecedor_pk`)
      - query string `?fornecedor=ID`
      - corpo da requisição (`fornecedor` ou `fornecedor_id`)

    Para fluxos de objeto (retrieve/update/destroy) o atributo
    `obj.fornecedor_id` é usado em `has_object_permission`.
    """

    message = "Você não tem acesso a este fornecedor."

    def _extrair_fornecedor_id(self, request, view):
        kwargs = getattr(view, "kwargs", {}) or {}
        return (
            kwargs.get("fornecedor_id")
            or kwargs.get("fornecedor_pk")
            or request.query_params.get("fornecedor")
            or request.data.get("fornecedor")
            or request.data.get("fornecedor_id")
        )

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if is_admin_perfil(request.user):
            return True
        fornecedor_id = self._extrair_fornecedor_id(request, view)
        if not fornecedor_id:
            # Sem fornecedor identificável na rota: deixa a view decidir
            # (ex: listagem aplicará filtro por queryset).
            return True
        return pode_acessar_fornecedor(request.user, fornecedor_id)

    def has_object_permission(self, request, view, obj):
        if is_admin_perfil(request.user):
            return True
        fornecedor_id = getattr(obj, "fornecedor_id", None) or getattr(obj, "id", None)
        return pode_acessar_fornecedor(request.user, fornecedor_id)


# --- Compat: mantém permissões antigas funcionando --------------------------

class IsAvaliador(BasePermission):
    """Mantido para não quebrar rotas legadas.

    Avaliador (perfil legado) + usuario_regular com vínculo como fiscal são
    tratados como autorizados a criar avaliações.
    """

    message = "Apenas avaliadores/fiscais podem executar esta ação."

    def has_permission(self, request, view):
        perfil = get_perfil(request.user)
        if not perfil:
            return False
        if not perfil.esta_ativo:
            return False
        return (
            perfil.perfil == PerfilUsuarioConsts.AVALIADOR
            or perfil.perfil == PerfilUsuarioConsts.USUARIO
        )


class IsGestor(BasePermission):
    message = "Apenas gestores podem executar esta ação."

    def has_permission(self, request, view):
        perfil = get_perfil(request.user)
        if not perfil:
            return False
        if not perfil.esta_ativo:
            return False
        # ADMIN também pode validar avaliações.
        return (
            perfil.perfil == PerfilUsuarioConsts.GESTOR
            or perfil.perfil == PerfilUsuarioConsts.ADMIN
        )


class PerfilUsuarioConsts:
    ADMIN = "admin"
    USUARIO = "usuario"
    AVALIADOR = "avaliador"
    GESTOR = "gestor"
