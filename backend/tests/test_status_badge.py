"""Le badge de statut reflète le vrai statut de la pharmacie, jamais 'vérifiée' en dur."""
import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db


def test_espace_does_not_hardcode_verified_badge(client):
    html = client.get(reverse("frontend-espace")).content.decode()
    assert 'id="pstat"' in html
    assert 'data-i="vf"' not in html
