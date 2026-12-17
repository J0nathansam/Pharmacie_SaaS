"""Tests de la résolution des médicaments et synonymes (RED gates)."""
import pytest

from apps.catalog.models import Medicine, MedicineSynonym
from apps.catalog.services import resolve_medicine

pytestmark = pytest.mark.django_db


def test_resolve_by_generic_name_case_and_accents_insensitive():
    Medicine.objects.create(generic_name="Paracétamol")
    assert resolve_medicine("paracetamol").generic_name == "Paracétamol"


def test_resolve_by_synonym_english():
    medicine = Medicine.objects.create(generic_name="Paracétamol")
    MedicineSynonym.objects.create(medicine=medicine, label="Acetaminophen", language="en", validated=True)
    assert resolve_medicine("acetaminophen").pk == medicine.pk


def test_resolve_by_brand_name():
    Medicine.objects.create(generic_name="Paracétamol", brand_name="Doliprane")
    assert resolve_medicine("Doliprane").brand_name == "Doliprane"


def test_different_dosage_is_not_the_same_medicine():
    low = Medicine.objects.create(generic_name="Paracétamol", dosage="500 mg")
    high = Medicine.objects.create(generic_name="Paracétamol", dosage="1000 mg")
    assert resolve_medicine("Paracétamol 500 mg").pk == low.pk
    assert resolve_medicine("Paracétamol 1000 mg").pk == high.pk


def test_different_form_is_not_the_same_medicine():
    tablet = Medicine.objects.create(generic_name="Paracétamol", form="comprimé")
    syrup = Medicine.objects.create(generic_name="Paracétamol", form="sirop")
    assert resolve_medicine("Paracétamol comprimé").pk == tablet.pk
    assert resolve_medicine("Paracétamol sirop").pk == syrup.pk


def test_typo_matches_with_high_similarity():
    Medicine.objects.create(generic_name="Amoxicilline")
    assert resolve_medicine("amoxiciline").generic_name == "Amoxicilline"


def test_unknown_medicine_returns_none():
    Medicine.objects.create(generic_name="Paracétamol")
    assert resolve_medicine("xyznonexistent123456") is None


def test_too_short_query_is_not_resolved():
    Medicine.objects.create(generic_name="Paracétamol")
    assert resolve_medicine("pa") is None
