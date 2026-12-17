"""Tests d'isolation multi-pharmacie (§7.5 du cahier) — RED gates."""
import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.pharmacies.models import Membership, Pharmacy

pytestmark = pytest.mark.django_db


def _pharmacy(name, status=Pharmacy.Status.VALIDEE):
    return Pharmacy.objects.create(name=name, status=status, address="Bujumbura")


def _member(email, sub, pharmacy, role=Membership.Role.TITULAIRE):
    user = User.objects.create_user(email=email, google_sub=sub)
    Membership.objects.create(user=user, pharmacy=pharmacy, role=role, status=Membership.Status.ACCEPTE)
    return user


def _login(client, email, sub):
    """Connecte un user via le backend Google simulé (session, pas de mot de passe)."""
    user = User.objects.get(email=email)
    client.force_login(user, backend="apps.accounts.backends.GoogleOIDCBackend")
    return user


def test_unauthenticated_cannot_access_private_pharmacy():
    response = APIClient().get(reverse("pharmacy-me"))
    assert response.status_code in (401, 403)


def test_user_without_membership_gets_403():
    _pharmacy("Pharmacie A")
    user = User.objects.create_user(email="sans@pharmacie.bi", google_sub="solo")
    client = APIClient()
    _login(client, "sans@pharmacie.bi", "solo")
    response = client.get(reverse("pharmacy-me"))
    assert response.status_code == 403


def test_member_reads_only_his_pharmacy():
    a = _pharmacy("Pharmacie A")
    _member("a@pharmacie.bi", "sub-a", a)
    client = APIClient()
    _login(client, "a@pharmacie.bi", "sub-a")
    response = client.get(reverse("pharmacy-me"))
    assert response.status_code == 200
    assert response.data["data"]["id"] == a.pk
    assert response.data["data"]["name"] == "Pharmacie A"


def test_cannot_read_other_pharmacy_by_id_in_query():
    a = _pharmacy("Pharmacie A")
    b = _pharmacy("Pharmacie B")
    _member("a@pharmacie.bi", "sub-a", a)
    client = APIClient()
    _login(client, "a@pharmacie.bi", "sub-a")
    response = client.get(reverse("pharmacy-detail", args=[b.pk]))
    assert response.status_code == 404


def test_cannot_patch_other_pharmacy():
    a = _pharmacy("Pharmacie A")
    b = _pharmacy("Pharmacie B")
    _member("a@pharmacie.bi", "sub-a", a)
    client = APIClient()
    _login(client, "a@pharmacie.bi", "sub-a")
    response = client.patch(reverse("pharmacy-detail", args=[b.pk]), {"name": "Piratée"}, format="json")
    assert response.status_code == 404
    b.refresh_from_db()
    assert b.name == "Pharmacie B"


def test_cannot_delete_other_pharmacy():
    a = _pharmacy("Pharmacie A")
    b = _pharmacy("Pharmacie B")
    _member("a@pharmacie.bi", "sub-a", a)
    client = APIClient()
    _login(client, "a@pharmacie.bi", "sub-a")
    response = client.delete(reverse("pharmacy-detail", args=[b.pk]))
    assert response.status_code == 404
    assert Pharmacy.objects.filter(pk=b.pk).exists()


def test_pharmacy_id_in_payload_is_ignored():
    a = _pharmacy("Pharmacie A")
    b = _pharmacy("Pharmacie B")
    _member("a@pharmacie.bi", "sub-a", a)
    client = APIClient()
    _login(client, "a@pharmacie.bi", "sub-a")
    response = client.patch(reverse("pharmacy-me"), {"name": "Mon nom", "id": b.pk}, format="json")
    assert response.status_code == 200
    a.refresh_from_db()
    b.refresh_from_db()
    assert a.name == "Mon nom"
    assert b.name == "Pharmacie B"


def test_revoked_member_loses_access():
    a = _pharmacy("Pharmacie A")
    user = _member("a@pharmacie.bi", "sub-a", a)
    client = APIClient()
    _login(client, "a@pharmacie.bi", "sub-a")
    assert client.get(reverse("pharmacy-me")).status_code == 200
    Membership.objects.filter(user=user, pharmacy=a).update(status=Membership.Status.REVOQUE)
    assert client.get(reverse("pharmacy-me")).status_code == 403


def test_ordinary_user_cannot_access_admin_endpoint():
    a = _pharmacy("Pharmacie A")
    _member("a@pharmacie.bi", "sub-a", a)
    client = APIClient()
    _login(client, "a@pharmacie.bi", "sub-a")
    response = client.get(reverse("admin-pharmacies"))
    assert response.status_code == 403


def test_invited_member_has_no_access_until_accepted():
    a = _pharmacy("Pharmacie A")
    user = User.objects.create_user(email="invite@pharmacie.bi", google_sub="sub-i")
    membership = Membership.objects.create(user=user, pharmacy=a, role=Membership.Role.TITULAIRE)
    client = APIClient()
    _login(client, "invite@pharmacie.bi", "sub-i")
    assert client.get(reverse("pharmacy-me")).status_code == 403
    membership.status = Membership.Status.ACCEPTE
    membership.save(update_fields=["status"])
    assert client.get(reverse("pharmacy-me")).status_code == 200


def test_session_cannot_point_to_other_pharmacy():
    a = _pharmacy("Pharmacie A")
    b = _pharmacy("Pharmacie B")
    _member("a@pharmacie.bi", "sub-a", a)
    client = APIClient()
    _login(client, "a@pharmacie.bi", "sub-a")
    session = client.session
    session["active_pharmacy_id"] = b.pk
    session.save()
    response = client.get(reverse("pharmacy-me"))
    assert response.status_code == 200
    assert response.data["data"]["id"] == a.pk


def test_unauthenticated_patch_and_delete_return_401():
    a = _pharmacy("Pharmacie A")
    client = APIClient()
    assert client.patch(reverse("pharmacy-detail", args=[a.pk]), {}, format="json").status_code in (401, 403)
    assert client.delete(reverse("pharmacy-detail", args=[a.pk])).status_code in (401, 403)


def test_admin_status_change_requires_staff():
    a = _pharmacy("Pharmacie A")
    _member("a@pharmacie.bi", "sub-a", a)
    client = APIClient()
    _login(client, "a@pharmacie.bi", "sub-a")
    response = client.patch(
        reverse("admin-pharmacy-status", args=[a.pk]), {"status": "suspendue"}, format="json"
    )
    assert response.status_code == 403


def test_owner_can_patch_and_close_his_pharmacy():
    a = _pharmacy("Pharmacie A")
    _member("a@pharmacie.bi", "sub-a", a)
    client = APIClient()
    _login(client, "a@pharmacie.bi", "sub-a")
    assert client.patch(reverse("pharmacy-detail", args=[a.pk]), {"address": "Rue"}, format="json").status_code == 200
    assert client.delete(reverse("pharmacy-detail", args=[a.pk])).status_code == 200
    a.refresh_from_db()
    assert a.address == "Rue"
    assert a.status == Pharmacy.Status.CLOTUREE


def test_admin_can_change_status_with_reason():
    a = _pharmacy("Pharmacie A")
    admin = User.objects.create_user(email="admin@b.bi", google_sub="admin", is_staff=True)
    client = APIClient()
    _login(client, "admin@b.bi", "admin")
    response = client.patch(
        reverse("admin-pharmacy-status", args=[a.pk]),
        {"status": "suspendue", "reason": "Vérification en cours"}, format="json",
    )
    assert response.status_code == 200
    a.refresh_from_db()
    assert a.status == Pharmacy.Status.SUSPENDUE


def test_admin_status_change_rejects_invalid_status():
    a = _pharmacy("Pharmacie A")
    admin = User.objects.create_user(email="admin@b.bi", google_sub="admin", is_staff=True)
    client = APIClient()
    _login(client, "admin@b.bi", "admin")
    response = client.patch(
        reverse("admin-pharmacy-status", args=[a.pk]), {"status": "inconnu"}, format="json"
    )
    assert response.status_code == 400


def test_member_of_two_pharmacies_uses_active_one():
    a = _pharmacy("Pharmacie A")
    b = _pharmacy("Pharmacie B")
    user = _member("multi@pharmacie.bi", "sub-m", a)
    Membership.objects.create(user=user, pharmacy=b, role=Membership.Role.GESTIONNAIRE,
                              status=Membership.Status.ACCEPTE)
    client = APIClient()
    _login(client, "multi@pharmacie.bi", "sub-m")
    session = client.session
    session["active_pharmacy_id"] = b.pk
    session.save()
    response = client.get(reverse("pharmacy-me"))
    assert response.status_code == 200
    assert response.data["data"]["id"] == b.pk
