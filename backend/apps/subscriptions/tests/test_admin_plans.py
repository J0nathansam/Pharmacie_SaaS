"""RED gates — l'admin modifie les tarifs BIF depuis son espace."""
import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.subscriptions.models import Plan

pytestmark = pytest.mark.django_db


def _client(staff=False):
    user = User.objects.create_user(
        email="admin@b.bi" if staff else "user@b.bi",
        google_sub="admin" if staff else "user", is_staff=staff,
    )
    client = APIClient()
    client.force_login(user, backend="apps.accounts.backends.GoogleOIDCBackend")
    return client


def test_admin_can_update_monthly_price_in_bif():
    Plan.objects.update_or_create(
        code="mensuel", defaults={"price_bif": 25000, "duration_days": 30}
    )
    response = _client(staff=True).patch(
        reverse("admin-plan-detail", args=["mensuel"]),
        {"price_bif": 30000}, format="json",
    )
    assert response.status_code == 200
    Plan.objects.get(code="mensuel").refresh_from_db()
    assert float(Plan.objects.get(code="mensuel").price_bif) == 30000


def test_admin_can_update_yearly_price_in_bif():
    Plan.objects.update_or_create(
        code="annuel", defaults={"price_bif": 250000, "duration_days": 365}
    )
    response = _client(staff=True).patch(
        reverse("admin-plan-detail", args=["annuel"]),
        {"price_bif": 275000}, format="json",
    )
    assert response.status_code == 200
    assert float(Plan.objects.get(code="annuel").price_bif) == 275000


def test_admin_cannot_set_negative_or_zero_price():
    Plan.objects.update_or_create(
        code="mensuel", defaults={"price_bif": 25000, "duration_days": 30}
    )
    response = _client(staff=True).patch(
        reverse("admin-plan-detail", args=["mensuel"]),
        {"price_bif": 0}, format="json",
    )
    assert response.status_code == 400
    assert float(Plan.objects.get(code="mensuel").price_bif) == 25000


def test_non_staff_cannot_update_price():
    response = _client(staff=False).patch(
        reverse("admin-plan-detail", args=["mensuel"]),
        {"price_bif": 1}, format="json",
    )
    assert response.status_code == 403


def test_plans_endpoint_reflects_admin_price_change():
    """Le pharmacien voit le nouveau prix sans toucher au frontend."""
    Plan.objects.update_or_create(
        code="annuel", defaults={"price_bif": 250000, "duration_days": 365}
    )
    _client(staff=True).patch(
        reverse("admin-plan-detail", args=["annuel"]),
        {"price_bif": 275000}, format="json",
    )
    data = APIClient().get(reverse("subscription-plans")).data["data"]
    yearly = next(p for p in data if p["code"] == "annuel")
    assert float(yearly["price_bif"]) == 275000
