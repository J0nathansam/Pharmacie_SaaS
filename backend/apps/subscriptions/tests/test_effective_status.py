"""RED gates — statut effectif d'échéance et idempotence du réabonnement."""
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.payments.models import Payment, Receipt
from apps.payments.services import validate_payment
from apps.pharmacies.models import Membership, Pharmacy
from apps.subscriptions.models import Plan, Subscription

pytestmark = pytest.mark.django_db


def _member(email="a@b.bi"):
    pharmacy = Pharmacy.objects.create(name="A", status=Pharmacy.Status.VALIDEE)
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


def _subscription(pharmacy, days_left, grace_days=7, status=Subscription.Status.ACTIVE):
    plan, _ = Plan.objects.get_or_create(
        code="mensuel", defaults={"price_bif": 25000, "duration_days": 30}
    )
    # La fixture globale crée un abonnement actif : on le remplace par le nôtre.
    Subscription.objects.filter(pharmacy=pharmacy).delete()
    return Subscription.objects.create(
        pharmacy=pharmacy, plan=plan,
        starts_at=timezone.now() - timedelta(days=40),
        ends_at=timezone.now() + timedelta(days=days_left),
        grace_days=grace_days, status=status,
    )


def test_me_reports_active_status_and_days_left():
    user, pharmacy = _member()
    _subscription(pharmacy, 20)
    data = _login(user).get(reverse("subscription-me")).data["data"]
    assert data["effective_status"] == "active"
    assert 18 <= data["days_left"] <= 20
    assert data["publicly_visible"] is True


def test_me_reports_grace_status_when_expired_within_grace():
    user, pharmacy = _member()
    _subscription(pharmacy, -3)
    data = _login(user).get(reverse("subscription-me")).data["data"]
    assert data["effective_status"] == "grace"
    assert data["publicly_visible"] is True


def test_me_reports_expired_status_after_grace():
    user, pharmacy = _member()
    _subscription(pharmacy, -10)
    data = _login(user).get(reverse("subscription-me")).data["data"]
    assert data["effective_status"] == "expired"
    assert data["publicly_visible"] is False


def test_me_reports_suspended_status():
    user, pharmacy = _member()
    _subscription(pharmacy, 20, status=Subscription.Status.SUSPENDED)
    data = _login(user).get(reverse("subscription-me")).data["data"]
    assert data["effective_status"] == "suspended"
    assert data["publicly_visible"] is False


def test_revalidating_same_payment_is_idempotent():
    """Re-valider ne doit ni émettre un 2e reçu ni prolonger 2 fois."""
    user, pharmacy = _member()
    sub = _subscription(pharmacy, 20)
    payment = Payment.objects.create(
        subscription=sub, amount_bif=25000,
        method=Payment.Method.LUMICASH, reference="TX-IDEMPOTENT",
    )
    admin = User.objects.create_user(email="admin@b.bi", google_sub="admin", is_staff=True)
    validate_payment(payment, admin)
    sub.refresh_from_db()
    first_end = sub.ends_at
    # Deuxième validation du même paiement : doit être sans effet.
    validate_payment(payment, admin)
    sub.refresh_from_db()
    assert Receipt.objects.filter(payment=payment).count() == 1
    assert sub.ends_at == first_end
