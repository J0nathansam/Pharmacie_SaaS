"""Cohérence juridique FR/EN/RN : JOCA, ordonnances, position, cookies, abonnement."""
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("lang", ("fr", "en", "rn"))
def test_legal_pages_are_consistent_with_code_and_joca(lang):
    d = json.loads((ROOT / f"static/i18n/{lang}.json").read_text(encoding="utf-8"))
    for key in ("confidentialite", "conditions", "remboursement", "cookies"):
        assert "JOCA" in d[key], (lang, key)
        assert "jocatechnologie@gmail.com" in d[key], (lang, key)
        assert "charleslebon4707@gmail.com" not in d[key]
        assert "Charles BERNIWEGI" not in d[key]
    # Pas de contradiction sur les ordonnances (envoi volontaire décrit)
    assert "ordonnance" in d["confidentialite"].lower() or "prescription" in d["confidentialite"].lower() or "inyandiko" in d["confidentialite"].lower()
    assert "10" in d["conditions"]  # pilote 10 jours
    assert "+257 62 63 25 59" in d["confidentialite"]
