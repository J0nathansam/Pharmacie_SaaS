"""L'espace pharmacie contient l'écran d'inscription pour un compte sans pharmacie."""
import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db


def test_espace_contains_registration_form(client):
    response = client.get(reverse("frontend-espace"))
    assert response.status_code == 200
    html = response.content.decode()
    assert 'id="inscription"' in html
    assert 'id="rf"' in html
    assert 'data-i="regTitle"' in html
    assert 'data-i="regLicence"' in html
