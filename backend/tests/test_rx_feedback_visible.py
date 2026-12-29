"""Messages d'envoi d'ordonnance visibles même après masquage du formulaire."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_rx_feedback_is_outside_form_and_throttle_is_dedicated():
    js = (ROOT / "static/js/interface.js").read_text(encoding="utf-8")
    form_end = js.index('</form>', js.index('id="rxform"'))
    assert js.index('id="rxok"') > form_end
    assert js.index('id="rxerr"') > form_end
    views = (ROOT / "backend/apps/pharmacies/prescription_views.py").read_text(encoding="utf-8")
    assert 'throttle_scope = "prescription"' in views
