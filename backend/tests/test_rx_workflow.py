"""Onglet Ordonnances, anti-doublon patient, feedback boutons, séparateurs propres."""
import pytest
from pathlib import Path

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parents[2]


def test_pharmacist_has_dedicated_ordonnances_tab_with_badge():
    html = (ROOT / "templates/espace_pharmacie.html").read_text(encoding="utf-8")
    js = (ROOT / "static/js/espace.js").read_text(encoding="utf-8")
    assert 'href="#ordonnances"' in html and 'id="rxbadge"' in html
    assert 'id="p-ordonnances"' in html and 'id="rxl2"' in html
    assert 'tab.classList.toggle("has-new",pending>0)' in js
    assert 'rxNoteLabel' in js  # message facultatif distinct du nom de fichier
    assert "function busy(" in js  # feedback visuel anti-reclic


def test_patient_send_is_locked_and_uses_stable_reference():
    js = (ROOT / "static/js/interface.js").read_text(encoding="utf-8")
    assert "if(sendingRx)return;" in js
    assert 'fd.append("reference","rx-"+h.toString(36))' in js
    assert 'code==="already_sent"?t("rxAlreadySent")' in js
    assert ' · ' not in js  # aucun séparateur point improvisé
