"""Tests des modèles abonnements et paiements (RED gates lot 5)."""
from datetime import timedelta

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.payments.models import Payment, Receipt
from apps.pharmacies.models import Pharmacy
from apps.subscriptions.models import Plan, Subscription

pytestmark = pytest.mark.django_db


def test_plan_prices_are_in_bif():
    # `mensuel` est créé par la migration de seed : get_or_create évite le doublon.
    plan, _ = Plan.objects.get_or_create(
        code="mensuel", defaults={"price_bif": 10000, "duration_days": 30}
    )
    assert plan.price_bif > 0  # prix en BIF, configuré en DB (pas codé en dur)
    assert "FBu" in str(plan) or "BIF" in str(plan) or str(plan.price_bif) in str(plan)


def test_subscription_defaults_to_grace_period():
    pharmacy = Pharmacy.objects.create(name="A")
    plan = Plan.objects.create(code="pilote", price_bif=0, duration_days=60)
    subscription = Subscription.objects.create(
        pharmacy=pharmacy, plan=plan,
        starts_at=timezone.now(), ends_at=timezone.now() + timedelta(days=60),
    )
    assert subscription.status == Subscription.Status.ACTIVE
    assert subscription.grace_days == 7


def test_expired_subscription_is_not_publicly_visible():
    pharmacy = Pharmacy.objects.create(name="A", status=Pharmacy.Status.VALIDEE)
    plan, _ = Plan.objects.get_or_create(
        code="mensuel", defaults={"price_bif": 10000, "duration_days": 30}
    )
    Subscription.objects.filter(pharmacy=pharmacy).delete()
    Subscription.objects.create(
        pharmacy=pharmacy, plan=plan,
        starts_at=timezone.now() - timedelta(days=40),
        ends_at=timezone.now() - timedelta(days=10),
        status=Subscription.Status.EXPIRED,
    )
    assert not Subscription.objects.is_publicly_visible(pharmacy)


def test_receipt_number_is_unique():
    pharmacy = Pharmacy.objects.create(name="A")
    plan = Plan.objects.create(code="pilote", price_bif=0, duration_days=60)
    subscription = Subscription.objects.create(
        pharmacy=pharmacy, plan=plan, starts_at=timezone.now(),
        ends_at=timezone.now() + timedelta(days=60),
    )
    payment = Payment.objects.create(
        subscription=subscription, amount_bif=10000,
        method=Payment.Method.ESPECES, reference="R-1",
    )
    Receipt.objects.create(payment=payment, number="REC-000001")
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            payment2 = Payment.objects.create(
                subscription=subscription, amount_bif=10000,
                method=Payment.Method.ESPECES, reference="R-2",
            )
            Receipt.objects.create(payment=payment2, number="REC-000001")


def test_payment_status_defaults_to_pending():
    pharmacy = Pharmacy.objects.create(name="A")
    plan = Plan.objects.create(code="pilote", price_bif=0, duration_days=60)
    subscription = Subscription.objects.create(
        pharmacy=pharmacy, plan=plan, starts_at=timezone.now(),
        ends_at=timezone.now() + timedelta(days=60),
    )
    payment = Payment.objects.create(
        subscription=subscription, amount_bif=10000,
        method=Payment.Method.LUMICASH, reference="TX-123",
    )
    assert payment.status == Payment.Status.PENDING
