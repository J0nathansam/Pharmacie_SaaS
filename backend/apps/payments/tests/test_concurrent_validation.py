"""H1 — la validation doit verrouiller la ligne pour sérialiser les appels."""
from datetime import timedelta
from unittest.mock import patch

import pytest
from django.utils import timezone

from apps.accounts.models import User
from apps.payments.models import Payment, Receipt
from apps.payments.services import validate_payment
from apps.pharmacies.models import Pharmacy
from apps.subscriptions.models import Plan, Subscription

pytestmark = pytest.mark.django_db


def _payment():
    pharmacy = Pharmacy.objects.create(name="Locking")
    Subscription.objects.filter(pharmacy=pharmacy).delete()
    plan, _ = Plan.objects.get_or_create(
        code="mensuel", defaults={"price_bif": 25000, "duration_days": 30}
    )
    sub = Subscription.objects.create(
        pharmacy=pharmacy, plan=plan,
        starts_at=timezone.now(), ends_at=timezone.now() + timedelta(days=10),
    )
    payment = Payment.objects.create(
        subscription=sub, amount_bif=25000,
        method=Payment.Method.LUMICASH, reference="TX-LOCK",
    )
    admin = User.objects.create_user(email="admin@b.bi", google_sub="admin", is_staff=True)
    return payment, admin


def test_validate_payment_uses_select_for_update():
    """La ligne Payment est verrouillée avant le test d'idempotence."""
    payment, admin = _payment()
    manager = Payment.objects
    original = manager.select_for_update
    calls = []

    def wrapped(*args, **kwargs):
        calls.append(True)
        return original(*args, **kwargs)

    with patch.object(Payment, "objects", manager):
        manager.select_for_update = wrapped
        try:
            validate_payment(payment, admin)
        finally:
            manager.select_for_update = original
    assert calls


def test_second_validation_is_noop_and_keeps_single_receipt():
    """Deux appels séquentiels = un seul prolongement et un seul reçu."""
    payment, admin = _payment()
    sub_id = payment.subscription_id
    validate_payment(payment, admin)
    first_end = Subscription.objects.get(pk=sub_id).ends_at
    validate_payment(Payment.objects.get(pk=payment.pk), admin)
    final_end = Subscription.objects.get(pk=sub_id).ends_at
    assert final_end == first_end
    assert Receipt.objects.filter(payment=payment).count() == 1
