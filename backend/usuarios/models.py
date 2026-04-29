from django.db import models
from django.contrib.auth.models import User


class PerfilUsuario(models.Model):
    """
    Perfil de negócio do usuário.

    Regras:
      - CPF é chave única de negócio (não é PK).
      - PK usa id interno (auto) para performance em FKs.
      - Perfis possíveis (negócio): ADMIN (acesso total) e USUARIO (acesso
        restrito a fornecedores onde é gestor ou fiscal).
      - Perfis legados ('avaliador', 'gestor') continuam aceitos para
        compatibilidade e são tratados internamente como USUARIO.
      - Status controlado por `ativo` (fonte da verdade) e espelhado em
        `status` ('ATIVO'/'INATIVO') para atender requisito de domínio.
    """

    PERFIL_ADMIN = "admin"
    PERFIL_USUARIO = "usuario"
    PERFIL_AVALIADOR_LEGADO = "avaliador"
    PERFIL_GESTOR_LEGADO = "gestor"

    PERFIL_CHOICES = [
        (PERFIL_ADMIN, "Administrador"),
        (PERFIL_USUARIO, "Usuário"),
        (PERFIL_AVALIADOR_LEGADO, "Avaliador (legado)"),
        (PERFIL_GESTOR_LEGADO, "Gestor (legado)"),
    ]

    STATUS_ATIVO = "ATIVO"
    STATUS_INATIVO = "INATIVO"
    STATUS_CHOICES = [
        (STATUS_ATIVO, "Ativo"),
        (STATUS_INATIVO, "Inativo"),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.PROTECT,
        related_name="perfil",
    )

    nome_completo = models.CharField(max_length=200)

    setor = models.CharField(max_length=100, blank=True, null=True)
    cargo = models.CharField(max_length=100, blank=True, null=True)

    chapa = models.CharField(
        max_length=20,
        unique=True,
        blank=True,
        null=True,
    )

    cpf = models.CharField(
        max_length=11,
        unique=True,
        blank=True,
        null=True,
        db_index=True,
    )

    perfil = models.CharField(
        max_length=20,
        choices=PERFIL_CHOICES,
    )

    ativo = models.BooleanField(default=True)

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default=STATUS_ATIVO,
        db_index=True,
    )

    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["cpf"], name="idx_perfil_cpf"),
            models.Index(fields=["perfil"], name="idx_perfil_tipo"),
            models.Index(fields=["status"], name="idx_perfil_status"),
        ]

    def save(self, *args, **kwargs):
        # Mantém `status` sincronizado com `ativo` (fonte da verdade).
        self.status = self.STATUS_ATIVO if self.ativo else self.STATUS_INATIVO
        super().save(*args, **kwargs)

    @property
    def is_admin(self):
        return (self.perfil or "").lower() == self.PERFIL_ADMIN

    @property
    def is_usuario_regular(self):
        return not self.is_admin

    @property
    def esta_ativo(self):
        return self.ativo and self.status == self.STATUS_ATIVO

    @property
    def email_contato(self):
        """Retorna o e-mail cadastrado no User associado."""
        return (self.user.email or "").strip()

    def __str__(self):
        return f"{self.nome_completo} - {self.chapa or self.cpf or ''}"
