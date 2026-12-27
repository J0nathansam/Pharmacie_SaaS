"""Parité stricte FR/EN/RN et absence de textes non traduits dans templates/JS."""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
LANGS = ("fr", "en", "rn")


def test_three_locales_have_identical_keys():
    data = {
        l: json.load(open(ROOT / f"static/i18n/{l}.json", encoding="utf-8"))
        for l in LANGS
    }
    keys = set(data["fr"])
    assert keys == set(data["en"]) == set(data["rn"])
    optional_blank = {"meta", "sim", "dr", "fb"}
    assert all(
        isinstance(v, str) and (v.strip() or k in optional_blank)
        for d in data.values() for k, v in d.items() if k != "meta"
    )


def test_all_ui_keys_are_translated():
    data = {
        l: json.load(open(ROOT / f"static/i18n/{l}.json", encoding="utf-8"))
        for l in LANGS
    }
    used = set()
    for p in list((ROOT / "templates").glob("*.html")) + list((ROOT / "static/js").glob("*.js")):
        s = p.read_text(encoding="utf-8")
        used |= set(re.findall(r'data-[ip]="([^"]+)"', s))
        used |= set(re.findall(r'\bt\("([^"]+)"\)', s))
    for l in LANGS:
        assert not (used - set(data[l])), (l, used - set(data[l]))
