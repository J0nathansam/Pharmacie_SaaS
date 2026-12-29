"""Non-régression des 5 ajustements (horaires, ordonnance, geo, pharmacie, PWA)."""
import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db


def test_interface_preserves_hours_and_has_rx_button(client):
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    js = (root / "static/js/interface.js").read_text(encoding="utf-8")
    assert "RESULTS=data.results||[]" in js  # ne plus écraser h/s/d
    assert 'id="rxbtn"' in js
    assert 'API+"prescriptions/"' in js
    assert "askGeo()" in js
    html = client.get(reverse("frontend-accueil")).content.decode()
    assert 'id="geostatus"' in html
    assert 'src="/static/js/api.js"' in html


def test_espace_shows_received_prescriptions(client):
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    html = client.get(reverse("frontend-espace")).content.decode()
    assert 'id="rxl2"' in html
    js = (root / "static/js/espace.js").read_text(encoding="utf-8")
    assert "pharmacies/me/prescriptions/" in js


def test_directions_url_links_patient_to_pharmacy(client):
    from pathlib import Path

    js = (Path(__file__).resolve().parents[2] / "static/js/interface.js").read_text(encoding="utf-8")
    assert "maps/dir/?api=1" in js
    assert "&origin=" in js and "&destination=" in js
    assert "wayFromMe" in js


def test_sw_caches_assets_but_never_api(client):
    from pathlib import Path

    sw = (Path(__file__).resolve().parents[2] / "pwa/sw.js").read_text(encoding="utf-8")
    assert "/static/js/espace.js" in sw
    assert "ASSETS_CACHE" in sw
    assert "Jamais de cache sur HTML, i18n ni API" in sw
