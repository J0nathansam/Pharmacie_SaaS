"""RED — le pilote de 10 jours démarre à la validation de l'inscription par l'admin."""
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.pharmacies.models import Membership, Pharmacy
from apps.pharmacies.services import change_status
from apps.subscriptions.models import Plan, Subscription

pytestmark = pytest.mark.django_db


def _pharmacy_pending():
    """Reproduit l'état créé par l'inscription : brouillon + pilote en attente."""
    p = Pharmacy.objects.create(name="Pharma Attente", status=Pharmacy.Status.BROUILLON)
    Subscription.objects.filter(pharmacy=p).delete()
    plan, _ = Plan.objects.get_or_create(
        code="pilote", defaults={"price_bif": 0, "duration_days": 10}
    )
    sub = Subscription.objects.create(
        pharmacy=p, plan=plan,
        starts_at=timezone.now() + timedelta(days=3650),  # pas encore démarré
        ends_at=timezone.now() + timedelta(days=3660),
        status=Subscription.Status.PENDING,
    )
    return p, sub


def test_pending_pilot_is_not_visible_and_reports_attente():
    p, sub = _pharmacy_pending()
    assert not Subscription.objects.is_publicly_visible(p)
    assert sub.effective_status() == "en_attente"

    user = User.objects.create_user(email="att@b.bi", google_sub="sub-att")
    Membership.objects.create(
        user=user, pharmacy=p,
        role=Membership.Role.TITULAIRE, status=Membership.Status.ACCEPTE,
    )
    c = APIClient()
    c.force_login(user, backend="apps.accounts.backends.GoogleOIDCBackend")
    data = c.get(reverse("subscription-me")).data["data"]
    assert data["effective_status"] == "en_attente"
    assert data["publicly_visible"] is False


def test_admin_validation_starts_ten_day_pilot():
    p, sub = _pharmacy_pending()
    change_status(p, Pharmacy.Status.VALIDEE, reason="Autorisation vérifiée")
    sub.refresh_from_db()
    assert sub.status == Subscription.Status.ACTIVE
    now = timezone.now()
    assert abs((sub.starts_at - now).total_seconds()) < 5
    assert 9 <= (sub.ends_at - now).days <= 10
    assert Subscription.objects.is_publicly_visible(p)


def test_admin_validation_is_idempotent_on_pilot():
    p, sub = _pharmacy_pending()
    change_status(p, Pharmacy.Status.VALIDEE)
    sub.refresh_from_db()
    first_end = sub.ends_at
    change_status(p, Pharmacy.Status.VALIDEE)
    sub.refresh_from_db()
    assert sub.ends_at == first_end
