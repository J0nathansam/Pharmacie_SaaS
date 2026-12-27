"""RED — l'API expose les coordonnées de la pharmacie pour l'itinéraire Maps."""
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


def test_search_exposes_pharmacy_coordinates():
    p = Pharmacy.objects.create(
        name="P GPS", status=Pharmacy.Status.VALIDEE,
        latitude=-3.3819, longitude=29.3586,
    )
    Subscription.objects.filter(pharmacy=p).delete()
    plan, _ = Plan.objects.get_or_create(code="pilote", defaults={"price_bif": 0, "duration_days": 10})
    Subscription.objects.create(
        pharmacy=p, plan=plan,
        starts_at=timezone.now(), ends_at=timezone.now() + timedelta(days=10),
    )
    m = Medicine.objects.create(generic_name="Paracétamol", dosage="500 mg")
    StockItem.objects.create(
        pharmacy=p, medicine=m, available=True, last_confirmed_at=timezone.now()
    )
    for params in ({"medicaments": "Paracétamol"}, {"pharmacie": ""}):
        res = APIClient().get(reverse("search"), params)
        r = res.data["data"]["results"][0]
        assert float(r["latitude"]) == pytest.approx(-3.3819, abs=1e-4)
        assert float(r["longitude"]) == pytest.approx(29.3586, abs=1e-4)
