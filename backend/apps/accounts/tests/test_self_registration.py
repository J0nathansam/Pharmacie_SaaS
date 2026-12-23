"""RED gates — un pharmacien connecté via Google crée sa pharmacie depuis son espace."""
import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.pharmacies.models import Membership, Pharmacy
from apps.subscriptions.models import Plan, Subscription

pytestmark = pytest.mark.django_db


def _login():
    user = User.objects.create_user(
        email="pharmacien@gmail.com", google_sub="google-sub-123", is_staff=False
    )
    client = APIClient()
    client.force_login(user, backend="apps.accounts.backends.GoogleOIDCBackend")
    return user, client


def test_connected_user_without_pharmacy_can_register_one():
    user, client = _login()
    # La fixture globale crée un abonnement fantôme : on repart proprement.
    Subscription.objects.all().delete()
    response = client.post(reverse("auth-register-pharmacy"), {
        "google_sub": "google-sub-123",
        "email": "pharmacien@gmail.com",
        "pharmacy_name": "Pharmacie du Centre",
        "address": "Bujumbura",
        "phone": "+25779999999",
        "license_number": "AB-1234",
    }, format="json")
    assert response.status_code in (200, 201)
    assert response.data["success"] is True
    pharmacy = Pharmacy.objects.get(name="Pharmacie du Centre")
    assert pharmacy.status == Pharmacy.Status.BROUILLON
    assert Membership.objects.filter(
        user=user, pharmacy=pharmacy, status=Membership.Status.ACCEPTE
    ).exists()
    sub = Subscription.objects.filter(pharmacy=pharmacy, plan__code="pilote").first()
    assert sub is not None
    assert sub.status == "pending"
    assert sub.effective_status() == "en_attente"


def test_registered_pharmacy_is_not_publicly_visible_before_admin_validation():
    from apps.subscriptions.models import Subscription as Sub

    _, client = _login()
    client.post(reverse("auth-register-pharmacy"), {
        "google_sub": "google-sub-123",
        "email": "pharmacien@gmail.com",
        "pharmacy_name": "Pharmacie Test",
        "license_number": "AB-1234",
    }, format="json")
    pharmacy = Pharmacy.objects.get(name="Pharmacie Test")
    assert not Sub.objects.is_publicly_visible(pharmacy)


@pytest.mark.django_db
def test_production_registration_uses_session_not_client_identity(settings):
    settings.DEBUG = False
    user, client = _login()
    response = client.post(reverse("auth-register-pharmacy"), {
        "pharmacy_name": "Pharmacie Session",
        "license_number": "AB-9999",
    }, format="json")
    assert response.status_code in (200, 201)
    assert response.data["success"] is True
    assert Membership.objects.filter(user=user, pharmacy__name="Pharmacie Session").exists()
