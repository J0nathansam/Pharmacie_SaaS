"""Sérialiseur paiement — whitelist, aucun secret de portefeuille."""
from rest_framework import serializers

from apps.payments.models import Payment


class PaymentSerializer(serializers.ModelSerializer):
    pharmacy_id = serializers.IntegerField(source="subscription.pharmacy_id", read_only=True)
    method = serializers.ChoiceField(choices=Payment.Method.choices)

    class Meta:
        model = Payment
        fields = [
            "id", "pharmacy_id", "subscription", "amount_bif", "method",
            "reference", "status", "validator", "validated_at", "reason", "created_at",
        ]
        read_only_fields = ["id", "pharmacy_id", "subscription", "status", "validator", "validated_at", "created_at", "reason"]

    def validate_amount_bif(self, value):
        if value <= 0:
            raise serializers.ValidationError("Le montant doit être positif.")
        return value

    def validate_reference(self, value):
        value = (value or "").strip()
        if not value:
            raise serializers.ValidationError("La référence est obligatoire.")
        return value
