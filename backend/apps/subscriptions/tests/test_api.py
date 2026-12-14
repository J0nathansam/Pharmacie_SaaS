"""Tests API abonnements/paiements/admin (RED gates lot 5)."""
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.catalog.models import Medicine
from apps.pharmacies.models import AuditLog, Membership, Pharmacy
from apps.stocks.models import StockItem
from apps.subscriptions.models import Plan, Subscription

pytestmark = pytest.mark.django_db


def _pharmacy(name, status=Pharmacy.Status.VALIDEE):
    return Pharmacy.objects.create(name=name, status=status)


def _member(email, sub, pharmacy, role=Membership.Role.TITULAIRE, staff=False):
    user = User.objects.create_user(email=email, google_sub=sub, is_staff=staff)
    Membership.objects.create(user=user, pharmacy=pharmacy, role=role,
                              status=Membership.Status.ACCEPTE)
    return user


def _login(email):
    client = APIClient()
    client.force_login(User.objects.get(email=email),
                       backend="apps.accounts.backends.GoogleOIDCBackend")
    return client


def _plan():
    plan, _ = Plan.objects.get_or_create(
        code="pilote", defaults={"price_bif": 0, "duration_days": 60}
    )
    return plan


def _subscription(pharmacy, plan, days_left=10, status=Subscription.Status.ACTIVE):
    Subscription.objects.filter(pharmacy=pharmacy).delete()
    return Subscription.objects.create(
        pharmacy=pharmacy, plan=plan, starts_at=timezone.now() - timedelta(days=1),
        ends_at=timezone.now() + timedelta(days=days_left), status=status,
    )


def test_member_sees_his_subscription():
    a = _pharmacy("A")
    _member("a@b.bi", "a", a)
    _subscription(a, _plan())
    response = _login("a@b.bi").get(reverse("subscription-me"))
    assert response.status_code == 200
    assert response.data["data"]["pharmacy_id"] == a.pk


def test_member_declares_payment():
    a = _pharmacy("A")
    _member("a@b.bi", "a", a)
    _subscription(a, _plan())
    response = _login("a@b.bi").post(reverse("payment-list"), {
        "amount_bif": 10000, "method": "lumicash", "reference": "TX-123",
    }, format="json")
    assert response.status_code == 201
    assert "password" not in str(response.data)


def test_member_cannot_see_other_pharmacy_payments():
    a, b = _pharmacy("A"), _pharmacy("B")
    _member("a@b.bi", "a", a)
    _subscription(a, _plan())
    _subscription(b, _plan())
    response = _login("a@b.bi").get(reverse("payment-list"))
    assert response.status_code == 200
    assert all(item["pharmacy_id"] == a.pk for item in response.data["data"])


def test_ordinary_user_cannot_validate_payment():
    from apps.payments.models import Payment

    a = _pharmacy("A")
    _member("a@b.bi", "a", a)
    subscription = _subscription(a, _plan())
    payment = Payment.objects.create(
        subscription=subscription, amount_bif=10000,
        method=Payment.Method.LUMICASH, reference="TX-1",
    )
    response = _login("a@b.bi").post(reverse("payment-validate", args=[payment.pk]), {}, format="json")
    assert response.status_code == 403


def test_admin_validates_payment_generates_receipt():
    from apps.payments.models import Payment, Receipt

    a = _pharmacy("A")
    admin = User.objects.create_user(email="admin@b.bi", google_sub="admin", is_staff=True)
    subscription = _subscription(a, _plan())
    payment = Payment.objects.create(
        subscription=subscription, amount_bif=10000,
        method=Payment.Method.ESPECES, reference="R-1",
    )
    client = _login("admin@b.bi")
    assert client.post(reverse("payment-validate", args=[payment.pk]), {}, format="json").status_code == 200
    payment.refresh_from_db()
    assert payment.status == Payment.Status.VALIDATED
    assert Receipt.objects.filter(payment=payment).exists()


def test_admin_can_suspend_pharmacy_with_reason():
    a = _pharmacy("A")
    User.objects.create_user(email="admin@b.bi", google_sub="admin", is_staff=True)
    response = _login("admin@b.bi").patch(reverse("admin-pharmacy-status", args=[a.pk]), {
        "status": "suspendue",
    }, format="json")
    assert response.status_code == 400
    response = _login("admin@b.bi").patch(reverse("admin-pharmacy-status", args=[a.pk]), {
        "status": "suspendue", "reason": "Autorisation invalide",
    }, format="json")
    assert response.status_code == 200


def test_audit_log_is_read_only():
    a = _pharmacy("A")
    admin = User.objects.create_user(email="admin@b.bi", google_sub="admin", is_staff=True)
    log = AuditLog.objects.create(actor=admin, action="test", object_type="pharmacy", object_id=str(a.pk))
    client = _login("admin@b.bi")
    assert client.patch(reverse("audit-log-detail", args=[log.pk]), {"action": "modifié"}, format="json").status_code in (403, 405)
    assert client.delete(reverse("audit-log-detail", args=[log.pk])).status_code in (403, 405)


def test_public_profile_hidden_when_subscription_expired():
    from apps.pharmacies.views import PharmacyPublicView
    from django.urls import reverse as rev

    a = _pharmacy("A")
    _subscription(a, _plan(), days_left=-10, status=Subscription.Status.EXPIRED)
    response = APIClient().get(rev("pharmacy-public", args=[a.pk]))
    assert response.status_code == 404


def test_search_excludes_pharmacy_with_expired_subscription():
    a = _pharmacy("A")
    para = Medicine.objects.create(generic_name="Paracétamol")
    StockItem.objects.create(
        pharmacy=a, medicine=para, available=True,
        last_confirmed_at=timezone.now(), confirmed_by=None,
    )
    _subscription(a, _plan(), days_left=-10, status=Subscription.Status.EXPIRED)
    response = APIClient().get(reverse("search"), {"medicaments": "Paracétamol"})
    assert response.data["data"]["results"] == []
