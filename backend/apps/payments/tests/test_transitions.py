"""Gardes de transition et validation stricte du prix BIF."""
import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient
from datetime import timedelta

from apps.accounts.models import User
from apps.payments.models import Payment
from apps.payments.services import reject_payment, validate_payment
from apps.pharmacies.models import Pharmacy
from apps.subscriptions.models import Plan, Subscription

pytestmark = pytest.mark.django_db


def _admin():
    user = User.objects.create_user(email="admin@b.bi", google_sub="admin", is_staff=True)
    client = APIClient()
    client.force_login(user, backend="apps.accounts.backends.GoogleOIDCBackend")
    return user, client


def _payment(status=Payment.Status.PENDING):
    pharmacy = Pharmacy.objects.create(name="T")
    Subscription.objects.filter(pharmacy=pharmacy).delete()
    plan, _ = Plan.objects.get_or_create(
        code="mensuel", defaults={"price_bif": 25000, "duration_days": 30}
    )
    sub = Subscription.objects.create(
        pharmacy=pharmacy, plan=plan,
        starts_at=timezone.now(), ends_at=timezone.now() + timedelta(days=10),
    )
    return Payment.objects.create(
        subscription=sub, amount_bif=25000,
        method=Payment.Method.LUMICASH,
        reference=f"TX-{status}-{pharmacy.pk}", status=status,
    )


def test_cannot_reject_a_validated_payment():
    admin, _ = _admin()
    payment = _payment(Payment.Status.VALIDATED)
    with pytest.raises(ValueError, match="Transition impossible"):
        reject_payment(payment, admin, "motif")


def test_cannot_validate_a_rejected_payment():
    admin, _ = _admin()
    payment = _payment(Payment.Status.REJECTED)
    with pytest.raises(ValueError, match="Transition impossible"):
        validate_payment(payment, admin)


def test_api_returns_409_on_invalid_transition():
    admin, client = _admin()
    payment = _payment(Payment.Status.VALIDATED)
    response = client.post(
        reverse("payment-reject", args=[payment.pk]),
        {"reason": "annule"}, format="json",
    )
    assert response.status_code == 409


def test_admin_price_rejects_nan_and_inf():
    _, client = _admin()
    plan, _ = Plan.objects.get_or_create(
        code="mensuel", defaults={"price_bif": 25000, "duration_days": 30}
    )
    plan.price_bif = 25000  # garantit un point de départ sain
    plan.save(update_fields=["price_bif"])
    for value in ("nan", "inf", "-5", "12.5", "1e11"):
        response = client.patch(
            reverse("admin-plan-detail", args=["mensuel"]),
            {"price_bif": value}, format="json",
        )
        assert response.status_code == 400, value
    assert float(Plan.objects.get(code="mensuel").price_bif) == 25000
