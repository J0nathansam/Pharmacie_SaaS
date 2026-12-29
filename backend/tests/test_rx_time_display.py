"""Heure d'envoi affichée dans l'onglet Ordonnances pour distinguer les envois."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_sent_time_is_displayed_in_pharmacist_tab():
    js = (ROOT / "static/js/espace.js").read_text(encoding="utf-8")
    assert 'when.textContent=t("rxSentAt")' in js
    assert 'day:"2-digit",month:"2-digit",year:"numeric",hour:"2-digit",minute:"2-digit"' in js
    patient_js = (ROOT / "static/js/interface.js").read_text(encoding="utf-8")
    assert 't("rxSentAt")+" "+sentAt' in patient_js
    for lang, v in (("fr", "Envoyée le"), ("en", "Sent on"), ("rn", "Yoherejwe ku")):
        import json
        d = json.loads((ROOT / f"static/i18n/{lang}.json").read_text(encoding="utf-8"))
        assert d["rxSentAt"] == v
