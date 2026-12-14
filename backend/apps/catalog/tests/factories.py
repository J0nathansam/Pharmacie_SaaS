"""Fabriques du catalogue pour les tests."""
import factory

from apps.catalog.models import Medicine, MedicineSynonym


class MedicineFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Medicine

    generic_name = factory.Sequence(lambda n: f"Médicament {n}")
    form = "comprimé"
    dosage = "500 mg"


class MedicineSynonymFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = MedicineSynonym

    medicine = factory.SubFactory(MedicineFactory)
    label = factory.Sequence(lambda n: f"synonyme{n}")
    language = "fr"
