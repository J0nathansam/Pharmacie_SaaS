"""Aperçu ordonnance : compact mobile, plein écran au clic, disparition après envoi."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_rx_preview_is_compact_zoomable_and_cleared():
    css = (ROOT / "static/css/interface.css").read_text(encoding="utf-8")
    js = (ROOT / "static/js/interface.js").read_text(encoding="utf-8")
    assert ".rx-preview{" in css and "height:158px;overflow:hidden" in css
    assert "@media(max-width:600px)" in css and "height:134px" in css
    assert ".rx-lightbox{position:fixed;inset:0" in css
    assert "const openLightbox=" in js and "media.onclick=()=>openLightbox" in js
    assert "closeLightbox();" in js
    assert 'pv.hidden=true;pv.innerHTML=""' in js
