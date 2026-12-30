"""Message correct quand on clique Chercher avec le champ vide en mode Médicament."""
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("lang,expected", (
    ("fr", "Indiquez le nom du médicament."),
    ("en", "Enter the medicine name."),
    ("rn", "Andika izina ry’umuti."),
))
def test_need_message_asks_for_medicine(lang, expected):
    d = json.loads((ROOT / f"static/i18n/{lang}.json").read_text(encoding="utf-8"))
    assert d["need"] == expected
    assert "pharmacie" not in d["need"].lower()
    assert "pharmacy" not in d["need"].lower()
    assert "farumasi" not in d["need"].lower()
