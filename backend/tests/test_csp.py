"""La CSP de production est émise sur les réponses."""
import pytest
from django.test import override_settings

pytestmark = pytest.mark.django_db


def test_prod_csp_header_is_set(client):
    with override_settings(
        CSP_DEFAULT="default-src 'self'; frame-ancestors 'none'",
        MIDDLEWARE=[
            "django.middleware.security.SecurityMiddleware",
            "config.security.CSPMiddleware",
            "django.contrib.sessions.middleware.SessionMiddleware",
            "django.middleware.common.CommonMiddleware",
            "django.middleware.csrf.CsrfViewMiddleware",
            "django.contrib.auth.middleware.AuthenticationMiddleware",
            "django.contrib.messages.middleware.MessageMiddleware",
            "django.middleware.clickjacking.XFrameOptionsMiddleware",
        ],
    ):
        response = client.get("/espace-pharmacie/")
    assert response.status_code == 200
    assert response["Content-Security-Policy"] == "default-src 'self'; frame-ancestors 'none'"
