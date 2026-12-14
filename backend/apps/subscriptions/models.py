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
    HIDDEN_STATUSES = ("expired", "suspended", "closed")

    def _publishable_queryset(self):
        now = timezone.now()
        # La grâce est propre à chaque abonnement : comparison en Python.
        candidates = self.filter(starts_at__lte=now).exclude(status__in=self.HIDDEN_STATUSES)
        return [
            sub for sub in candidates
            if sub.ends_at >= now - timedelta(days=sub.grace_days)
        ]

    def is_publicly_visible(self, pharmacy):
        """Visible publiquement si active ou dans sa période de grâce (§4.3)."""
        return any(sub.pharmacy_id == pharmacy.pk for sub in self._publishable_queryset())

    def publicly_visible_pharmacies(self):
        """Pharmacies dont l'abonnement autorise la publication."""
        ids = {sub.pharmacy_id for sub in self._publishable_queryset()}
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
