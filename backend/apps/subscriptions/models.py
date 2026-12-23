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
    def _publishable_queryset(self):
        now = timezone.now()
        # La grâce est propre à chaque abonnement : comparison en Python.
        return [
            sub for sub in self.all()
            if sub.is_publishable(now)
        ]

    def is_publicly_visible(self, pharmacy):
        """Visible publiquement si pharmacie validée ET abonnement actif ou en grâce."""
        if pharmacy.status != Pharmacy.Status.VALIDEE:
            return False
        return any(sub.pharmacy_id == pharmacy.pk for sub in self._publishable_queryset())

    def publicly_visible_pharmacies(self):
        """Pharmacies validées ET dont l'abonnement autorise la publication."""
        ids = {sub.pharmacy_id for sub in self._publishable_queryset()}
        return Pharmacy.objects.filter(
            pk__in=ids, status=Pharmacy.Status.VALIDEE
        )


class Subscription(models.Model):
    """Abonnement d'une pharmacie, avec période de grâce configurable."""

    HIDDEN_STATUSES = ("pending", "expired", "suspended", "closed")

    class Status(models.TextChoices):
        PENDING = "pending", "En attente de validation"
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

    def is_publishable(self, now=None):
        """Source unique de vérité pour la visibilité publique."""
        now = now or timezone.now()
        return (
            self.starts_at <= now
            and self.status not in self.HIDDEN_STATUSES
            and self.ends_at >= now - timedelta(days=self.grace_days)
        )

    def effective_status(self, now=None):
        """Statut métier affiché au pharmacien, cohérent avec is_publishable."""
        now = now or timezone.now()
        if self.status == self.Status.PENDING:
            return "en_attente"
        if self.status in (self.Status.SUSPENDED, self.Status.CLOSED):
            return "suspended"
        if self.status == self.Status.EXPIRED or self.ends_at < now - timedelta(days=self.grace_days):
            return "expired"
        if self.starts_at > now:
            return "pending"
        return "active" if self.ends_at >= now else "grace"

    def days_left(self, now=None):
        """Jours restants arrondis (évite la troncature de `.days`)."""
        now = now or timezone.now()
        return round((self.ends_at - now).total_seconds() / 86400)

    def __str__(self):
        return f"{self.pharmacy.name} — {self.plan.code}"


class ExpiryReminder(models.Model):
    """Journal des rappels envoyés : un seul envoi par palier et par jour."""

    subscription = models.ForeignKey(
        Subscription, on_delete=models.CASCADE, related_name="expiry_reminders"
    )
    tier = models.PositiveIntegerField()  # jours restants (7, 3, 1)
    sent_date = models.DateField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["subscription", "tier", "sent_date"],
                name="uniq_expiry_reminder_per_day",
            ),
        ]
