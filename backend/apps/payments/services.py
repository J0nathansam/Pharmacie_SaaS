"""Validation des paiements et activation des abonnements."""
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
    """Valide un paiement, émet un reçu et active l'abonnement."""
    payment.status = Payment.Status.VALIDATED
    payment.validator = validator
    payment.validated_at = timezone.now()
    payment.reason = reason
    payment.save(update_fields=["status", "validator", "validated_at", "reason"])
    Receipt.objects.create(payment=payment, number=next_receipt_number())
    Subscription.objects.filter(pharmacy=payment.subscription.pharmacy).update(
        status=Subscription.Status.ACTIVE, updated_at=timezone.now()
    )
    AuditLog.objects.create(
        actor=validator, action="payment_validated", object_type="payment",
        object_id=str(payment.pk), result=Payment.Status.VALIDATED, reason=reason,
    )
    return payment
