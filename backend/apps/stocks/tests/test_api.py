"""Tests API de gestion du stock par la pharmacie (RED gates lot 4)."""
import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.catalog.models import Medicine
from apps.pharmacies.models import Membership, Pharmacy
from apps.stocks.models import StockItem
from django.utils import timezone

pytestmark = pytest.mark.django_db


def _pharmacy(name):
    return Pharmacy.objects.create(name=name, status=Pharmacy.Status.VALIDEE)


def _member(email, sub, pharmacy):
    user = User.objects.create_user(email=email, google_sub=sub)
    Membership.objects.create(user=user, pharmacy=pharmacy, role=Membership.Role.TITULAIRE,
                              status=Membership.Status.ACCEPTE)
    return user


def _login(client, email):
    client.force_login(User.objects.get(email=email),
                       backend="apps.accounts.backends.GoogleOIDCBackend")


def _stock(pharmacy, medicine, available=True):
    return StockItem.objects.create(
        pharmacy=pharmacy, medicine=medicine, available=available,
        last_confirmed_at=timezone.now(), confirmed_by=None,
    )


def test_unauthenticated_cannot_access_stock():
    assert APIClient().get(reverse("stock-list")).status_code in (401, 403)


def test_member_lists_only_his_pharmacy_stock():
    a = _pharmacy("A")
    b = _pharmacy("B")
    para = Medicine.objects.create(generic_name="Paracétamol")
    _stock(a, para)
    _stock(b, para)
    _member("a@b.bi", "a", a)
    client = APIClient()
    _login(client, "a@b.bi")
    response = client.get(reverse("stock-list"))
    assert response.status_code == 200
    assert len(response.data["data"]) == 1
    assert response.data["data"][0]["pharmacy_id"] == a.pk


def test_member_can_create_stock_for_his_pharmacy():
    a = _pharmacy("A")
    para = Medicine.objects.create(generic_name="Paracétamol")
    _member("a@b.bi", "a", a)
    client = APIClient()
    _login(client, "a@b.bi")
    response = client.post(reverse("stock-list"), {
        "medicine_id": para.pk, "available": True, "price_bif": 1500,
    }, format="json")
    assert response.status_code == 201
    assert StockItem.objects.get().pharmacy_id == a.pk


def test_member_cannot_create_stock_for_other_pharmacy_by_payload():
    a = _pharmacy("A")
    b = _pharmacy("B")
    para = Medicine.objects.create(generic_name="Paracétamol")
    _member("a@b.bi", "a", a)
    client = APIClient()
    _login(client, "a@b.bi")
    response = client.post(reverse("stock-list"), {
        "medicine_id": para.pk, "pharmacy_id": b.pk, "available": True,
    }, format="json")
    assert response.status_code == 201
    assert StockItem.objects.get().pharmacy_id == a.pk


def test_member_cannot_patch_other_pharmacy_stock():
    a = _pharmacy("A")
    b = _pharmacy("B")
    para = Medicine.objects.create(generic_name="Paracétamol")
    item_b = _stock(b, para)
    _member("a@b.bi", "a", a)
    client = APIClient()
    _login(client, "a@b.bi")
    response = client.patch(reverse("stock-detail", args=[item_b.pk]), {"available": False}, format="json")
    assert response.status_code == 404
    item_b.refresh_from_db()
    assert item_b.available is True


def test_confirm_all_updates_timestamp_and_actor():
    a = _pharmacy("A")
    para = Medicine.objects.create(generic_name="Paracétamol")
    item = _stock(a, para)
    user = _member("a@b.bi", "a", a)
    client = APIClient()
    _login(client, "a@b.bi")
    old = item.last_confirmed_at
    response = client.post(reverse("stock-confirm-all"), {}, format="json")
    assert response.status_code == 200
    item.refresh_from_db()
    assert item.last_confirmed_at > old
    assert item.confirmed_by_id == user.pk


def test_confirm_all_only_touches_active_pharmacy():
    a = _pharmacy("A")
    b = _pharmacy("B")
    para = Medicine.objects.create(generic_name="Paracétamol")
    item_a = _stock(a, para)
    item_b = _stock(b, para)
    _member("a@b.bi", "a", a)
    client = APIClient()
    _login(client, "a@b.bi")
    old_b = item_b.last_confirmed_at
    client.post(reverse("stock-confirm-all"), {}, format="json")
    item_a.refresh_from_db()
    item_b.refresh_from_db()
    assert item_a.last_confirmed_at > old_b
    assert item_b.last_confirmed_at == old_b


def test_confirm_all_writes_audit_log():
    from apps.pharmacies.models import AuditLog

    a = _pharmacy("A")
    para = Medicine.objects.create(generic_name="Paracétamol")
    _stock(a, para)
    _member("a@b.bi", "a", a)
    client = APIClient()
    _login(client, "a@b.bi")
    client.post(reverse("stock-confirm-all"), {}, format="json")
    log = AuditLog.objects.get(action="stock_confirm_all")
    assert log.actor.email == "a@b.bi"
    assert log.result == "1 lignes confirmées"


def test_patch_changes_freshness_when_availability_changes():
    a = _pharmacy("A")
    para = Medicine.objects.create(generic_name="Paracétamol")
    item = _stock(a, para)
    old = item.last_confirmed_at
    _member("a@b.bi", "a", a)
    client = APIClient()
    _login(client, "a@b.bi")
    client.patch(reverse("stock-detail", args=[item.pk]), {"available": False}, format="json")
    item.refresh_from_db()
    assert item.last_confirmed_at >= old
    assert item.confirmed_by is not None


def test_confirm_all_requires_explicit_post():
    a = _pharmacy("A")
    para = Medicine.objects.create(generic_name="Paracétamol")
    item = _stock(a, para)
    _member("a@b.bi", "a", a)
    client = APIClient()
    _login(client, "a@b.bi")
    old = item.last_confirmed_at
    client.get(reverse("stock-confirm-all"))
    item.refresh_from_db()
    assert item.last_confirmed_at == old
