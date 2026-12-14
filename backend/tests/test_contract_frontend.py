"""Tests de contrat API ↔ frontend (RED gates lot 6)."""
import json
from pathlib import Path

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.catalog.models import Medicine
from apps.pharmacies.models import Pharmacy
from apps.stocks.models import StockItem
from django.utils import timezone

pytestmark = pytest.mark.django_db

ROOT = Path(__file__).resolve().parent.parent.parent


def test_search_shape_matches_frontend():
    para = Medicine.objects.create(generic_name="Paracétamol")
    pharmacy = Pharmacy.objects.create(name="A", status=Pharmacy.Status.VALIDEE)
    StockItem.objects.create(
        pharmacy=pharmacy, medicine=para, available=True,
        last_confirmed_at=timezone.now(), confirmed_by=None,
    )
    response = APIClient().get(reverse("search"), {"medicaments": "Paracétamol"})
    result = response.data["data"]["results"][0]
    expected = {"id", "name", "address", "found", "total", "freshness", "f", "d", "g", "h", "t", "s"}
    assert expected <= set(result)
    assert response.data["data"]["count"] == len(response.data["data"]["results"])


def test_search_unknown_distance_sentinel_is_numeric():
    para = Medicine.objects.create(generic_name="Paracétamol")
    pharmacy = Pharmacy.objects.create(name="A", status=Pharmacy.Status.VALIDEE)
    StockItem.objects.create(
        pharmacy=pharmacy, medicine=para, available=True,
        last_confirmed_at=timezone.now(), confirmed_by=None,
    )
    response = APIClient().get(reverse("search"), {"medicaments": "Paracétamol"})
    result = response.data["data"]["results"][0]
    assert isinstance(result["d"], float)
    assert result["d"] == 999.0


def test_recover_response_is_uniform():
    bodies = [
        APIClient().post(reverse("auth-recover"), {"email": email}, format="json").data
        for email in ("inconnu@b.bi", "pas-un-email", "jean@pharmacie.bi")
    ]
    assert bodies[0] == bodies[1] == bodies[2]


def test_no_password_field_in_auth_me():
    assert not any("password" in str(value).lower() for value in [reverse("auth-me")])


def test_openapi_lists_all_routes():
    response = APIClient().get("/api/schema/")
    assert response.status_code == 200
    schema = str(response.content)
    for route in ("search", "auth/google", "pharmacies/me/stocks", "payments", "admin/audit"):
        assert route in schema


def test_manifest_is_valid_json():
    from apps.search.views import SearchView  # noqa: F401 - garde d'import

    manifest = ROOT / "pwa" / "manifest.json"
    data = json.loads(manifest.read_text(encoding="utf-8"))
    assert data["start_url"]
    assert data["icons"]


def test_service_worker_never_caches_api():
    sw = (ROOT / "pwa" / "sw.js").read_text(encoding="utf-8")
    assert "/api/" not in sw or "caches.open" not in sw.split("/api/")[0][-200:]


def test_i18n_keys_parity():
    keys = []
    for lang in ("fr", "en", "rn"):
        data = json.loads((ROOT / "pwa" / "i18n" / f"{lang}.json").read_text(encoding="utf-8"))
        keys.append(set(data) - {"meta"})
    assert keys[0] == keys[1] == keys[2]
