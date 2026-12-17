"""Tests de restriction par rôle sur les actions sensibles du stock (D12)."""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.catalog.models import Medicine
from apps.pharmacies.models import Membership, Pharmacy
from apps.stocks.models import StockItem
from django.utils import timezone

pytestmark = pytest.mark.django_db


def _setup(role):
    pharmacy = Pharmacy.objects.create(name="A", status=Pharmacy.Status.VALIDEE)
    Medicine.objects.create(generic_name="Paracétamol")
    user = User.objects.create_user(email=f"{role}@b.bi", google_sub=role)
    Membership.objects.create(user=user, pharmacy=pharmacy, role=role,
                              status=Membership.Status.ACCEPTE)
    StockItem.objects.create(
        pharmacy=pharmacy, medicine=Medicine.objects.get(), available=True,
        last_confirmed_at=timezone.now(), confirmed_by=None,
    )
    client = APIClient()
    client.force_login(user, backend="apps.accounts.backends.GoogleOIDCBackend")
    return client, user, pharmacy


def test_readonly_member_cannot_confirm_all():
    client, _, _ = _setup(Membership.Role.LECTURE)
    response = client.post(reverse("stock-confirm-all"), {}, format="json")
    assert response.status_code == 403


def test_readonly_member_cannot_import_preview():
    client, _, _ = _setup(Membership.Role.LECTURE)
    response = client.post(reverse("stock-import-preview"), {
        "file": SimpleUploadedFile("stock.csv", b"Parac\xc3\xa9tamol;oui;1500", content_type="text/csv")
    }, format="multipart")
    assert response.status_code == 403


def test_readonly_member_can_read_stock():
    client, _, _ = _setup(Membership.Role.LECTURE)
    assert client.get(reverse("stock-list")).status_code == 200


def test_manager_can_confirm_all():
    client, _, _ = _setup(Membership.Role.GESTIONNAIRE)
    assert client.post(reverse("stock-confirm-all"), {}, format="json").status_code == 200


def test_titulaire_can_import():
    client, _, _ = _setup(Membership.Role.TITULAIRE)
    response = client.post(reverse("stock-import-preview"), {
        "file": SimpleUploadedFile("stock.csv", b"Parac\xc3\xa9tamol;oui;1500", content_type="text/csv")
    }, format="multipart")
    assert response.status_code == 200
