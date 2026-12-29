"""Bouton 'Marquer comme lue' -> 'Déjà lue' mais reste cliquable."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_mark_read_button_keeps_clickable_with_already_read_label():
    js = (ROOT / "static/js/espace.js").read_text(encoding="utf-8")
    assert 'const label=d.status==="lue"?t("rxAlreadyRead"):t("rxMark")' in js
    assert 'btn.disabled=false;btn.textContent=t("rxAlreadyRead")' in js
    for lang, val in (("fr", "Déjà lue"), ("en", "Already read"), ("rn", "Yasomwe")):
        import json
        d = json.loads((ROOT / f"static/i18n/{lang}.json").read_text(encoding="utf-8"))
        assert d["rxAlreadyRead"] == val
