"""Alerte visuelle pour nouvelle ordonnance côté pharmacien (badge + bandeau + polling)."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_new_prescription_alert_is_visible():
    html = (ROOT / "templates/espace_pharmacie.html").read_text(encoding="utf-8")
    js = (ROOT / "static/js/espace.js").read_text(encoding="utf-8")
    css = (ROOT / "static/css/espace.css").read_text(encoding="utf-8")
    assert 'id="rxdalert"' in html and 'id="rxdalertbtn"' in html
    assert 'alertBox.hidden=pending===0' in js
    assert 'setInterval(async()=>{' in js and '60000' in js
    assert '.rxd-alert{' in css
