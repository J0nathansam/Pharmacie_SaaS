"""Tests des statuts de paiement et du reçu (refactor lot 5)."""
from datetime import timedelta

import pytest
from django.utils import timezone

from apps.payments.models import Payment, Receipt
from apps.payments.services import validate_payment
from apps.pharmacies.models import Pharmacy
from apps.subscriptions.models import Plan, Subscription

pytestmark = pytest.mark.django_db


def _payment():
    pharmacy = Pharmacy.objects.create(name="A")
    plan, _ = Plan.objects.get_or_create(code="pilote", defaults={"price_bif": 0, "duration_days": 60})
    Subscription.objects.filter(pharmacy=pharmacy).delete()
    subscription = Subscription.objects.create(
        pharmacy=pharmacy, plan=plan,
        starts_at=timezone.now(), ends_at=timezone.now() + timedelta(days=10),
    )
    return Payment.objects.create(
        subscription=subscription, amount_bif=10000,
        method=Payment.Method.LUMICASH, reference=f"TX-{pharmacy.pk}",
    )


def test_all_payment_statuses_are_accepted():
    assert len(Payment.Status.choices) == 7


def test_duplicate_reference_is_rejected():
    from django.db import IntegrityError, transaction

    payment = _payment()
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            Payment.objects.create(
                subscription=payment.subscription, amount_bif=10000,
                method=Payment.Method.LUMICASH, reference=payment.reference,
            )


def test_receipt_is_generated_only_once():
    from apps.accounts.models import User

    payment = _payment()
    admin = User.objects.create_user(email="admin@b.bi", google_sub="admin", is_staff=True)
    validate_payment(payment, admin)
    assert Receipt.objects.filter(payment=payment).count() == 1
    assert payment.receipt.number.startswith("REC-")


def test_validation_extends_subscription():
    from apps.accounts.models import User

    payment = _payment()
    admin = User.objects.create_user(email="admin@b.bi", google_sub="admin", is_staff=True)
    old_end = payment.subscription.ends_at
    validate_payment(payment, admin)
    payment.subscription.refresh_from_db()
    assert payment.subscription.ends_at > old_end
