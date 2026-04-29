from .models import PerfilUsuario


def usuario_eh_avaliador(user):

    try:
        return user.perfil.perfil == "avaliador"
    except:
        return False


def usuario_eh_gestor(user):

    try:
        return user.perfil.perfil == "gestor"
    except:
        return False


def usuario_eh_admin(user):

    try:
        return user.perfil.perfil == "admin"
    except:
        return False
