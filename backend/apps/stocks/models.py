"""Disponibilités déclarées par les pharmacies."""
from django.conf import settings
from django.db import models

from apps.catalog.models import Medicine
from apps.pharmacies.models import Pharmacy


class StockItem(models.Model):
    """Une ligne de stock : disponibilité, prix facultatif, fraîcheur et audit."""

    pharmacy = models.ForeignKey(Pharmacy, on_delete=models.CASCADE, related_name="stocks")
    medicine = models.ForeignKey(Medicine, on_delete=models.CASCADE, related_name="stocks")
    available = models.BooleanField(default=True)
    price_bif = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    last_confirmed_at = models.DateTimeField()
    confirmed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["pharmacy", "medicine"], name="uniq_stock_pharmacy_medicine"),
        ]
        indexes = [
            models.Index(fields=["pharmacy", "available", "last_confirmed_at"]),
        ]

    def __str__(self):
        return f"{self.pharmacy.name} — {self.medicine.generic_name}"
