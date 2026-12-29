"""Position patient non persistée, message persistant jusqu'à acceptation, bouton Ajouter."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_patient_location_never_stored_but_acceptance_flag_is():
    js = (ROOT / "static/js/interface.js").read_text(encoding="utf-8")
    assert 'GEO_OK_KEY="joca-geo-ok"' in js
    assert 'localStorage.setItem(GEO_OK_KEY,"1")' in js
    assert "geo={lat:pos.coords.latitude,lon:pos.coords.longitude}" in js
    assert 'show(t("geoDenied"),true)' in js  # message + bouton à chaque ouverture si refus
    assert '$("#geoenable").onclick=()=>askGeo(false)' in js
    # Aucune écriture de lat/lon en localStorage : seul le booléen est stocké.
    assert 'localStorage.setItem(GEO_OK_KEY,"1")' in js
    assert 'localStorage.setItem("' not in js  # aucune coordonnée ni donnée de santé en localStorage


def test_search_view_does_not_persist_coordinates():
    src = (ROOT / "backend/apps/search/views.py").read_text(encoding="utf-8")
    assert "SearchLog.objects.create(" in src
    assert "lat=" not in src.split("SearchLog.objects.create(")[1]
    assert "lon=" not in src.split("SearchLog.objects.create(")[1]


def test_add_medicine_button_builds_local_search_list():
    js = (ROOT / "static/js/interface.js").read_text(encoding="utf-8")
    assert 'function add(){const q=$("#q").value.trim()' in js
    assert "if(!sel.includes(q))sel.push(q)" in js
    assert '$("#add").hidden=mode!="med"' in js
