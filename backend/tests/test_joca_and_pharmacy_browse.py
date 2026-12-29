"""Alignement JOCA des pages légales + affichage immédiat des pharmacies à l'onglet."""
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("lang", ("fr", "en", "rn"))
def test_legal_pages_are_aligned_on_joca(lang):
    data = json.loads((ROOT / f"static/i18n/{lang}.json").read_text(encoding="utf-8"))
    for key in ("confidentialite", "conditions", "remboursement"):
        text = data[key]
        assert "JOCA" in text
        assert "jocatechnologie@gmail.com" in text
        assert "charleslebon4707@gmail.com" not in text
        assert "Charles BERNIWEGI" not in text
    assert "+257 62 63 25 59" in data["confidentialite"]
    assert "+257 76 27 87 51" in data["confidentialite"]


def test_address_is_displayed_from_broadest_to_most_specific():
    js = (ROOT / "static/js/interface.js").read_text(encoding="utf-8")
    assert '["Bujumbura",p.quarter,formatAddress(p.address)]' in js
    assert "parts.push(parts.shift())" in js


def test_pharmacy_tab_lists_immediately_and_filters_as_you_type():
    js = (ROOT / "static/js/interface.js").read_text(encoding="utf-8")
    assert 'if(mode==="ph"){ran="ph";if(location.hash==="#resultats")view(1);else location.hash="resultats"}' in js
    assert '$("#q").oninput' in js
    assert 'phNearby' in js and 'phFiltered' in js
    assert 'else url+="pharmacie="+encodeURIComponent(nm||"")' in js
