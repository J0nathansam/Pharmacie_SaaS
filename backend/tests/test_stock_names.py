"""Le nom + dosage des médicaments s'affiche depuis le stock, pas '#id'."""
import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db


def test_espace_js_uses_stock_medicine_name_not_catalog_only(client):
    from pathlib import Path

    js = (Path(__file__).resolve().parents[2] / "static/js/espace.js").read_text(encoding="utf-8")
    assert "x.medicine_name" in js
    assert "esc(lineName(x))" in js
    assert "mn(x.medicine_id)" not in js
