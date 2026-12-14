"""Fabriques de données de test pour le domaine pharmacie."""
import factory

from apps.accounts.tests.factories import UserFactory
from apps.pharmacies.models import Membership, Pharmacy


class PharmacyFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Pharmacy

    name = factory.Sequence(lambda n: f"Pharmacie {n}")
    address = "Bujumbura"
    status = Pharmacy.Status.VALIDEE


class MembershipFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Membership

    user = factory.SubFactory(UserFactory)
    pharmacy = factory.SubFactory(PharmacyFactory)
    role = Membership.Role.TITULAIRE
    status = Membership.Status.ACCEPTE
