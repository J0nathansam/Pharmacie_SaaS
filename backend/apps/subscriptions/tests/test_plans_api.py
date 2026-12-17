"""RED gates — tarifs mensuel/annuel servis par l'API et statut de demande.

Le prix ne doit jamais être codé en dur dans le frontend : il vient de la DB
(Plan), exposé via GET /subscriptions/plans/. Le pharmacien doit aussi voir
où en est sa demande (en cours d'examen / déjà validée).
"""
import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient
from datetime import timedelta

from apps.accounts.models import User
from apps.payments.models import Payment
from apps.pharmacies.models import Membership, Pharmacy
from apps.subscriptions.models import Plan, Subscription

pytestmark = pytest.mark.django_db


def _member(email="a@b.bi"):
    pharmacy = Pharmacy.objects.create(name="A")
    user = User.objects.create_user(email=email, google_sub=email, is_staff=False)
    Membership.objects.create(
        user=user, pharmacy=pharmacy,
        role=Membership.Role.TITULAIRE, status=Membership.Status.ACCEPTE,
    )
    return user, pharmacy


def _login(user):
    client = APIClient()
    client.force_login(user, backend="apps.accounts.backends.GoogleOIDCBackend")
    return client


def test_plans_endpoint_exposes_monthly_and_yearly_prices():
    """Les formules mensuelle/annuelle et leurs prix viennent de la DB."""
    Plan.objects.update_or_create(
        code="mensuel", defaults={"price_bif": 25000, "duration_days": 30, "is_active": True}
    )
    Plan.objects.update_or_create(
        code="annuel", defaults={"price_bif": 250000, "duration_days": 365, "is_active": True}
    )
    response = APIClient().get(reverse("subscription-plans"))
    assert response.status_code == 200
    data = response.data["data"]
    monthly = next(p for p in data if p["code"] == "mensuel")
    yearly = next(p for p in data if p["code"] == "annuel")
    assert float(monthly["price_bif"]) == 25000
    assert float(yearly["price_bif"]) == 250000
    assert monthly["duration_days"] == 30
    assert yearly["duration_days"] == 365


def test_subscription_me_exposes_pending_payment_status():
    """Une déclaration en attente est visible comme 'en cours d'examen'."""
    user, pharmacy = _member()
    plan, _ = Plan.objects.get_or_create(
        code="pilote", defaults={"price_bif": 0, "duration_days": 60}
    )
    sub = Subscription.objects.create(
        pharmacy=pharmacy, plan=plan,
        starts_at=timezone.now(), ends_at=timezone.now() + timedelta(days=10),
    )
    Payment.objects.create(
        subscription=sub, amount_bif=10000,
        method=Payment.Method.LUMICASH, reference="TX-PENDING",
        status=Payment.Status.PENDING,
    )
    response = _login(user).get(reverse("subscription-me"))
    assert response.status_code == 200
    data = response.data["data"]
    assert data["pending_payment"] is True
    assert data["payment_status"] == Payment.Status.PENDING


def test_subscription_me_reports_validated_payment():
    """Un paiement validé est signalé comme tel au pharmacien."""
    user, pharmacy = _member()
    plan, _ = Plan.objects.get_or_create(
        code="pilote", defaults={"price_bif": 0, "duration_days": 60}
    )
    sub = Subscription.objects.create(
        pharmacy=pharmacy, plan=plan,
        starts_at=timezone.now(), ends_at=timezone.now() + timedelta(days=10),
    )
    Payment.objects.create(
        subscription=sub, amount_bif=10000,
        method=Payment.Method.LUMICASH, reference="TX-OK",
        status=Payment.Status.VALIDATED,
    )
    response = _login(user).get(reverse("subscription-me"))
    assert response.status_code == 200
    data = response.data["data"]
    assert data["pending_payment"] is False
    assert data["payment_status"] == Payment.Status.VALIDATED


def test_subscription_me_without_payment_has_no_status():
    """Sans déclaration, pas de statut de demande (formule pilote)."""
    user, pharmacy = _member()
    plan, _ = Plan.objects.get_or_create(
        code="pilote", defaults={"price_bif": 0, "duration_days": 60}
    )
    Subscription.objects.create(
        pharmacy=pharmacy, plan=plan,
        starts_at=timezone.now(), ends_at=timezone.now() + timedelta(days=10),
    )
    response = _login(user).get(reverse("subscription-me"))
    assert response.data["data"]["payment_status"] is None
    assert response.data["data"]["pending_payment"] is False
