"""RED gate — l'admin peut rejeter une déclaration de paiement."""
import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient
from datetime import timedelta

from apps.accounts.models import User
from apps.payments.models import Payment
from apps.pharmacies.models import Pharmacy
from apps.subscriptions.models import Plan, Subscription

pytestmark = pytest.mark.django_db


def _payment():
    pharmacy = Pharmacy.objects.create(name="A")
    plan, _ = Plan.objects.get_or_create(
        code="pilote", defaults={"price_bif": 0, "duration_days": 60}
    )
    sub = Subscription.objects.create(
        pharmacy=pharmacy, plan=plan,
        starts_at=timezone.now(), ends_at=timezone.now() + timedelta(days=10),
    )
    return Payment.objects.create(
        subscription=sub, amount_bif=10000,
        method=Payment.Method.LUMICASH, reference="TX-REJECT",
    )


def test_admin_can_reject_payment_with_reason():
    payment = _payment()
    admin = User.objects.create_user(email="admin@b.bi", google_sub="admin", is_staff=True)
    client = APIClient()
    client.force_login(admin, backend="apps.accounts.backends.GoogleOIDCBackend")
    response = client.post(
        reverse("payment-reject", args=[payment.pk]),
        {"reason": "Référence introuvable"}, format="json",
    )
    assert response.status_code == 200
    payment.refresh_from_db()
    assert payment.status == Payment.Status.REJECTED
    assert payment.reason == "Référence introuvable"


def test_ordinary_user_cannot_reject_payment():
    payment = _payment()
    user = User.objects.create_user(email="u@b.bi", google_sub="u", is_staff=False)
    client = APIClient()
    client.force_login(user, backend="apps.accounts.backends.GoogleOIDCBackend")
    response = client.post(
        reverse("payment-reject", args=[payment.pk]),
        {"reason": "x"}, format="json",
    )
    assert response.status_code == 403
