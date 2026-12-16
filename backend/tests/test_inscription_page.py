"""Tests du parcours d'inscription pharmacie (RED gates)."""
import pytest
from django.urls import reverse
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db


def test_accueil_a_un_bouton_inscription_pharmacien():
    response = APIClient().get(reverse("frontend-accueil"))
    assert response.status_code == 200
    content = response.content.decode()
    # Les libelles viennent du JSON i18n (aucun texte en dur dans le HTML).
    assert 'data-i="regTitle"' in content
    assert 'data-i="regHint"' in content
    assert 'id="reg-pharmacie"' in content
    assert reverse("frontend-inscription") in content


def test_page_inscription_est_publique():
    response = APIClient().get(reverse("frontend-inscription"))
    assert response.status_code == 200
    content = response.content.decode()
    assert "Google" in content
    assert "pharmacie" in content.lower()


def test_page_inscription_charge_le_script_google_quand_configure(settings):
    settings.GOOGLE_CLIENT_ID = "test.apps.googleusercontent.com"
    response = APIClient().get(reverse("frontend-inscription"))
    assert b"accounts.google.com/gsi/client" in response.content
    assert b"test.apps.googleusercontent.com" in response.content


def test_inscription_refuse_email_invalide():
    response = APIClient().post(reverse("auth-register-pharmacy"), {
        "email": "pas-un-email", "google_sub": "s", "pharmacy_name": "X",
    }, format="json")
    assert response.status_code == 400


def test_endpoint_inscription_exige_id_token_en_prod(settings):
    settings.DEBUG = False
    response = APIClient().post(reverse("auth-register-pharmacy"), {
        "email": "a@b.bi", "google_sub": "sub", "pharmacy_name": "X",
    }, format="json")
    assert response.status_code == 401
