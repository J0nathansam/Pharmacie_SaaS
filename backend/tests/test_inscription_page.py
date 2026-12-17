"""Tests du bouton « Enregistrer ma pharmacie » (parcours simplifié)."""
import pytest
from django.urls import reverse
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db


def test_accueil_a_un_bouton_inscription_pharmacien():
    response = APIClient().get(reverse("frontend-accueil"))
    assert response.status_code == 200
    content = response.content.decode()
    # Les libellés viennent du JSON i18n (aucun texte en dur dans le HTML).
    assert 'data-i="regTitle"' in content
    assert 'data-i="regHint"' in content
    assert 'id="reg-pharmacie"' in content


def test_bouton_inscription_mene_a_la_connexion():
    """Le bouton enregistre mene directement a la page de connexion Google."""
    response = APIClient().get(reverse("frontend-accueil"))
    content = response.content.decode()
    assert f'href="{reverse("frontend-espace")}" id="reg-pharmacie"' in content


def test_pas_de_page_inscription_intermediaire():
    """Il n'y a plus de formulaire avant connexion : le profil se remplit apres."""
    from django.urls import NoReverseMatch, resolve

    with pytest.raises(NoReverseMatch):
        reverse("frontend-inscription")


def test_endpoint_inscription_exige_email_valide():
    response = APIClient().post(reverse("auth-register-pharmacy"), {
        "email": "pas-un-email", "google_sub": "s", "pharmacy_name": "X",
    }, format="json")
    assert response.status_code == 400
