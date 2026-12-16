"""Tests du flux Google en mode redirect (RED puis GREEN)."""
import pytest
from django.test import Client
from django.urls import reverse
from unittest.mock import patch

from apps.accounts.services import InvalidGoogleToken

pytestmark = pytest.mark.django_db


def test_callback_route_exists():
    assert reverse("auth-google-callback") == "/api/v1/auth/google/callback/"
    assert reverse("auth-register-callback") == "/api/v1/auth/register/pharmacy/callback/"


def test_callback_rejects_get_without_token():
    # Le callback accepte GET et POST (diagnostic), mais refuse sans jeton.
    response = Client().get(reverse("auth-google-callback"))
    assert response.status_code == 400
    assert response.json()["error"] == "Jeton absent."


def test_callback_rejects_missing_credential():
    response = Client().post(reverse("auth-google-callback"), {})
    assert response.status_code == 400


def test_callback_rejects_invalid_token():
    with patch("apps.accounts.oauth_views.verify_google_token",
               side_effect=InvalidGoogleToken("bad")):
        response = Client().post(reverse("auth-google-callback"), {"credential": "fake"})
    assert response.status_code == 401


def test_callback_logs_in_and_redirects():
    from apps.accounts.models import User
    with patch("apps.accounts.oauth_views.verify_google_token", return_value=type(
        "C", (), {"sub": "sub-r", "email": "r@b.bi", "full_name": "R", "email_verified": True}
    )()):
        response = Client().post(reverse("auth-google-callback"), {"credential": "fake"})
    assert response.status_code == 302
    assert response["Location"] == "/espace-pharmacie/"
    assert User.objects.filter(google_sub="sub-r").exists()


def test_register_callback_redirects_with_credential():
    with patch("apps.accounts.oauth_views.verify_google_token", return_value=type(
        "C", (), {"sub": "s", "email": "a@b.bi", "full_name": "A", "email_verified": True}
    )()):
        response = Client().post(reverse("auth-register-callback"), {"credential": "fake"})
    assert response.status_code == 302
    assert "credential=fake" in response["Location"]


def test_espace_js_uses_redirect_mode():
    from pathlib import Path

    js = (Path(__file__).resolve().parent.parent.parent / "static/js/espace.js").read_text()
    assert 'ux_mode:"redirect"' in js
    assert "login_uri" in js
