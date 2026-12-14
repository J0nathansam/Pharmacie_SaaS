"""Sérialiseur abonnement (champs publics/privés)."""
from rest_framework import serializers

from apps.subscriptions.models import Subscription


class SubscriptionSerializer(serializers.ModelSerializer):
    pharmacy_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = Subscription
        fields = [
            "id", "pharmacy_id", "plan", "starts_at", "ends_at",
            "grace_days", "status",
        ]
        read_only_fields = fields
