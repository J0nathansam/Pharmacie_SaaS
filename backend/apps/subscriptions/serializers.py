"""Sérialiseurs abonnement (champs publics/privés) et formules tarifaires."""
from rest_framework import serializers

from apps.subscriptions.models import Plan, Subscription


class SubscriptionSerializer(serializers.ModelSerializer):
    pharmacy_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = Subscription
        fields = [
            "id", "pharmacy_id", "plan", "starts_at", "ends_at",
            "grace_days", "status",
        ]
        read_only_fields = fields


class PlanSerializer(serializers.ModelSerializer):
    """Tarifs exposés au frontend : le prix vient de la DB, jamais codé en dur."""

    class Meta:
        model = Plan
        fields = ["code", "price_bif", "duration_days"]
        read_only_fields = fields
