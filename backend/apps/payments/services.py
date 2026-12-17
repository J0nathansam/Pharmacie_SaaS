"""Validation des paiements et activation des abonnements."""
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from apps.payments.models import Payment, Receipt
from apps.pharmacies.models import AuditLog
from apps.subscriptions.models import Subscription


def next_receipt_number():
    """Numérotation serveur unique et non réutilisable."""
    last = Receipt.objects.order_by("-id").first()
    number = (int(last.number.split("-")[-1]) + 1) if last else 1
    return f"REC-{number:06d}"


@transaction.atomic
def validate_payment(payment, validator, reason=""):
    """Valide un paiement, émet un reçu et active l'abonnement.

    Idempotent : un paiement déjà validé n'émet pas de second reçu et ne
    prolonge pas une deuxième fois l'abonnement.
    """
    if payment.status == Payment.Status.VALIDATED:
        return payment
    payment.status = Payment.Status.VALIDATED
    payment.validator = validator
    payment.validated_at = timezone.now()
    payment.reason = reason
    payment.save(update_fields=["status", "validator", "validated_at", "reason"])
    Receipt.objects.get_or_create(
        payment=payment, defaults={"number": next_receipt_number()}
    )
    subscription = payment.subscription
    # D4 : on prolonge sans perdre les jours restants.
    base = max(subscription.ends_at, timezone.now())
    subscription.ends_at = base + timedelta(days=subscription.plan.duration_days)
    subscription.status = Subscription.Status.ACTIVE
    subscription.save(update_fields=["ends_at", "status", "updated_at"])
    AuditLog.objects.create(
        actor=validator, action="payment_validated", object_type="payment",
        object_id=str(payment.pk), result=Payment.Status.VALIDATED, reason=reason,
    )
    return payment


@transaction.atomic
def reject_payment(payment, validator, reason=""):
    """Rejette une déclaration, sans émettre de reçu ni prolonger l'abonnement."""
    payment.status = Payment.Status.REJECTED
    payment.validator = validator
    payment.validated_at = timezone.now()
    payment.reason = reason
    payment.save(update_fields=["status", "validator", "validated_at", "reason"])
    AuditLog.objects.create(
        actor=validator, action="payment_rejected", object_type="payment",
        object_id=str(payment.pk), result=Payment.Status.REJECTED, reason=reason,
    )
    return payment
