"""Tests API de la distance (D3) et de l'ambiguité (D4) — RED gates."""
import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.catalog.models import Medicine
from apps.pharmacies.models import Pharmacy
from apps.search.models import SearchLog
from apps.stocks.models import StockItem
from django.utils import timezone

pytestmark = pytest.mark.django_db


def _setup(lat=None, lon=None, status=Pharmacy.Status.VALIDEE):
    para = Medicine.objects.create(generic_name="Paracétamol")
    pharmacy = Pharmacy.objects.create(
        name="Pharmacie A", status=status, latitude=lat, longitude=lon
    )
    StockItem.objects.create(
        pharmacy=pharmacy, medicine=para, available=True,
        last_confirmed_at=timezone.now(), confirmed_by=None,
    )
    return pharmacy


def test_distance_is_numeric_with_default_origin():
    _setup(lat=-3.39, lon=29.36)
    response = APIClient().get(reverse("search"), {"medicaments": "Paracétamol"})
    d = response.data["data"]["results"][0]["d"]
    assert isinstance(d, float)
    assert 0.05 <= d <= 5


def test_pharmacy_without_coords_uses_sentinel():
    _setup(lat=None, lon=None)
    response = APIClient().get(reverse("search"), {"medicaments": "Paracétamol"})
    assert response.data["data"]["results"][0]["d"] == 999.0


def test_optional_position_changes_distance():
    _setup(lat=-3.42, lon=29.90)
    base = APIClient().get(reverse("search"), {"medicaments": "Paracétamol"}).data["data"]["results"][0]["d"]
    near = APIClient().get(reverse("search"), {
        "medicaments": "Paracétamol", "lat": -3.42, "lon": 29.90
    }).data["data"]["results"][0]["d"]
    assert near < base


def test_invalid_position_is_ignored():
    _setup(lat=-3.39, lon=29.36)
    response = APIClient().get(reverse("search"), {
        "medicaments": "Paracétamol", "lat": "abc"
    })
    assert response.status_code == 200
    assert response.data["data"]["results"][0]["d"] < 999


def test_position_is_never_logged():
    _setup(lat=-3.39, lon=29.36)
    APIClient().get(reverse("search"), {
        "medicaments": "Paracétamol", "lat": -3.39, "lon": 29.36
    })
    log = SearchLog.objects.get()
    fields = {f.name for f in log._meta.get_fields()}
    assert not fields & {"user", "ip", "latitude", "longitude", "position"}


def test_ambiguous_term_is_reported_without_false_result():
    Medicine.objects.create(generic_name="Amoxicilline")
    Medicine.objects.create(generic_name="Ampicilline")
    response = APIClient().get(reverse("search"), {"medicaments": "amoxiciline"})
    assert response.status_code == 200
    assert response.data["data"]["ambiguous"] == ["amoxiciline"]
    assert response.data["data"]["results"] == []
