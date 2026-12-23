"""Un compte déjà rattaché à une pharmacie ne peut pas s'inscrire une 2e fois."""
import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.pharmacies.models import Membership, Pharmacy

pytestmark = pytest.mark.django_db


def test_user_with_pharmacy_cannot_register_another():
    user = User.objects.create_user(email="deja@gmail.com", google_sub="sub-deja")
    p = Pharmacy.objects.create(name="Pharmacie Unique")
    Membership.objects.create(
        user=user, pharmacy=p,
        role=Membership.Role.TITULAIRE, status=Membership.Status.ACCEPTE,
    )
    client = APIClient()
    client.force_login(user, backend="apps.accounts.backends.GoogleOIDCBackend")
    response = client.post(reverse("auth-register-pharmacy"), {
        "pharmacy_name": "Une deuxieme", "license_number": "LIC-2",
    }, format="json")
    assert response.status_code == 409
    assert Pharmacy.objects.filter(name="Une deuxieme").count() == 0
