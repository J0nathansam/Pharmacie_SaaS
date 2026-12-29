"""Bouton 'Supprimer ma pharmacie' dans le profil, avec vérifications visibles."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_delete_button_in_profile_with_checks():
    html = (ROOT / "templates/espace_pharmacie.html").read_text(encoding="utf-8")
    js = (ROOT / "static/js/espace.js").read_text(encoding="utf-8")
    assert 'id="del-box"' in html and 'id="del-open"' in html
    assert 'id="delreason"' in html and 'id="delcheck"' in html
    assert 'pharmacies/me/delete/' in js
    assert 'delReasonShort' in js and 'delCheckRequired' in js and 'delFinalConfirm' in js
