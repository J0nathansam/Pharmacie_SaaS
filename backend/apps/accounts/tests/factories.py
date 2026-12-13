"""Fabriques de données de test."""
import factory

from apps.accounts.models import AccountRecoveryToken, User


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User

    email = factory.Sequence(lambda n: f"pharmacien{n}@pharmacie.bi")
    google_sub = factory.Sequence(lambda n: f"sub-{n}")
    full_name = factory.Faker("name", locale="fr_FR")


class RecoveryTokenFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = AccountRecoveryToken

    user = factory.SubFactory(UserFactory)
