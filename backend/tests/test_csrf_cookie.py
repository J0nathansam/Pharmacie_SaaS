"""Le cookie CSRF doit être posé sur les pages qui écrivent via le JS."""
import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db


def test_espace_pharmacie_sets_csrf_cookie(client):
    response = client.get(reverse("frontend-espace"))
    assert response.status_code == 200
    assert "csrftoken" in response.cookies
    assert response.cookies["csrftoken"].value


def test_admin_page_sets_csrf_cookie(client):
    # Page sans session : le cookie doit quand même être posé (réponse 401).
    response = client.get(reverse("frontend-admin"))
    assert response.status_code in (200, 401)
    assert "csrftoken" in response.cookies
