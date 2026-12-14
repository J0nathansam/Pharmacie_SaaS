"""Tests du profil public et des statuts (RED gates)."""
import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.pharmacies.models import Pharmacy

pytestmark = pytest.mark.django_db


def test_public_profile_returns_validated_pharmacy():
    pharmacy = Pharmacy.objects.create(
        name="Pharmacie A", status=Pharmacy.Status.VALIDEE, address="Bujumbura",
        phone="+25700000001", whatsapp="+25700000001", show_prices=True,
    )
    response = APIClient().get(reverse("pharmacy-public", args=[pharmacy.pk]))
    assert response.status_code == 200
    assert response.data["data"]["name"] == "Pharmacie A"
    assert response.data["data"]["address"] == "Bujumbura"


@pytest.mark.parametrize("status", [
    Pharmacy.Status.BROUILLON,
    Pharmacy.Status.DEMANDE_SOUMISE,
    Pharmacy.Status.EN_VERIFICATION,
    Pharmacy.Status.REFUSEE,
    Pharmacy.Status.SUSPENDUE,
    Pharmacy.Status.CLOTUREE,
])
def test_public_profile_hides_non_validated_pharmacy(status):
    pharmacy = Pharmacy.objects.create(name="Masquée", status=status)
    response = APIClient().get(reverse("pharmacy-public", args=[pharmacy.pk]))
    assert response.status_code == 404


def test_public_profile_has_no_private_fields():
    pharmacy = Pharmacy.objects.create(
        name="Pharmacie A", status=Pharmacy.Status.VALIDEE,
        license_number="LIC-SECRET-123",
    )
    response = APIClient().get(reverse("pharmacy-public", args=[pharmacy.pk]))
    assert "license_number" not in response.data["data"]
    assert "LIC-SECRET-123" not in str(response.data)


def test_status_change_requires_reason_for_refusal():
    from apps.pharmacies.services import change_status
    from apps.pharmacies.models import AuditLog

    pharmacy = Pharmacy.objects.create(name="Pharmacie A", status=Pharmacy.Status.EN_VERIFICATION)
    with pytest.raises(ValueError):
        change_status(pharmacy, Pharmacy.Status.REFUSEE, reason="", actor=None)
    assert AuditLog.objects.count() == 0


def test_status_change_is_audited():
    from apps.pharmacies.services import change_status
    from apps.pharmacies.models import AuditLog

    pharmacy = Pharmacy.objects.create(name="Pharmacie A", status=Pharmacy.Status.EN_VERIFICATION)
    change_status(pharmacy, Pharmacy.Status.VALIDEE, reason="Dossier complet", actor=None)
    pharmacy.refresh_from_db()
    assert pharmacy.status == Pharmacy.Status.VALIDEE
    assert AuditLog.objects.count() == 1
    assert AuditLog.objects.first().action == "status_change"
