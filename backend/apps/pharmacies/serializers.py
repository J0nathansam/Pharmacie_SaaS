"""Sérialiseurs pharmacies — champs publics whitelistés (§7.5)."""
from rest_framework import serializers

from apps.pharmacies.models import Pharmacy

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

    class Meta:
        model = Pharmacy
        fields = PRIVATE_FIELDS
        read_only_fields = ["id", "status", "status_reason", "license_number"]


class PharmacyPublicSerializer(serializers.ModelSerializer):
    """Whitelist stricte : aucun justificatif, aucun prix non autorisé."""

    class Meta:
        model = Pharmacy
        fields = PUBLIC_FIELDS
        read_only_fields = PUBLIC_FIELDS
