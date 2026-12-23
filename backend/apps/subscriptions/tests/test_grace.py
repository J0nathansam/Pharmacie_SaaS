"""Tests de la période de grâce et de la réactivation (refactor lot 5)."""
from datetime import timedelta

import pytest
from django.utils import timezone

from apps.pharmacies.models import Pharmacy
from apps.subscriptions.models import Plan, Subscription

pytestmark = pytest.mark.django_db


def _subscription(days_left, grace_days=7, status=Subscription.Status.ACTIVE):
    pharmacy = Pharmacy.objects.create(
        name=f"P{days_left}", status=Pharmacy.Status.VALIDEE
    )
    Subscription.objects.filter(pharmacy=pharmacy).delete()
    plan, _ = Plan.objects.get_or_create(code="pilote", defaults={"price_bif": 0, "duration_days": 60})
    return Subscription.objects.create(
        pharmacy=pharmacy, plan=plan,
        starts_at=timezone.now() - timedelta(days=10),
        ends_at=timezone.now() + timedelta(days=days_left),
        grace_days=grace_days, status=status,
    )


def test_subscription_in_grace_still_publicly_visible():
    subscription = _subscription(-3)
    assert Subscription.objects.is_publicly_visible(subscription.pharmacy)


def test_subscription_after_grace_is_hidden():
    subscription = _subscription(-8)
    assert not Subscription.objects.is_publicly_visible(subscription.pharmacy)


def test_suspended_subscription_is_hidden():
    subscription = _subscription(10, status=Subscription.Status.SUSPENDED)
    assert not Subscription.objects.is_publicly_visible(subscription.pharmacy)


def test_grace_days_configurable():
    subscription = _subscription(-5, grace_days=2)
    assert not Subscription.objects.is_publicly_visible(subscription.pharmacy)
