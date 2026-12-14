"""Paiements déclarés et reçus numérotés."""
from django.conf import settings
from django.db import models

from apps.subscriptions.models import Subscription


class Payment(models.Model):
    """Déclaration de paiement ; jamais de PIN ni secret de portefeuille."""

    class Method(models.TextChoices):
        ESPECES = "especes", "Espèces"
        LUMICASH = "lumicash", "Lumicash"
        ECOCASH = "ecocash", "EcoCash"

    class Status(models.TextChoices):
        PENDING = "en_attente", "En attente"
        SUBMITTED = "soumis", "Soumis"
        IN_REVIEW = "en_verification", "En vérification"
        VALIDATED = "valide", "Validé"
        REJECTED = "rejete", "Rejeté"
        REFUNDED = "rembourse", "Remboursé"
        CANCELLED = "annule", "Annulé"

    subscription = models.ForeignKey(Subscription, on_delete=models.PROTECT, related_name="payments")
    amount_bif = models.DecimalField(max_digits=12, decimal_places=2)
    method = models.CharField(max_length=20, choices=Method.choices)
    reference = models.CharField(max_length=100)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    validator = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    validated_at = models.DateTimeField(null=True, blank=True)
    reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["method", "reference"], name="uniq_payment_reference"),
        ]


class Receipt(models.Model):
    """Reçu numéroté unique et non réutilisable."""

    payment = models.OneToOneField(Payment, on_delete=models.PROTECT, related_name="receipt")
    number = models.CharField(max_length=50, unique=True)
    issued_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.number
