"""Cookie CSRF posé sur l'accueil (patient neuf) + état d'ordonnance visible."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_home_sets_csrf_cookie(client):
    res = client.get("/")
    assert res.status_code == 200
    assert "csrftoken" in res.cookies


def test_patient_state_banner_is_wired():
    js = (ROOT / "static/js/interface.js").read_text(encoding="utf-8")
    assert 'id="rxstate"' in js
    assert 'prescriptions/status/?pharmacy_id=' in js
    assert 't("rxState_"+st)' in js
