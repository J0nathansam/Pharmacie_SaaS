"""RED — recherche par nom, dosage, prix ou les 3 à la fois, tri par proximité."""
import pytest
from django.urls import reverse
from rest_framework.test import APIClient
from django.utils import timezone

from apps.catalog.models import Medicine
from apps.pharmacies.models import Pharmacy
from apps.stocks.models import StockItem
from apps.subscriptions.models import Plan, Subscription

pytestmark = pytest.mark.django_db


def _setup():
    para = Medicine.objects.create(generic_name="Paracétamol", form="Comprimé", dosage="500 mg")
    p = Pharmacy.objects.create(
        name="Pharma Centre", status=Pharmacy.Status.VALIDEE,
        address="N° 12, Avenue du Commerce", quarter="Centre-ville",
        phone="+25779999999", whatsapp="+25779999999",
        opening_hour=__import__("datetime").time(8, 30),
        closing_hour=__import__("datetime").time(19, 45),
        show_prices=True,
    )
    Subscription.objects.filter(pharmacy=p).delete()
    plan, _ = Plan.objects.get_or_create(code="test", defaults={"price_bif": 0, "duration_days": 30})
    Subscription.objects.create(
        pharmacy=p, plan=plan,
        starts_at=timezone.now(), ends_at=timezone.now() + timezone.timedelta(days=10),
    )
    StockItem.objects.create(
        pharmacy=p, medicine=para, available=True, price_bif=1500,
        last_confirmed_at=timezone.now(),
    )
    return p, para


def test_search_by_name_dosage_and_price_together():
    from apps.catalog.query import parse_medicine_query

    q = parse_medicine_query("Paracétamol 500 mg 1500")
    assert q["name"] == "Paracétamol"
    assert q["dosage"] == "500 mg"
    assert q["price"] == 1500


def test_search_api_accepts_price_and_dosage_in_term():
    _setup()
    res = APIClient().get(reverse("search"), {"medicaments": "Paracétamol 500 mg 1500"})
    assert res.status_code == 200
    assert len(res.data["data"]["results"]) == 1


def test_search_api_rejects_when_price_above_budget():
    _setup()
    res = APIClient().get(reverse("search"), {"medicaments": "Paracétamol 1000"})
    assert len(res.data["data"]["results"]) == 0


def test_search_api_exposes_full_address_whatsapp_and_hhmm():
    _setup()
    res = APIClient().get(reverse("search"), {"medicaments": "Paracétamol"})
    r = res.data["data"]["results"][0]
    assert r["address"] == "N° 12, Avenue du Commerce"
    assert r["quarter"] == "Centre-ville"
    assert r["whatsapp"] == "+25779999999"
    assert r["h"] == ["08:30", "19:45"]
