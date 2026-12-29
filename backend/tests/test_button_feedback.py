"""Tous les boutons d'action ont un retour visuel et un message en cas de coupure réseau."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_api_handles_network_drop_for_every_button():
    api = (ROOT / "static/js/api.js").read_text(encoding="utf-8")
    assert 'err_network' in api
    assert 'async function busyBtn(' in api
    assert 'document.body.contains(btn)&&btn.dataset.done!=="1"' in api


def test_admin_pharmacist_and_patient_buttons_show_feedback():
    admin = (ROOT / "static/js/admin.js").read_text(encoding="utf-8")
    espace = (ROOT / "static/js/espace.js").read_text(encoding="utf-8")
    interface = (ROOT / "static/js/interface.js").read_text(encoding="utf-8")
    assert admin.count("busyBtn(") >= 4
    assert "async function busy(" in espace
    assert 'btn.textContent=t("processing")' in interface  # bouton Chercher
    assert "if(sendingRx)return;" in interface  # verrou ordonnance
    for lang in ("fr", "en", "rn"):
        import json
        d = json.loads((ROOT / f"static/i18n/{lang}.json").read_text(encoding="utf-8"))
        assert "err_network" in d and "processing" in d
