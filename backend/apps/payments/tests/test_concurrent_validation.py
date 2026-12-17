"""H1 — la validation concurrente ne doit pas prolonger deux fois l'abonnement."""
from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor

import pytest
from django.db import connection
from django.utils import timezone

from apps.accounts.models import User
from apps.payments.models import Payment, Receipt
from apps.payments.services import validate_payment
from apps.pharmacies.models import Pharmacy
from apps.subscriptions.models import Plan, Subscription

pytestmark = pytest.mark.django_db(transaction=True)


def test_concurrent_validation_extends_only_once():
    pharmacy = Pharmacy.objects.create(name="Concurrency")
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
        method=Payment.Method.LUMICASH, reference="TX-CONCURRENT",
    )
    admin = User.objects.create_user(email="admin@b.bi", google_sub="admin", is_staff=True)

    def run():
        # Chaque thread travaille sur sa propre connexion.
        connection.close()
        validate_payment(Payment.objects.get(pk=payment.pk), admin)

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda _: run(), range(2)))

    sub.refresh_from_db()
    assert Receipt.objects.filter(payment=payment).count() == 1
    # 10 jours restants + 30 = 40, jamais 70.
    assert 39 <= (sub.ends_at - timezone.now()).days <= 40
