"""La balise de vérification Search Console est rendue si configurée."""
import pytest
from django.test import override_settings

pytestmark = pytest.mark.django_db


def test_verification_meta_is_rendered_when_configured(client):
    with override_settings(GOOGLE_SITE_VERIFICATION="TOKEN-TEST-123"):
        response = client.get("/espace-pharmacie/")
    assert response.status_code == 200
    assert b'name="google-site-verification" content="TOKEN-TEST-123"' in response.content


def test_verification_meta_is_absent_when_empty(client):
    with override_settings(GOOGLE_SITE_VERIFICATION=""):
        response = client.get("/espace-pharmacie/")
    assert b'name="google-site-verification"' not in response.content
