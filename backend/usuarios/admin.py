from django.contrib import admin
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin
from .models import PerfilUsuario

# Define o formulário embutido
class PerfilUsuarioInline(admin.StackedInline):
    model = PerfilUsuario
    can_delete = False
    verbose_name_plural = 'Informações de Perfil'

# Sobrescreve o Admin do User padrão para incluir o perfil
class CustomUserAdmin(UserAdmin):
    inlines = (PerfilUsuarioInline,)

# Desregistra o padrão e registra o personalizado
admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)