"""Tests de la tolérance aux fautes sécurisée (D4) — RED gates."""
import pytest

from apps.catalog.models import Medicine, MedicineSynonym
from apps.catalog.services import resolve_medicine

pytestmark = pytest.mark.django_db


def test_ambiguous_amoxicilline_vs_ampicilline():
    Medicine.objects.create(generic_name="Amoxicilline")
    Medicine.objects.create(generic_name="Ampicilline")
    assert resolve_medicine("amoxiciline") is None


def test_short_query_below_six_is_not_resolved():
    Medicine.objects.create(generic_name="Amoxicilline")
    assert resolve_medicine("amoxi") is None


def test_unvalidated_synonym_does_not_create_ambiguity():
    medicine = Medicine.objects.create(generic_name="Paracétamol")
    MedicineSynonym.objects.create(
        medicine=medicine, label="paracetamolfaux", language="fr", validated=False
    )
    assert resolve_medicine("Paracétamol").pk == medicine.pk


def test_two_dosages_same_name_typo_is_ambiguous():
    Medicine.objects.create(generic_name="Paracétamol", dosage="500 mg")
    Medicine.objects.create(generic_name="Paracétamol", dosage="1000 mg")
    assert resolve_medicine("paracetamol 600 mg") is None


def test_typo_single_candidate_still_resolves():
    medicine = Medicine.objects.create(generic_name="Amoxicilline")
    assert resolve_medicine("amoxiciline").pk == medicine.pk


def test_exact_match_wins_over_similar_rival():
    Medicine.objects.create(generic_name="Amoxicilline")
    amp = Medicine.objects.create(generic_name="Ampicilline")
    assert resolve_medicine("Ampicilline").pk == amp.pk


def test_dosage_substring_is_not_matched():
    """Régression du bug `rest in expected` : 50 mg ne doit pas donner 500 mg."""
    Medicine.objects.create(generic_name="Paracétamol", dosage="500 mg")
    assert resolve_medicine("Paracétamol 50 mg") is None
