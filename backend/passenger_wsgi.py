"""
WSGI entrypoint compatível com Passenger/cPanel.

O cPanel está configurado para usar `passenger_wsgi.py` como Arquivo de
inicialização e o Entry point `application`.
"""

import os
import sys
import traceback

# Garante que o pacote Django (`config/`) esteja no sys.path.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

# Aponta para as settings do Django.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

# Exporta o WSGI application esperado pelo Passenger.
from django.core.wsgi import get_wsgi_application  # noqa: E402
from django.core.management import call_command  # noqa: E402
from django.contrib.auth import get_user_model  # noqa: E402

application = get_wsgi_application()


def _str_to_bool(value: str) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def bootstrap_database():
    """
    Aplica migrations e garante superuser padrão no startup do cPanel.
    Pode ser desativado com AUTO_BOOTSTRAP=False no .env.
    """
    if not _str_to_bool(os.getenv("AUTO_BOOTSTRAP", "True")):
        return

    call_command("migrate", interactive=False, verbosity=1)

    username = os.getenv("DJANGO_SUPERUSER_USERNAME", "admin")
    email = os.getenv("DJANGO_SUPERUSER_EMAIL", "admin@gmail.com")
    password = os.getenv("DJANGO_SUPERUSER_PASSWORD", "admin")

    User = get_user_model()
    user, created = User.objects.get_or_create(
        username=username,
        defaults={
            "email": email,
            "is_staff": True,
            "is_superuser": True,
            "is_active": True,
        },
    )

    if created:
        user.set_password(password)
        user.save(update_fields=["password"])
    else:
        changed = False
        if user.email != email:
            user.email = email
            changed = True
        if not user.is_staff:
            user.is_staff = True
            changed = True
        if not user.is_superuser:
            user.is_superuser = True
            changed = True
        if not user.is_active:
            user.is_active = True
            changed = True

        # Mantém senha sincronizada com a configuração de deploy.
        user.set_password(password)
        changed = True

        if changed:
            user.save()


try:
    bootstrap_database()
except Exception:
    # Em produção, não derruba o app por falha no bootstrap.
    # O erro fica no log do Passenger/cPanel para diagnóstico.
    print("[bootstrap] erro ao executar migrate/superuser", file=sys.stderr)
    traceback.print_exc(file=sys.stderr)

