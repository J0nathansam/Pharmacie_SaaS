"""Tests de l'API de recherche et du journal anonymisé (RED gates)."""
import pytest
from django.core.cache import cache
from django.urls import reverse
from rest_framework.test import APIClient

from apps.catalog.models import Medicine
from apps.pharmacies.models import Pharmacy
from apps.search.models import SearchLog
from apps.stocks.models import StockItem
from django.utils import timezone

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _cache():
    cache.clear()


def _setup():
    para = Medicine.objects.create(generic_name="Paracétamol")
    pharmacy = Pharmacy.objects.create(name="Pharmacie A", status=Pharmacy.Status.VALIDEE)
    StockItem.objects.create(
        pharmacy=pharmacy, medicine=para, available=True,
        last_confirmed_at=timezone.now(), confirmed_by=None,
    )
    return para, pharmacy


def test_search_endpoint_is_public():
    _setup()
    response = APIClient().get(reverse("search"), {"medicaments": "Paracétamol"})
    assert response.status_code == 200
    assert response.data["success"] is True


def test_search_endpoint_returns_frontend_fields():
    _, pharmacy = _setup()
    response = APIClient().get(reverse("search"), {"medicaments": "Paracétamol"})
    result = response.data["data"]["results"][0]
    assert result["id"] == pharmacy.pk
    assert result["name"] == "Pharmacie A"
    assert "found" in result and "total" in result and "freshness" in result


def test_search_endpoint_logs_anonymously():
    _setup()
    response = APIClient().get(reverse("search"), {"medicaments": "Paracétamol"})
    assert SearchLog.objects.count() == 1
    log = SearchLog.objects.get()
    assert log.results_count == response.data["data"]["count"]
    for field in ("user", "ip", "latitude", "longitude", "position"):
        assert not hasattr(log, field)


def test_search_endpoint_without_query_returns_empty():
    response = APIClient().get(reverse("search"))
    assert response.status_code == 200
    assert response.data["data"]["results"] == []


def test_pharmacy_name_search_endpoint():
    _setup()
    response = APIClient().get(reverse("search"), {"pharmacie": "Pharmacie A"})
    assert response.status_code == 200
    assert response.data["data"]["results"][0]["name"] == "Pharmacie A"


def test_search_log_records_unknown_term_without_identity():
    response = APIClient().get(reverse("search"), {"medicaments": "introuvablexyz"})
    assert response.status_code == 200
    log = SearchLog.objects.get()
    assert log.results_count == 0
    # Anonymat : seul le hash est stocké, jamais le terme brut.
    assert log.term != "introuvablexyz"
    assert len(log.term) == 64
