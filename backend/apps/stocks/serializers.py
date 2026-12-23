"""Sérialiseurs du stock — pharmacy_id jamais accepté du client."""
from django.utils import timezone
from rest_framework import serializers

from apps.stocks.models import StockItem


class StockItemSerializer(serializers.ModelSerializer):
    pharmacy_id = serializers.IntegerField(read_only=True)
    medicine_id = serializers.IntegerField(write_only=True, required=False)
    medicine_name = serializers.CharField(source="medicine.generic_name", read_only=True)
    dosage = serializers.CharField(source="medicine.dosage", required=False, allow_blank=True)
    # Ajout libre depuis la recherche du pharmacien : crée le médicament au besoin.
    new_medicine_name = serializers.CharField(write_only=True, required=False, allow_blank=True)
    new_dosage = serializers.CharField(write_only=True, required=False, allow_blank=True)
    confirmed_by = serializers.IntegerField(source="confirmed_by_id", read_only=True, allow_null=True)

    class Meta:
        model = StockItem
        fields = [
            "id", "pharmacy_id", "medicine_id", "medicine_name", "dosage",
            "new_medicine_name", "new_dosage", "available", "price_bif",
            "last_confirmed_at", "confirmed_by",
        ]
        read_only_fields = ["id", "pharmacy_id", "medicine_name", "last_confirmed_at", "confirmed_by"]

    def validate(self, attrs):
        if self.instance is not None:
            return attrs  # PATCH : medicine_id n'est pas requis
        if not attrs.get("medicine_id") and not (attrs.get("new_medicine_name") or "").strip():
            raise serializers.ValidationError(
                {"medicine_id": "Sélectionnez un médicament ou saisissez son nom."}
            )
        return attrs

    def create(self, validated_data):
        from apps.catalog.models import Medicine

        name = (validated_data.pop("new_medicine_name", "") or "").strip()
        dosage = (validated_data.pop("new_dosage", "") or "").strip()
        medicine_id = validated_data.pop("medicine_id", None)
        if medicine_id:
            medicine = Medicine.objects.filter(pk=medicine_id, is_active=True).first()
            if medicine is None:
                raise serializers.ValidationError({"medicine_id": "Médicament inconnu."})
            if dosage:
                medicine.dosage = dosage
                medicine.save(update_fields=["dosage", "updated_at"])
        else:
            medicine, _ = Medicine.objects.get_or_create(
                generic_name=name, form="", dosage=dosage,
                defaults={"is_active": True},
            )
        validated_data["medicine"] = medicine
        validated_data.setdefault("last_confirmed_at", timezone.now())
        return StockItem.objects.create(**validated_data)

    def update(self, instance, validated_data):
        med_data = validated_data.pop("medicine", None)
        if med_data and "dosage" in med_data:
            instance.medicine.dosage = med_data["dosage"] or ""
            instance.medicine.save(update_fields=["dosage", "updated_at"])
        for k, v in validated_data.items():
            setattr(instance, k, v)
        instance.save()
        return instance

    def validate_price_bif(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("Le prix ne peut pas être négatif.")
        return value
