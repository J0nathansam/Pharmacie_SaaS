"""Sérialiseurs du stock — pharmacy_id jamais accepté du client."""
from rest_framework import serializers

from apps.stocks.models import StockItem


class StockItemSerializer(serializers.ModelSerializer):
    pharmacy_id = serializers.IntegerField(read_only=True)
    medicine_id = serializers.IntegerField(write_only=True)
    confirmed_by = serializers.IntegerField(source="confirmed_by_id", read_only=True, allow_null=True)

    class Meta:
        model = StockItem
        fields = [
            "id", "pharmacy_id", "medicine_id", "available", "price_bif",
            "last_confirmed_at", "confirmed_by",
        ]
        read_only_fields = ["id", "pharmacy_id", "last_confirmed_at", "confirmed_by"]

    def create(self, validated_data):
        return StockItem.objects.create(**validated_data)

    def validate_medicine_id(self, value):
        from apps.catalog.models import Medicine

        if not Medicine.objects.filter(pk=value, is_active=True).exists():
            raise serializers.ValidationError("Médicament inconnu.")
        return value

    def validate_price_bif(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("Le prix ne peut pas être négatif.")
        return value
