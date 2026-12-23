"""RED — recherche par pharmacie : par nom OU par distance maximale."""
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.catalog.models import Medicine
from apps.pharmacies.models import Pharmacy
from apps.stocks.models import StockItem
from apps.subscriptions.models import Plan, Subscription

pytestmark = pytest.mark.django_db


def _pharmacy(name, lat, lon):
    p = Pharmacy.objects.create(
        name=name, status=Pharmacy.Status.VALIDEE,
        latitude=lat, longitude=lon,
        address=f"Adresse {name}", quarter="Centre-ville",
        phone="+25779999999", whatsapp="+25779999999",
        show_prices=True,
    )
    Subscription.objects.filter(pharmacy=p).delete()
    plan, _ = Plan.objects.get_or_create(
        code="pilote", defaults={"price_bif": 0, "duration_days": 10}
    )
    Subscription.objects.create(
        pharmacy=p, plan=plan,
        starts_at=timezone.now(), ends_at=timezone.now() + timedelta(days=10),
    )
    m = Medicine.objects.create(generic_name=f"Med {name}", dosage="500 mg")
    StockItem.objects.create(
        pharmacy=p, medicine=m, available=True, price_bif=1500,
        last_confirmed_at=timezone.now(),
    )
    return p


def test_parse_distance_expressions():
    from apps.search.geo import parse_distance_query

    assert parse_distance_query("500 m") == 0.5
    assert parse_distance_query("2 km") == 2.0
    assert parse_distance_query("1,5 km") == 1.5
    assert parse_distance_query("Pharmacie du Centre") is None


def test_search_pharmacy_by_distance_returns_nearest_only():
    _pharmacy("Proche", -3.3819, 29.3586)     # ~0 m
    _pharmacy("Moyenne", -3.3919, 29.3586)    # ~1.1 km
    _pharmacy("Loin", -3.4919, 29.3586)       # ~12 km
    res = APIClient().get(reverse("search"), {
        "pharmacie": "2 km", "lat": -3.3819, "lon": 29.3586,
    })
    assert res.status_code == 200
    names = [r["name"] for r in res.data["data"]["results"]]
    assert names == ["Proche", "Moyenne"]
    assert res.data["data"]["results"][0]["d"] < 0.1  # en mètres


def test_search_pharmacy_by_name_still_works():
    _pharmacy("Pharmacie Espoir", -3.3819, 29.3586)
    res = APIClient().get(reverse("search"), {"pharmacie": "Espoir"})
    assert len(res.data["data"]["results"]) == 1
    assert res.data["data"]["results"][0]["name"] == "Pharmacie Espoir"
