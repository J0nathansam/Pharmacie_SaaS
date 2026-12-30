"""BUG: #p-ordonnances doit être affiché par view() quand l'onglet est actif."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_view_toggles_ordonnances_section():
    js = (ROOT / "static/js/espace.js").read_text(encoding="utf-8")
    assert '["stock","profil","abonnement","ordonnances"].forEach(k=>$("#p-"+k).hidden=k!=v)' in js
