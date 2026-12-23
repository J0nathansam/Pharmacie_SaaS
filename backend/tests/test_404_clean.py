"""Les 404 (dont /favicon.ico) renvoient un JSON propre, jamais un 500 DRF."""
import pytest

pytestmark = pytest.mark.django_db


def test_unknown_url_returns_clean_404(client):
    response = client.get("/favicon.ico")
    assert response.status_code == 404
    assert response.json()["success"] is False


def test_base_declares_icon(client):
    html = client.get("/espace-pharmacie/").content.decode()
    assert 'rel="icon"' in html
