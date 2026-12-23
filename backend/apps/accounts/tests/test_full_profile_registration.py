"""RED — l'inscription collecte le profil complet en une seule fois."""
import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.pharmacies.models import Pharmacy

pytestmark = pytest.mark.django_db


def test_registration_saves_full_profile():
    user = User.objects.create_user(
        email="pharma@gmail.com", google_sub="sub-full", is_staff=False
    )
    client = APIClient()
    client.force_login(user, backend="apps.accounts.backends.GoogleOIDCBackend")
    response = client.post(reverse("auth-register-pharmacy"), {
        "pharmacy_name": "Pharmacie complète",
        "address": "Avenue du Commerce",
        "quarter": "Centre",
        "phone": "+25779999999",
        "whatsapp": "+25778888888",
        "opening_hour": "08:00",
        "closing_hour": "20:00",
        "on_duty": True,
        "show_prices": True,
        "license_number": "AB-1234",
    }, format="json")
    assert response.status_code in (200, 201)
    p = Pharmacy.objects.get(name="Pharmacie complète")
    assert p.address == "Avenue du Commerce"
    assert p.quarter == "Centre"
    assert p.phone == "+25779999999"
    assert p.whatsapp == "+25778888888"
    assert str(p.opening_hour).startswith("08:00")
    assert str(p.closing_hour).startswith("20:00")
    assert p.on_duty is True
    assert p.show_prices is True
    assert p.license_number == "AB-1234"
