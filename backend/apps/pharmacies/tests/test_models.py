"""Tests des modèles Pharmacy / Membership (RED gates du lot 2)."""
import pytest
from django.db import IntegrityError, transaction

from apps.accounts.models import User
from apps.pharmacies.models import Membership, Pharmacy

pytestmark = pytest.mark.django_db


def _user(email="pharmacien@pharmacie.bi", sub="sub-1"):
    return User.objects.create_user(email=email, google_sub=sub)


def test_pharmacy_defaults_to_draft():
    pharmacy = Pharmacy.objects.create(name="Pharmacie A", address="Bujumbura")
    assert pharmacy.status == Pharmacy.Status.BROUILLON


def test_pharmacy_string_representation():
    pharmacy = Pharmacy.objects.create(name="Pharmacie A")
    assert str(pharmacy) == "Pharmacie A"


def test_membership_unique_per_user_and_pharmacy():
    user = _user()
    pharmacy = Pharmacy.objects.create(name="Pharmacie A")
    Membership.objects.create(user=user, pharmacy=pharmacy, role=Membership.Role.TITULAIRE)
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            Membership.objects.create(user=user, pharmacy=pharmacy, role=Membership.Role.LECTURE)


def test_user_can_belong_to_several_pharmacies():
    user = _user()
    a = Pharmacy.objects.create(name="Pharmacie A")
    b = Pharmacy.objects.create(name="Pharmacie B")
    Membership.objects.create(user=user, pharmacy=a, role=Membership.Role.TITULAIRE)
    Membership.objects.create(user=user, pharmacy=b, role=Membership.Role.GESTIONNAIRE)
    assert user.memberships.count() == 2


def test_revoked_membership_is_not_active():
    user = _user()
    pharmacy = Pharmacy.objects.create(name="Pharmacie A")
    membership = Membership.objects.create(
        user=user, pharmacy=pharmacy, role=Membership.Role.TITULAIRE,
        status=Membership.Status.REVOQUE,
    )
    assert membership.is_active is False


def test_accepted_membership_is_active():
    user = _user()
    pharmacy = Pharmacy.objects.create(name="Pharmacie A")
    membership = Membership.objects.create(
        user=user, pharmacy=pharmacy, role=Membership.Role.TITULAIRE,
        status=Membership.Status.ACCEPTE,
    )
    assert membership.is_active is True


def test_only_validated_pharmacies_are_publicly_visible():
    Pharmacy.objects.create(name="Validée", status=Pharmacy.Status.VALIDEE)
    Pharmacy.objects.create(name="Brouillon", status=Pharmacy.Status.BROUILLON)
    Pharmacy.objects.create(name="Suspendue", status=Pharmacy.Status.SUSPENDUE)
    assert [p.name for p in Pharmacy.objects.publicly_visible()] == ["Validée"]
