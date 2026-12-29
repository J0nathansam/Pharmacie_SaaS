"""Aperçu du fichier d'ordonnance avant envoi + CSP blob: pour l'aperçu local."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_patient_sees_preview_of_selected_prescription_file():
    js = (ROOT / "static/js/interface.js").read_text(encoding="utf-8")
    assert 'id="rxpreview"' in js
    assert '$("#rxfile").onchange' in js
    assert "URL.createObjectURL(f)" in js
    assert 't("rxSelected")+" : "+f.name' in js


def test_prod_csp_allows_local_blob_preview():
    src = (ROOT / "backend/config/settings/prod.py").read_text(encoding="utf-8")
    assert "img-src 'self' data: blob:" in src
    assert "frame-src blob:" in src
