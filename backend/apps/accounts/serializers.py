"""Sérialiseurs accounts — aucun champ mot de passe n'est exposé."""
from rest_framework import serializers

from apps.accounts.models import User
from apps.accounts.validators import validate_pharmacist_email


class GoogleLoginSerializer(serializers.Serializer):
    id_token = serializers.CharField(required=True, allow_blank=False)


class RecoverSerializer(serializers.Serializer):
    email = serializers.CharField(required=False, allow_blank=True, default="")

    def validate_email(self, value):
        try:
            return validate_pharmacist_email(value)
        except ValueError:
            return ""


class RecoverConfirmSerializer(serializers.Serializer):
    token = serializers.CharField(required=True, allow_blank=False)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "full_name", "google_sub", "is_active"]
        read_only_fields = fields
