"""Bouton 'Supprimer ma pharmacie' : vérifications, suppression CASCADE, notification admin."""
import pytest
from django.core import mail
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.pharmacies.models import AuditLog, Membership, Pharmacy
from apps.stocks.models import StockItem
from apps.subscriptions.models import Plan, Subscription
from django.utils import timezone

pytestmark = pytest.mark.django_db


def _setup():
    u = User.objects.create_user(email="del@b.bi", google_sub="sub-del")
    p = Pharmacy.objects.create(name="Pharma A Supprimer", license_number="AB-777")
    Membership.objects.create(
        user=u, pharmacy=p,
        role=Membership.Role.TITULAIRE, status=Membership.Status.ACCEPTE,
    )
    Subscription.objects.filter(pharmacy=p).delete()
    plan, _ = Plan.objects.get_or_create(code="pilote", defaults={"price_bif": 0, "duration_days": 10})
    Subscription.objects.create(
        pharmacy=p, plan=plan,
        starts_at=timezone.now(), ends_at=timezone.now() + timezone.timedelta(days=10),
    )
    c = APIClient()
    c.force_login(u, backend="apps.accounts.backends.GoogleOIDCBackend")
    return u, p, c


def test_delete_requires_confirmation_and_reason():
    _, p, c = _setup()
    assert c.delete(reverse("pharmacy-delete"), {}, format="json").status_code == 400
    assert c.delete(reverse("pharmacy-delete"), {"confirm": True, "reason": "court"}, format="json").status_code == 400
    assert Pharmacy.objects.filter(pk=p.pk).exists()


def test_delete_removes_pharmacy_and_notifies_admin():
    _, p, c = _setup()
    res = c.delete(reverse("pharmacy-delete"), {
        "confirm": True, "reason": "Fermeture volontaire avant mise en production",
    }, format="json")
    assert res.status_code == 200, res.content
    assert not Pharmacy.objects.filter(pk=p.pk).exists()
    assert not Membership.objects.filter(pharmacy_id=p.pk).exists()
    assert not Subscription.objects.filter(pharmacy_id=p.pk).exists()
    assert AuditLog.objects.filter(
        action="pharmacy_deleted", object_id=str(p.pk)
    ).exists()
    assert len(mail.outbox) == 1
    assert "Pharma A Supprimer" in mail.outbox[0].subject + mail.outbox[0].body


def test_readonly_member_cannot_delete():
    u, p, c = _setup()
    Membership.objects.filter(user=u, pharmacy=p).update(role=Membership.Role.LECTURE)
    res = c.delete(reverse("pharmacy-delete"), {
        "confirm": True, "reason": "Fermeture volontaire avant mise en production",
    }, format="json")
    assert res.status_code == 403
    assert Pharmacy.objects.filter(pk=p.pk).exists()
