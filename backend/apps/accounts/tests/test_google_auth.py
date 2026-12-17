"""Tests d'intégration de l'authentification Google-only (RED gates)."""
from unittest.mock import patch

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.models import User

pytestmark = pytest.mark.django_db

# Les noms d'URL sont résolus dans les tests (et non au chargement du module) pour que
# le RED provienne de l'absence d'implémentation, pas d'une erreur d'import.
URL_NAME = "auth-google"


def _url(name=URL_NAME):
    return reverse(name)


def _token(sub="sub-123", email="jean@pharmacie.bi", name="Jean Dupont"):
    return {"sub": sub, "email": email, "name": name, "email_verified": True}


def test_valid_id_token_creates_user_without_password():
    with patch("apps.accounts.views.verify_google_token", return_value=_token()):
        response = APIClient().post(_url(), {"id_token": "fake"}, format="json")
    assert response.status_code == 200
    assert response.data["success"] is True
    assert isinstance(response.data["data"], dict)
    assert User.objects.count() == 1
    assert User.objects.get(google_sub="sub-123")
    assert "password" not in response.data["data"]


def test_existing_google_sub_logs_in_without_new_user():
    User.objects.create_user(email="jean@pharmacie.bi", google_sub="sub-123")
    with patch("apps.accounts.views.verify_google_token", return_value=_token()):
        response = APIClient().post(_url(), {"id_token": "fake"}, format="json")
    assert response.status_code == 200
    assert User.objects.count() == 1


def test_same_email_different_sub_does_not_merge_accounts():
    with patch("apps.accounts.views.verify_google_token", return_value=_token(sub="sub-1")):
        APIClient().post(_url(), {"id_token": "fake"}, format="json")
    with patch("apps.accounts.views.verify_google_token", return_value=_token(sub="sub-2")):
        response = APIClient().post(_url(), {"id_token": "fake"}, format="json")
    assert response.status_code == 200
    assert User.objects.count() == 2


def test_invalid_token_returns_401():
    from apps.accounts.services import InvalidGoogleToken

    with patch("apps.accounts.views.verify_google_token", side_effect=InvalidGoogleToken("bad")):
        response = APIClient().post(_url(), {"id_token": "bad"}, format="json")
    assert response.status_code == 401
    assert response.data["success"] is False


def test_missing_id_token_returns_400():
    response = APIClient().post(_url(), {}, format="json")
    assert response.status_code == 400


@pytest.mark.parametrize(
    "reason",
    ["expired", "wrong_issuer", "wrong_audience", "bad_signature"],
)
def test_token_validation_errors_return_401(reason):
    from apps.accounts.services import InvalidGoogleToken

    with patch("apps.accounts.views.verify_google_token", side_effect=InvalidGoogleToken(reason)):
        response = APIClient().post(_url(), {"id_token": "fake"}, format="json")
    assert response.status_code == 401


def test_response_never_contains_password_or_raw_token():
    with patch("apps.accounts.views.verify_google_token", return_value=_token()):
        response = APIClient().post(_url(), {"id_token": "secret-raw"}, format="json")
    body = str(response.data)
    assert "password" not in body
    assert "secret-raw" not in body


def test_login_sets_httponly_session_cookie():
    with patch("apps.accounts.views.verify_google_token", return_value=_token()):
        response = APIClient().post(_url(), {"id_token": "fake"}, format="json")
    cookie = response.cookies.get("sessionid")
    assert cookie is not None
    assert cookie["httponly"] is True


def test_logout_requires_auth_and_clears_session():
    client = APIClient()
    assert client.post(_url("auth-logout"), {}, format="json").status_code == 401
    with patch("apps.accounts.views.verify_google_token", return_value=_token()):
        client.post(_url(), {"id_token": "fake"}, format="json")
    assert client.post(_url("auth-logout"), {}, format="json").status_code == 200
    assert client.get(_url("auth-me")).status_code == 401
