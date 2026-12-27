"""RED — cas limites de l'algorithme de recherche (distance prioritaire, dosage combiné, doublons)."""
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


def _pharmacy(name, lat, lon, meds):
    p = Pharmacy.objects.create(
        name=name, status=Pharmacy.Status.VALIDEE,
        latitude=lat, longitude=lon, show_prices=True,
    )
    Subscription.objects.filter(pharmacy=p).delete()
    plan, _ = Plan.objects.get_or_create(code="pilote", defaults={"price_bif": 0, "duration_days": 10})
    Subscription.objects.create(
        pharmacy=p, plan=plan,
        starts_at=timezone.now(), ends_at=timezone.now() + timedelta(days=10),
    )
    for med, price in meds:
        StockItem.objects.create(
            pharmacy=p, medicine=med, available=True, price_bif=price,
            last_confirmed_at=timezone.now(),
        )
    return p


def test_nearest_pharmacy_with_medicine_is_first_even_if_farther_one_has_more():
    """D : la plus proche ayant le médicament passe avant une plus lointaine."""
    para = Medicine.objects.create(generic_name="Paracétamol", dosage="500 mg")
    amox = Medicine.objects.create(generic_name="Amoxicilline", dosage="500 mg")
    _pharmacy("Tres Proche", -3.3819, 29.3586, [(para, 1500)])
    _pharmacy("Loin Mais Complet", -3.4919, 29.3586, [(para, 1500), (amox, 3000)])
    res = APIClient().get(reverse("search"), {
        "medicaments": "Paracétamol", "lat": -3.3819, "lon": 29.3586,
    })
    assert [r["name"] for r in res.data["data"]["results"]][0] == "Tres Proche"


def test_combined_dosage_is_parsed_exactly():
    """A : '20/120 mg' ne doit pas être tronqué en '120 mg'."""
    from apps.catalog.query import parse_medicine_query

    q = parse_medicine_query("Artéméther-Luméfantrine 20/120 mg 2500")
    assert q["dosage"] == "20/120 mg"
    assert q["price"] == 2500


def test_two_constraints_for_same_medicine_do_not_overwrite():
    """C : deux termes pour le même médicament → contrainte combinée (dosage ET prix)."""
    p = Medicine.objects.create(generic_name="Paracétamol", dosage="500 mg")
    _pharmacy("P", -3.3819, 29.3586, [(p, 1500)])
    res = APIClient().get(reverse("search"), {
        "medicaments": "Paracétamol 500 mg, Paracétamol 1000",
    })
    assert len(res.data["data"]["results"]) == 0  # prix 1500 > 1000


def test_short_distance_is_exact_not_floored_at_50m():
    """F : 30 m doit s'afficher ~30 m, pas 50 m."""
    from apps.search.geo import distance_for
    from types import SimpleNamespace

    p = SimpleNamespace(latitude=-3.38190, longitude=29.35860)
    d = distance_for(p, -3.38190, 29.35890)  # ~29.5 m
    assert 0.02 <= d <= 0.04


def test_distance_query_with_thousands_space():
    """H : '1 500 m' doit être compris."""
    from apps.search.geo import parse_distance_query

    assert parse_distance_query("1 500 m") == 1.5
