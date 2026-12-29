"""Sérialiseurs accounts — aucun champ mot de passe n'est exposé."""
from rest_framework import serializers

from apps.accounts.models import User
from apps.pharmacies.time_field import BlankToNoneTimeField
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


class PharmacyRegistrationSerializer(serializers.Serializer):
    """Validation stricte du profil complet à l'inscription (aucun 500 sur entrée libre)."""

    pharmacy_name = serializers.CharField(min_length=2, max_length=200, trim_whitespace=True)
    address = serializers.CharField(max_length=300, allow_blank=True, required=False, trim_whitespace=True)
    quarter = serializers.CharField(max_length=100, allow_blank=True, required=False, trim_whitespace=True)
    phone = serializers.CharField(max_length=20, allow_blank=True, required=False, trim_whitespace=True)
    whatsapp = serializers.CharField(max_length=20, allow_blank=True, required=False, trim_whitespace=True)
    opening_hour = BlankToNoneTimeField(required=False, allow_null=True)
    closing_hour = BlankToNoneTimeField(required=False, allow_null=True)
    on_duty = serializers.BooleanField(required=False, default=False)
    show_prices = serializers.BooleanField(required=False, default=False)
    license_number = serializers.CharField(
        min_length=3, max_length=100, trim_whitespace=True,
        error_messages={"required": "Le numéro d'autorisation d'exercer est obligatoire."},
    )
    latitude = serializers.DecimalField(
        max_digits=9, decimal_places=6, required=False, allow_null=True
    )
    longitude = serializers.DecimalField(
        max_digits=9, decimal_places=6, required=False, allow_null=True
    )

    def validate_latitude(self, value):
        if value is not None and not -90 <= float(value) <= 90:
            raise serializers.ValidationError("Latitude hors limites.")
        return value

    def validate_longitude(self, value):
        if value is not None and not -180 <= float(value) <= 180:
            raise serializers.ValidationError("Longitude hors limites.")
        return value
    # Champs acceptés uniquement en DEBUG (tests locaux) : ignorés dès qu'une
    # session Google est ouverte, et jamais utilisés en production.
    email = serializers.CharField(required=False, allow_blank=True)
    google_sub = serializers.CharField(required=False, allow_blank=True)
    full_name = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        o, c = attrs.get("opening_hour"), attrs.get("closing_hour")
        if o and c and o >= c:
            raise serializers.ValidationError(
                {"closing_hour": "La fermeture doit être après l'ouverture."}
            )
        return attrs
