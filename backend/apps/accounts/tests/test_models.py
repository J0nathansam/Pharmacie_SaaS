"""Tests du modèle User sans mot de passe et du token de récupération."""
from datetime import timedelta

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.accounts.models import AccountRecoveryToken, User

pytestmark = pytest.mark.django_db

EMAIL = "jean@pharmacie.bi"


def test_user_has_no_password_field():
    names = [field.name for field in User._meta.get_fields()]
    assert "password" not in names


def test_user_create_has_no_usable_password():
    user = User.objects.create_user(email=EMAIL, google_sub="sub-123", full_name="Jean")
    # `password = None` reste un attribut de classe (technique Django pour retirer le champ),
    # mais aucune valeur de hash n'est jamais stockée ni utilisable.
    assert getattr(user, "password") is None
    assert user.has_usable_password() is False
    assert user.google_sub == "sub-123"


def test_google_sub_is_unique():
    User.objects.create_user(email=EMAIL, google_sub="sub-123")
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            User.objects.create_user(email="autre@pharmacie.bi", google_sub="sub-123")


def test_same_email_different_sub_remains_two_accounts():
    """§6.1 : ne pas fusionner deux comptes sur la seule base de l'email."""
    first = User.objects.create_user(email=EMAIL, google_sub="sub-1")
    second = User.objects.create_user(email="JEAN@PHARMACIE.BI", google_sub="sub-2")
    assert first.pk != second.pk
    assert User.objects.count() == 2


def test_recovery_token_stores_hash_not_raw():
    user = User.objects.create_user(email=EMAIL, google_sub="sub-1")
    token = AccountRecoveryToken.objects.create_for_user(user, raw_token="secret-brut")
    assert token.token_hash != "secret-brut"
    assert len(token.token_hash) == 64
    assert "secret-brut" not in token.token_hash


def test_recovery_token_default_expiry_is_30_minutes():
    user = User.objects.create_user(email=EMAIL, google_sub="sub-1")
    before = timezone.now() + timedelta(minutes=30)
    token = AccountRecoveryToken.objects.create_for_user(user, raw_token="abc")
    after = timezone.now() + timedelta(minutes=30)
    assert before <= token.expires_at <= after
