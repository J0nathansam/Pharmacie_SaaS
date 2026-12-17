"""Tests unitaires des services (vérification Google et envoi d'email)."""
from unittest.mock import MagicMock, patch

import pytest
from django.test import override_settings

from apps.accounts.backends import GoogleOIDCBackend
from apps.accounts.models import User
from apps.accounts.services import (
    EmailSender,
    InvalidGoogleToken,
    get_email_sender,
    hash_token,
    verify_google_token,
)

pytestmark = pytest.mark.django_db


def _google_module():
    google = MagicMock()
    google.oauth2.id_token.verify_oauth2_token.return_value = {
        "iss": "https://accounts.google.com",
        "sub": "sub-xyz",
        "email": "jean@pharmacie.bi",
        "email_verified": True,
        "name": "Jean Dupont",
    }
    return google


def test_verify_google_token_returns_normalized_claims():
    google = _google_module()
    with patch.dict("sys.modules", {"google": google, "google.auth": google.auth,
                                    "google.auth.transport": google.auth.transport,
                                    "google.auth.transport.requests": google.auth.transport.requests,
                                    "google.oauth2": google.oauth2,
                                    "google.oauth2.id_token": google.oauth2.id_token}), \
         override_settings(GOOGLE_CLIENT_ID="client-id"):
        claims = verify_google_token("jwt")
    assert claims.sub == "sub-xyz"
    assert claims.email == "jean@pharmacie.bi"


def test_verify_google_token_rejects_empty():
    with pytest.raises(InvalidGoogleToken):
        verify_google_token("")


def test_verify_google_token_rejects_wrong_issuer():
    google = _google_module()
    google.oauth2.id_token.verify_oauth2_token.return_value["iss"] = "https://evil.example"
    with patch.dict("sys.modules", {"google": google, "google.auth": google.auth,
                                    "google.auth.transport": google.auth.transport,
                                    "google.auth.transport.requests": google.auth.transport.requests,
                                    "google.oauth2": google.oauth2,
                                    "google.oauth2.id_token": google.oauth2.id_token}), \
         override_settings(GOOGLE_CLIENT_ID="client-id"), pytest.raises(InvalidGoogleToken):
        verify_google_token("jwt")


def test_verify_google_token_rejects_unverified_email():
    google = _google_module()
    google.oauth2.id_token.verify_oauth2_token.return_value["email_verified"] = False
    with patch.dict("sys.modules", {"google": google, "google.auth": google.auth,
                                    "google.auth.transport": google.auth.transport,
                                    "google.auth.transport.requests": google.auth.transport.requests,
                                    "google.oauth2": google.oauth2,
                                    "google.oauth2.id_token": google.oauth2.id_token}), \
         override_settings(GOOGLE_CLIENT_ID="client-id"), pytest.raises(InvalidGoogleToken):
        verify_google_token("jwt")


def test_verify_google_token_rejects_missing_client_id():
    with override_settings(GOOGLE_CLIENT_ID=""):
        with patch.dict("sys.modules", {"google": MagicMock(), "google.auth": MagicMock(),
                                        "google.auth.transport": MagicMock(),
                                        "google.auth.transport.requests": MagicMock(),
                                        "google.oauth2": MagicMock(),
                                        "google.oauth2.id_token": MagicMock()}):
            with pytest.raises(InvalidGoogleToken):
                verify_google_token("jwt")


def test_get_email_sender_returns_email_sender():
    assert isinstance(get_email_sender(), EmailSender)


def test_hash_token_is_sha256():
    assert hash_token("abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_backend_authenticate_returns_google_user():
    user = User.objects.create_user(email="a@b.bi", google_sub="sub")
    backend = GoogleOIDCBackend()
    assert backend.authenticate(None, google_user=user) is user


def test_backend_get_user_returns_active_user():
    user = User.objects.create_user(email="a@b.bi", google_sub="sub")
    assert GoogleOIDCBackend().get_user(user.pk) == user
