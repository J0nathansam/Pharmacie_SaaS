"""Formules et abonnements des pharmacies."""
from datetime import timedelta

from django.db import models
from django.utils import timezone

from apps.pharmacies.models import Pharmacy


class Plan(models.Model):
    """Formule d'abonnement ; prix en BIF, jamais codé dans le frontend."""

    code = models.CharField(max_length=50, unique=True)
    price_bif = models.DecimalField(max_digits=12, decimal_places=2)
    duration_days = models.PositiveIntegerField()
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.code} — {self.price_bif} FBu"


class SubscriptionQuerySet(models.QuerySet):
    def is_publicly_visible(self, pharmacy):
        """Visible publiquement si active ou dans sa période de grâce (§4.3)."""
        now = timezone.now()
        return self.filter(
            pharmacy=pharmacy,
            starts_at__lte=now,
            ends_at__gte=now - timedelta(days=7),
        ).exclude(status__in=[
            Subscription.Status.EXPIRED,
            Subscription.Status.SUSPENDED,
            Subscription.Status.CLOSED,
        ]).exists()

    def publicly_visible_pharmacies(self):
        """Pharmacies dont l'abonnement autorise la publication."""
        now = timezone.now()
        ids = self.filter(
            starts_at__lte=now,
            ends_at__gte=now - timedelta(days=7),
        ).exclude(status__in=[
            Subscription.Status.EXPIRED,
            Subscription.Status.SUSPENDED,
            Subscription.Status.CLOSED,
        ]).values_list("pharmacy_id", flat=True)
        return Pharmacy.objects.filter(pk__in=ids)


class Subscription(models.Model):
    """Abonnement d'une pharmacie, avec période de grâce configurable."""

    class Status(models.TextChoices):
        ACTIVE = "active", "Actif"
        GRACE = "grace", "Période de grâce"
        EXPIRED = "expired", "Expiré"
        SUSPENDED = "suspended", "Suspendu"
        CLOSED = "closed", "Clôturé"

    pharmacy = models.ForeignKey(Pharmacy, on_delete=models.CASCADE, related_name="subscriptions")
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name="subscriptions")
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    grace_days = models.PositiveIntegerField(default=7)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = SubscriptionQuerySet.as_manager()

    def __str__(self):
        return f"{self.pharmacy.name} — {self.plan.code}"
