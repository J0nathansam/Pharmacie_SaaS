"""Tests du moteur de recherche multi-médicaments (RED gates)."""
from datetime import timedelta

import pytest
from django.test import override_settings
from django.utils import timezone

from apps.catalog.models import Medicine
from apps.pharmacies.models import Pharmacy
from apps.search.services import search_medicines, stock_status
from apps.stocks.models import StockItem

pytestmark = pytest.mark.django_db


def _medicine(name, **kwargs):
    return Medicine.objects.create(generic_name=name, **kwargs)


def _pharmacy(name, status=Pharmacy.Status.VALIDEE, show_prices=False, **kwargs):
    return Pharmacy.objects.create(name=name, status=status, show_prices=show_prices, **kwargs)


def _stock(pharmacy, medicine, available=True, days=0, price=None):
    return StockItem.objects.create(
        pharmacy=pharmacy, medicine=medicine, available=available,
        last_confirmed_at=timezone.now() - timedelta(days=days),
        price_bif=price, confirmed_by=None,
    )


def test_status_recent_returns_ok():
    assert stock_status(0, recent=2, stale=7) == "ok"


def test_status_between_returns_check():
    assert stock_status(4, recent=2, stale=7) == "check"


def test_status_stale_returns_none():
    assert stock_status(8, recent=2, stale=7) == "none"


def test_search_returns_one_pharmacy():
    para = _medicine("Paracétamol")
    a = _pharmacy("Pharmacie A")
    _stock(a, para)
    results = search_medicines(["Paracétamol"])
    assert len(results) == 1
    assert results[0]["id"] == a.pk
    assert results[0]["found"] == 1
    assert results[0]["total"] == 1


def test_search_multiple_medicaments_counts_found():
    para = _medicine("Paracétamol")
    amox = _medicine("Amoxicilline")
    a = _pharmacy("Pharmacie A")
    _stock(a, para)
    results = search_medicines(["Paracétamol", "Amoxicilline"])
    assert results[0]["found"] == 1
    assert results[0]["total"] == 2


def test_search_sorts_by_found_count_first():
    para = _medicine("Paracétamol")
    amox = _medicine("Amoxicilline")
    a = _pharmacy("A")
    b = _pharmacy("B")
    _stock(a, para)
    _stock(b, para)
    _stock(b, amox)
    results = search_medicines(["Paracétamol", "Amoxicilline"])
    assert results[0]["id"] == b.pk
    assert results[1]["id"] == a.pk


def test_search_sorts_by_freshness_second():
    para = _medicine("Paracétamol")
    fresh = _pharmacy("Fraîche")
    old = _pharmacy("Ancienne")
    _stock(fresh, para, days=0)
    _stock(old, para, days=3)
    results = search_medicines(["Paracétamol"])
    assert results[0]["id"] == fresh.pk


def test_search_excludes_stale_stock():
    para = _medicine("Paracétamol")
    a = _pharmacy("A")
    _stock(a, para, days=8)
    assert search_medicines(["Paracétamol"]) == []


def test_search_excludes_unavailable_stock():
    para = _medicine("Paracétamol")
    a = _pharmacy("A")
    _stock(a, para, available=False)
    assert search_medicines(["Paracétamol"]) == []


def test_search_excludes_non_validated_pharmacy():
    para = _medicine("Paracétamol")
    _stock(_pharmacy("Brouillon", status=Pharmacy.Status.BROUILLON), para)
    _stock(_pharmacy("Suspendue", status=Pharmacy.Status.SUSPENDUE), para)
    assert search_medicines(["Paracétamol"]) == []


def test_price_hidden_when_pharmacy_does_not_show_prices():
    para = _medicine("Paracétamol")
    a = _pharmacy("A", show_prices=False)
    _stock(a, para, price=1500)
    row = list(search_medicines(["Paracétamol"])[0]["s"].values())[0]
    assert row == [True]


def test_price_shown_when_allowed():
    para = _medicine("Paracétamol")
    a = _pharmacy("A", show_prices=True)
    _stock(a, para, price=1500)
    row = list(search_medicines(["Paracétamol"])[0]["s"].values())[0]
    assert row[1] == 1500


def test_stable_tiebreak_on_id():
    para = _medicine("Paracétamol")
    a = _pharmacy("A")
    b = _pharmacy("B")
    _stock(a, para)
    _stock(b, para)
    results = search_medicines(["Paracétamol"])
    assert [r["id"] for r in results] == sorted(r["id"] for r in results)


def test_unknown_medicine_returns_empty():
    assert search_medicines(["xyznonexistent123"]) == []


def test_pharmacy_search_by_name():
    _pharmacy("Pharmacie du Centre")
    from apps.search.services import search_pharmacies
    results = search_pharmacies("Centre")
    assert len(results) == 1
    assert results[0]["name"] == "Pharmacie du Centre"
