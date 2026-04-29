from rest_framework import serializers
from django.contrib.auth.models import User
from .models import PerfilUsuario

# Primeiro, defina o PerfilUsuarioSerializer
class PerfilUsuarioSerializer(serializers.ModelSerializer):
    class Meta:
        model = PerfilUsuario
        fields = [
            "id",
            "nome_completo",
            "setor",
            "cargo",
            "chapa",
            "cpf",
            "perfil",
            "ativo",
            "status",
        ]
        read_only_fields = ["status"]

# Depois, defina o UserSerializer
class UserSerializer(serializers.ModelSerializer):
    # Usando o PerfilUsuarioSerializer que agora já foi definido acima
    perfil = PerfilUsuarioSerializer(required=False)

    class Meta:
        model = User
        fields = ["id", "username", "email", "perfil"]

    def create(self, validated_data):
        perfil_data = validated_data.pop('perfil', None)
        user = User.objects.create_user(**validated_data)
        
        if perfil_data:
            PerfilUsuario.objects.create(user=user, **perfil_data)
        else:
            PerfilUsuario.objects.create(user=user)
            
        return user


class FiscalContratoInputSerializer(serializers.Serializer):
    NOME = serializers.CharField(max_length=200)
    CHAPA = serializers.CharField(max_length=20)
    FUNCAO = serializers.CharField(max_length=100, allow_blank=True, required=False)
    SETOR = serializers.CharField(max_length=100, allow_blank=True, required=False)
    CPF = serializers.CharField(max_length=14)

    def validate_CHAPA(self, value):
        return value.strip()

    def validate_CPF(self, value):
        numeros = "".join(ch for ch in value if ch.isdigit())
        if len(numeros) != 11:
            raise serializers.ValidationError("CPF deve conter 11 digitos.")
        if numeros == numeros[0] * 11:
            raise serializers.ValidationError("CPF invalido.")

        def calcular_digito(parcial):
            soma = sum(int(num) * peso for num, peso in zip(parcial, range(len(parcial) + 1, 1, -1)))
            resto = (soma * 10) % 11
            return 0 if resto == 10 else resto

        digito_1 = calcular_digito(numeros[:9])
        digito_2 = calcular_digito(numeros[:10])
        if int(numeros[9]) != digito_1 or int(numeros[10]) != digito_2:
            raise serializers.ValidationError("CPF invalido.")
        return numeros