"""Couverture des helpers search/stocks restants (refactor)."""
import pytest
from django.utils import timezone
from datetime import timedelta

from apps.catalog.models import Medicine
from apps.pharmacies.models import Pharmacy
from apps.search.services import log_search, search_pharmacies
from apps.stocks.models import StockItem
from apps.stocks.services import age_days, warnings_for

pytestmark = pytest.mark.django_db


def test_search_pharmacies_only_validated():
    Pharmacy.objects.create(name="Validee", status=Pharmacy.Status.VALIDEE)
    Pharmacy.objects.create(name="Brouillon", status=Pharmacy.Status.BROUILLON)
    results = search_pharmacies("Validee")
    assert len(results) == 1


def test_log_search_stores_hash():
    log = log_search("Paracétamol")
    assert log.term != "Paracétamol"
    assert len(log.term) == 64


def test_warnings_for_stale_stock():
    pharmacy = Pharmacy.objects.create(name="A")
    medicine = Medicine.objects.create(generic_name="Paracétamol")
    StockItem.objects.create(
        pharmacy=pharmacy, medicine=medicine, available=True,
        last_confirmed_at=timezone.now() - timedelta(days=10), confirmed_by=None,
    )
    assert warnings_for(pharmacy) == ["Paracétamol"]


def test_age_days_uses_last_confirmed_at():
    pharmacy = Pharmacy.objects.create(name="A")
    medicine = Medicine.objects.create(generic_name="Paracétamol")
    item = StockItem.objects.create(
        pharmacy=pharmacy, medicine=medicine, available=True,
        last_confirmed_at=timezone.now() - timedelta(days=2), confirmed_by=None,
    )
    assert 1.9 <= age_days(item) <= 2.1
