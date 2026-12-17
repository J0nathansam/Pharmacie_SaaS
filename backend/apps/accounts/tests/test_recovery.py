"""Tests de la récupération de compte silencieuse (RED gates)."""
from datetime import timedelta
from unittest.mock import patch

import pytest
from django.urls import reverse
from django.utils import timezone
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.accounts.models import AccountRecoveryToken, User

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def clean_throttle_cache():
    """Isole le rate limit entre les tests (sinon le 429 contamine les suivants)."""
    cache.clear()


# Résolution différée des URLs : le RED doit venir de l'absence d'implémentation,
# pas d'un NoReverseMatch pendant la collecte des tests.
RECOVER_NAME = "auth-recover"
CONFIRM_NAME = "auth-recover-confirm"


def _recover_url():
    return reverse(RECOVER_NAME)


def _confirm_url():
    return reverse(CONFIRM_NAME)


def _user(email="jean@pharmacie.bi"):
    return User.objects.create_user(email=email, google_sub=f"sub-{email}")


def test_recover_unknown_email_returns_202():
    response = APIClient().post(_recover_url(), {"email": "inconnu@pharmacie.bi"}, format="json")
    assert response.status_code == 202
    assert response.data["success"] is True
    assert AccountRecoveryToken.objects.count() == 0


def test_recover_invalid_email_returns_202():
    response = APIClient().post(_recover_url(), {"email": "pas-un-email"}, format="json")
    assert response.status_code == 202
    assert response.data["success"] is True
    assert AccountRecoveryToken.objects.count() == 0


def test_recover_valid_email_returns_202():
    _user()
    with patch("apps.accounts.views.get_email_sender") as sender:
        response = APIClient().post(_recover_url(), {"email": "jean@pharmacie.bi"}, format="json")
    assert response.status_code == 202
    sender.return_value.send_recovery.assert_called_once()


def test_recover_responses_are_identical_for_all_cases():
    _user()
    unknown = APIClient().post(_recover_url(), {"email": "inconnu@pharmacie.bi"}, format="json").data
    invalid = APIClient().post(_recover_url(), {"email": "pas-un-email"}, format="json").data
    valid = APIClient().post(_recover_url(), {"email": "jean@pharmacie.bi"}, format="json").data
    assert unknown == invalid == valid


def test_recover_response_has_no_token_or_user_info():
    _user()
    with patch("apps.accounts.views.get_email_sender"):
        response = APIClient().post(_recover_url(), {"email": "jean@pharmacie.bi"}, format="json")
    body = str(response.data)
    assert "token" not in body
    assert "jean" not in body


def test_recover_uses_normalized_email_for_lookup():
    _user()
    with patch("apps.accounts.views.get_email_sender") as sender:
        APIClient().post(_recover_url(), {"email": "JEAN@PHARMACIE.BI"}, format="json")
    args = sender.return_value.send_recovery.call_args
    sent_email = args.args[0] if args.args else args.kwargs.get("email")
    assert sent_email == "jean@pharmacie.bi"


def test_confirm_valid_token_returns_202_and_marks_used():
    user = _user()
    token = AccountRecoveryToken.objects.create_for_user(user, raw_token="brut")
    response = APIClient().post(_confirm_url(), {"token": "brut"}, format="json")
    assert response.status_code == 202
    token.refresh_from_db()
    assert token.used_at is not None


def test_confirm_reused_token_returns_400():
    user = _user()
    AccountRecoveryToken.objects.create_for_user(user, raw_token="brut")
    APIClient().post(_confirm_url(), {"token": "brut"}, format="json")
    assert APIClient().post(_confirm_url(), {"token": "brut"}, format="json").status_code == 400


def test_confirm_expired_token_returns_400():
    user = _user()
    token = AccountRecoveryToken.objects.create_for_user(user, raw_token="brut")
    token.expires_at = timezone.now() - timedelta(minutes=1)
    token.save(update_fields=["expires_at"])
    assert APIClient().post(_confirm_url(), {"token": "brut"}, format="json").status_code == 400


def test_confirm_unknown_token_returns_400():
    assert APIClient().post(_confirm_url(), {"token": "inconnu"}, format="json").status_code == 400


def test_recover_rate_limit_returns_429():
    cache.clear()
    _user()
    with patch("apps.accounts.views.get_email_sender"):
        codes = [
            APIClient().post(_recover_url(), {"email": "jean@pharmacie.bi"}, format="json").status_code
            for _ in range(4)
        ]
    assert codes[-1] == 429
