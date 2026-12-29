"""Non-régression des 5 findings ECC sur le parcours ordonnance."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_rx_js_fixes():
    js = (ROOT / "static/js/interface.js").read_text(encoding="utf-8")
    assert js.count('$("#rxfile").onchange=') == 1
    assert 'if(f)rxRemember(rxRef(f));showRxState(f)' in js
    assert 'if(code==="already_sent")showRxState(f)' in js
    assert 'rxLastRef()' in js
    assert 'rxRemember(rxRef(f))' in js


def test_rx_backend_fixes():
    views = (ROOT / "backend/apps/pharmacies/prescription_views.py").read_text(encoding="utf-8")
    base = (ROOT / "backend/config/settings/base.py").read_text(encoding="utf-8")
    assert 'throttle_scope = "prescription_status"' in views
    assert '"prescription_status": "60/hour"' in base
    assert "Jamais d'original_name" in views
    assert views.index("Verrou anti-clics multiples") < views.index("validate_and_save(")
