"""Tests unitaires des services pharmacies (refactor/couverture)."""
import pytest

from apps.pharmacies.models import AuditLog, Membership, Pharmacy
from apps.pharmacies.services import active_pharmacy_for, change_status

pytestmark = pytest.mark.django_db


def test_active_pharmacy_returns_none_without_membership():
    from apps.accounts.models import User

    user = User.objects.create_user(email="solo@b.bi", google_sub="solo")
    assert active_pharmacy_for(user) is None


def test_active_pharmacy_ignores_invited_membership():
    from apps.accounts.models import User

    user = User.objects.create_user(email="invite@b.bi", google_sub="inv")
    pharmacy = Pharmacy.objects.create(name="A")
    Membership.objects.create(user=user, pharmacy=pharmacy, status=Membership.Status.INVITE)
    assert active_pharmacy_for(user) is None


def test_active_pharmacy_ignores_bogus_session_id():
    from apps.accounts.models import User

    user = User.objects.create_user(email="a@b.bi", google_sub="a")
    pharmacy = Pharmacy.objects.create(name="A")
    Membership.objects.create(user=user, pharmacy=pharmacy, status=Membership.Status.ACCEPTE)
    result = active_pharmacy_for(user, session={"active_pharmacy_id": 99999})
    assert result.pk == pharmacy.pk


def test_active_pharmacy_is_deterministic():
    from apps.accounts.models import User

    user = User.objects.create_user(email="multi@b.bi", google_sub="m")
    a = Pharmacy.objects.create(name="A")
    b = Pharmacy.objects.create(name="B")
    first = Membership.objects.create(user=user, pharmacy=b, status=Membership.Status.ACCEPTE)
    Membership.objects.create(user=user, pharmacy=a, status=Membership.Status.ACCEPTE)
    # Départage stable et documenté : plus petit pk de membership.
    assert active_pharmacy_for(user).pk == first.pharmacy_id


def test_change_status_requires_reason_for_suspension():
    pharmacy = Pharmacy.objects.create(name="A")
    with pytest.raises(ValueError):
        change_status(pharmacy, Pharmacy.Status.SUSPENDUE, reason="")
    assert AuditLog.objects.count() == 0


def test_change_status_with_reason_creates_audit():
    pharmacy = Pharmacy.objects.create(name="A")
    change_status(pharmacy, Pharmacy.Status.VALIDEE, reason="OK", actor=None)
    log = AuditLog.objects.get()
    assert log.result == "brouillon->validee"
    assert log.reason == "OK"
