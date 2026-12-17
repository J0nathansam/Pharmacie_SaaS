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

    Idempotent et sérialisé : la ligne Payment est verrouillée pour éviter
    qu deux validations concurrentes prolongent deux fois l'abonnement.
    """
    payment = Payment.objects.select_for_update().get(pk=payment.pk)
    if payment.status == Payment.Status.VALIDATED:
        AuditLog.objects.get_or_create(
            actor=validator, action="payment_validated", object_type="payment",
            object_id=str(payment.pk), result="already_validated", reason=reason,
        )
        return payment
    if payment.status in (
        Payment.Status.REJECTED, Payment.Status.REFUNDED, Payment.Status.CANCELLED,
    ):
        raise ValueError(f"Transition impossible depuis le statut {payment.status}.")

    subscription = Subscription.objects.select_for_update().get(pk=payment.subscription_id)
    payment.status = Payment.Status.VALIDATED
    payment.validator = validator
    payment.validated_at = timezone.now()
    payment.reason = (reason or "").strip()
    payment.save(update_fields=["status", "validator", "validated_at", "reason"])
    # Le reçu n'est créé qu'une fois, même si deux appels arrivent en parallèle.
    if not Receipt.objects.filter(payment=payment).exists():
        Receipt.objects.create(payment=payment, number=next_receipt_number())
    # D4 : on prolonge sans perdre les jours restants.
    base = max(subscription.ends_at, timezone.now())
    subscription.ends_at = base + timedelta(days=subscription.plan.duration_days)
    subscription.status = Subscription.Status.ACTIVE
    subscription.save(update_fields=["ends_at", "status", "updated_at"])
    AuditLog.objects.create(
        actor=validator, action="payment_validated", object_type="payment",
        object_id=str(payment.pk), result=Payment.Status.VALIDATED, reason=payment.reason,
    )
    return payment


@transaction.atomic
def reject_payment(payment, validator, reason=""):
    """Rejette une déclaration, sans émettre de reçu ni prolonger l'abonnement."""
    payment = Payment.objects.select_for_update().get(pk=payment.pk)
    if payment.status == Payment.Status.REJECTED:
        return payment
    if payment.status in (
        Payment.Status.VALIDATED, Payment.Status.REFUNDED, Payment.Status.CANCELLED,
    ):
        raise ValueError(f"Transition impossible depuis le statut {payment.status}.")
    payment.status = Payment.Status.REJECTED
    payment.validator = validator
    payment.validated_at = timezone.now()
    payment.reason = (reason or "").strip()
    payment.save(update_fields=["status", "validator", "validated_at", "reason"])
    AuditLog.objects.create(
        actor=validator, action="payment_rejected", object_type="payment",
        object_id=str(payment.pk), result=Payment.Status.REJECTED, reason=payment.reason,
    )
    return payment
