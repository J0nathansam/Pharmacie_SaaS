"""Tests de l'import CSV sécurisé (RED gates lot 4)."""
import io
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.catalog.models import Medicine
from apps.pharmacies.models import AuditLog, Membership, Pharmacy
from apps.stocks.models import StockItem
from django.utils import timezone

pytestmark = pytest.mark.django_db


def _setup():
    pharmacy = Pharmacy.objects.create(name="A", status=Pharmacy.Status.VALIDEE)
    Medicine.objects.create(generic_name="Paracétamol")
    Medicine.objects.create(generic_name="Amoxicilline")
    user = User.objects.create_user(email="a@b.bi", google_sub="a")
    Membership.objects.create(user=user, pharmacy=pharmacy, role=Membership.Role.TITULAIRE,
                              status=Membership.Status.ACCEPTE)
    client = APIClient()
    client.force_login(user, backend="apps.accounts.backends.GoogleOIDCBackend")
    return client, pharmacy, user


def _file(content, name="stock.csv", ctype="text/csv"):
    return SimpleUploadedFile(name, content.encode("utf-8"), content_type=ctype)


def test_preview_does_not_modify_stock():
    client, _, _ = _setup()
    response = client.post(reverse("stock-import-preview"), {
        "file": _file("Paracétamol;oui;1500\nAmoxicilline;non;\n")
    }, format="multipart")
    assert response.status_code == 200
    data = response.data["data"]
    assert data["valid_rows"] == 2
    assert StockItem.objects.count() == 0


def test_preview_reports_invalid_rows():
    client, _, _ = _setup()
    response = client.post(reverse("stock-import-preview"), {
        "file": _file("Paracétamol;oui;1500\nInconnu;oui;200\n")
    }, format="multipart")
    data = response.data["data"]
    assert data["valid_rows"] == 1
    assert len(data["errors"]) == 1


def test_apply_creates_stock_and_audit():
    client, pharmacy, user = _setup()
    preview = client.post(reverse("stock-import-preview"), {
        "file": _file("Paracétamol;oui;1500\n")
    }, format="multipart").data["data"]
    response = client.post(reverse("stock-import-apply"), {"preview": preview}, format="json")
    assert response.status_code == 200
    assert StockItem.objects.count() == 1
    assert AuditLog.objects.filter(action="stock_import").count() == 1


def test_apply_rejects_tampered_preview():
    client, _, _ = _setup()
    preview = client.post(reverse("stock-import-preview"), {
        "file": _file("Paracétamol;oui;1500\n")
    }, format="multipart").data["data"]
    preview["rows"][0]["medicine_id"] = 99999
    response = client.post(reverse("stock-import-apply"), {"preview": preview}, format="json")
    assert response.status_code == 400
    assert StockItem.objects.count() == 0


def test_rejects_non_csv_extension():
    client, _, _ = _setup()
    response = client.post(reverse("stock-import-preview"), {
        "file": _file("Paracétamol;oui", name="stock.exe", ctype="application/octet-stream")
    }, format="multipart")
    assert response.status_code == 400


def test_rejects_oversized_file():
    client, _, _ = _setup()
    big = "Paracétamol;oui;1500\n" * 200000
    response = client.post(reverse("stock-import-preview"), {
        "file": _file(big)
    }, format="multipart")
    assert response.status_code == 400


def test_formula_content_is_never_executed_or_stored():
    client, _, _ = _setup()
    response = client.post(reverse("stock-import-preview"), {
        "file": _file("=CMD('calc')\nParacétamol;oui;1500\n")
    }, format="multipart")
    assert response.status_code == 200
    assert "=CMD('calc')" not in str(response.data["data"]["rows"])
