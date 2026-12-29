"""Sérialiseurs pharmacies — champs publics whitelistés (§7.5)."""
from rest_framework import serializers

from apps.pharmacies.models import Pharmacy
from apps.pharmacies.time_field import BlankToNoneTimeField

PRIVATE_FIELDS = [
    "id", "name", "type", "address", "quarter", "latitude", "longitude",
    "phone", "whatsapp", "opening_hour", "closing_hour", "on_duty",
    "show_prices", "license_number", "status", "status_reason",
]
PUBLIC_FIELDS = [
    "id", "name", "type", "address", "quarter", "latitude", "longitude",
    "phone", "whatsapp", "opening_hour", "closing_hour", "on_duty", "status",
]


class PharmacyPrivateSerializer(serializers.ModelSerializer):
    """Tous les champs de l'établissement pour les membres autorisés."""

    opening_hour = BlankToNoneTimeField(required=False, allow_null=True)
    closing_hour = BlankToNoneTimeField(required=False, allow_null=True)

    class Meta:
        model = Pharmacy
        fields = PRIVATE_FIELDS
        read_only_fields = ["id", "status", "status_reason", "license_number"]

    def validate_latitude(self, value):
        if value is not None and not -90 <= float(value) <= 90:
            raise serializers.ValidationError("Latitude hors limites (-90 à 90).")
        return value

    def validate_longitude(self, value):
        if value is not None and not -180 <= float(value) <= 180:
            raise serializers.ValidationError("Longitude hors limites (-180 à 180).")
        return value


class PharmacyPublicSerializer(serializers.ModelSerializer):
    """Whitelist stricte : aucun justificatif, aucun prix non autorisé."""

    class Meta:
        model = Pharmacy
        fields = PUBLIC_FIELDS
        read_only_fields = PUBLIC_FIELDS
