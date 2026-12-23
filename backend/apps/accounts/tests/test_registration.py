"""Tests d'inscription pharmacie et d'invitation (RED gates)."""
import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.pharmacies.models import Membership, Pharmacy

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def dev_mode():
    """L'inscription locale (sans Google) n'est autorisee qu'en DEBUG."""
    from django.test import override_settings

    with override_settings(DEBUG=True):
        yield


def test_registration_requires_google_token_in_production():
    """En production, un google_sub fourni par le client sans jeton est refuse."""
    from django.test import override_settings

    with override_settings(DEBUG=False):
        response = APIClient().post(reverse("auth-register-pharmacy"), {
            "email": "a@b.bi", "google_sub": "sub-usurpe", "pharmacy_name": "Pharmacie X", "license_number": "LIC-X1",
        }, format="json")
    assert response.status_code == 401


def test_pharmacy_registration_creates_draft_and_membership():
    response = APIClient().post(reverse("auth-register-pharmacy"), {
        "email": "pharmacien@pharmacie.bi",
        "full_name": "Jean Dupont",
        "google_sub": "sub-jean",
        "pharmacy_name": "Pharmacie Jean", "license_number": "LIC-123",
        "address": "Bujumbura",
        "phone": "+25700000001",
        "license_number": "LIC-123",
    }, format="json")
    assert response.status_code == 201
    pharmacy = Pharmacy.objects.get(name="Pharmacie Jean")
    assert pharmacy.status == Pharmacy.Status.BROUILLON
    assert pharmacy.license_number == "LIC-123"
    membership = Membership.objects.get(pharmacy=pharmacy)
    assert membership.role == Membership.Role.TITULAIRE
    assert membership.status == Membership.Status.ACCEPTE
    user = User.objects.get(email="pharmacien@pharmacie.bi")
    assert user.google_sub == "sub-jean"


def test_registration_rejects_invalid_email():
    response = APIClient().post(reverse("auth-register-pharmacy"), {
        "email": "pas-un-email", "google_sub": "s", "pharmacy_name": "Pharmacie X", "license_number": "LIC-X1",
    }, format="json")
    assert response.status_code == 400


def test_registration_is_idempotent_on_google_sub():
    payload = {
        "email": "a@b.bi", "google_sub": "sub-a", "pharmacy_name": "Pharmacie A", "license_number": "LIC-A1",
    }
    APIClient().post(reverse("auth-register-pharmacy"), payload, format="json")
    response = APIClient().post(reverse("auth-register-pharmacy"), payload, format="json")
    assert response.status_code == 200
    assert User.objects.filter(google_sub="sub-a").count() == 1


def test_admin_can_create_account():
    from django.test import override_settings

    with override_settings(DEBUG=True):
        response = APIClient().post(reverse("auth-admin-create"), {
            "email": "admin@pharmacie.bi", "google_sub": "admin-sub", "is_staff": True,
        }, format="json")
    assert response.status_code == 201
    assert User.objects.get(email="admin@pharmacie.bi").is_staff is True
