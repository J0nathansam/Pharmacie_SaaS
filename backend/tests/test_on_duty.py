"""Case 'De garde ce soir' : visible si cochée, absente sinon, horaires toujours affichés."""
import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db


def test_on_duty_message_only_when_checked_and_hours_always_present():
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    js = (root / "static/js/interface.js").read_text(encoding="utf-8")
    assert '${p.g?" · <strong>"+esc(t("gd"))+"</strong>":""}' in js
    assert '${esc(h)}' in js  # horaires toujours rendus sur la fiche
    assert '${p.h&&p.h[0]?" · "+esc(hhmm(p.h[0])+"–"+hhmm(p.h[1])):""}' in js
    for lang, label in (("fr", "De garde ce soir"), ("en", "On duty tonight"), ("rn", "Irakora nijoro")):
        import json
        d = json.loads((root / f"static/i18n/{lang}.json").read_text(encoding="utf-8"))
        assert d["gd"] == label
