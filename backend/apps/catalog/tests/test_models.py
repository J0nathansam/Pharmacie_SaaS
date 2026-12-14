"""Tests des modèles catalogue (RED gates du lot 3)."""
import pytest
from django.db import IntegrityError, transaction

from apps.catalog.models import Medicine, MedicineSynonym

pytestmark = pytest.mark.django_db


def test_medicine_requires_generic_name():
    with pytest.raises(ValueError):
        Medicine.objects.create(generic_name="")


def test_medicine_string_representation():
    medicine = Medicine.objects.create(generic_name="Paracétamol", dosage="500 mg")
    assert "Paracétamol" in str(medicine)
    assert "500 mg" in str(medicine)


def test_synonym_is_attached_to_medicine():
    medicine = Medicine.objects.create(generic_name="Paracétamol")
    synonym = MedicineSynonym.objects.create(medicine=medicine, label="Paracetamol", language="en")
    assert synonym.medicine == medicine
    assert medicine.synonyms.count() == 1


def test_same_form_and_dosage_are_distinct_medicines():
    Medicine.objects.create(generic_name="Paracétamol", form="comprimé", dosage="500 mg")
    Medicine.objects.create(generic_name="Paracétamol", form="comprimé", dosage="1000 mg")
    assert Medicine.objects.count() == 2


def test_duplicate_synonym_for_same_medicine_rejected():
    medicine = Medicine.objects.create(generic_name="Paracétamol")
    MedicineSynonym.objects.create(medicine=medicine, label="paracetamol", language="fr")
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            MedicineSynonym.objects.create(medicine=medicine, label="paracetamol", language="fr")
