"""La commande seed_default_stock complète les pharmacies existantes sans écraser."""
from io import StringIO

import pytest
from django.core.management import call_command
from django.utils import timezone

from apps.catalog.defaults import DEFAULT_MEDICINES
from apps.catalog.models import Medicine
from apps.pharmacies.models import Pharmacy
from apps.stocks.models import StockItem

pytestmark = pytest.mark.django_db


def test_seed_existing_pharmacies_is_idempotent_and_preserves_custom_stock():
    p = Pharmacy.objects.create(name="Pharma Existante")
    m = Medicine.objects.create(generic_name="Paracétamol", form="Comprimé", dosage="500 mg")
    custom = StockItem.objects.create(
        pharmacy=p, medicine=m, available=False, price_bif=2000,
        last_confirmed_at=timezone.now(),
    )
    out = StringIO()
    call_command("seed_default_stock", stdout=out)
    assert StockItem.objects.filter(pharmacy=p).count() == len(DEFAULT_MEDICINES)
    custom.refresh_from_db()
    assert custom.available is False
    assert float(custom.price_bif) == 2000

    # Relancer ne duplique rien.
    call_command("seed_default_stock", stdout=StringIO())
    assert StockItem.objects.filter(pharmacy=p).count() == len(DEFAULT_MEDICINES)
    assert "1 pharmacie(s) traitée(s)" in out.getvalue()


def test_seed_with_no_pharmacy_does_nothing():
    out = StringIO()
    call_command("seed_default_stock", stdout=out)
    assert "0 pharmacie(s) traitée(s)" in out.getvalue()
    assert not StockItem.objects.exists()
