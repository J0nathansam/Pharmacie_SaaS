"""Tests des notifications admin et de la visibilité après validation."""
import pytest
from django.urls import reverse
from rest_framework.test import APIClient
from unittest.mock import patch

from apps.accounts.models import User
from apps.catalog.models import Medicine
from apps.payments.models import Payment
from apps.pharmacies.models import Pharmacy
from apps.stocks.models import StockItem
from apps.subscriptions.models import Plan, Subscription
from django.utils import timezone

pytestmark = pytest.mark.django_db


def _pharmacy(status=Pharmacy.Status.BROUILLON):
    return Pharmacy.objects.create(name="Pharmacie Test", status=status)


def test_ok_preserves_empty_lists():
    from apps.accounts.views import ok

    assert ok([]) == {"success": True, "data": [], "error": None, "meta": {}}
    assert ok({})["data"] == {}
    assert ok(None)["data"] == {}


def test_admin_email_setting_has_default():
    from django.conf import settings

    assert settings.ADMIN_NOTIFICATION_EMAIL
    assert "@" in settings.ADMIN_NOTIFICATION_EMAIL


def test_notification_service_exists():
    from apps.accounts import notifications

    for name in ("notify_admin_new_pharmacy", "notify_admin_new_payment",
                 "notify_pharmacist_validated"):
        assert callable(getattr(notifications, name))


def test_new_pharmacy_notifies_admin():
    from apps.accounts.notifications import notify_admin_new_pharmacy
    from django.core.mail import send_mail

    from django.conf import settings

    with patch("apps.accounts.notifications.send_mail") as mail:
        notify_admin_new_pharmacy(_pharmacy())
    assert mail.called
    assert mail.call_args.kwargs["recipient_list"] == [settings.ADMIN_NOTIFICATION_EMAIL]


def test_new_payment_notifies_admin():
    from apps.accounts.notifications import notify_admin_new_payment
    from django.core.mail import send_mail

    p = _pharmacy()
    plan, _ = Plan.objects.get_or_create(code="pilote", defaults={"price_bif": 0, "duration_days": 60})
    Subscription.objects.filter(pharmacy=p).delete()
    sub = Subscription.objects.create(
        pharmacy=p, plan=plan, starts_at=timezone.now(),
        ends_at=timezone.now() + timezone.timedelta(days=30),
    )
    payment = Payment.objects.create(
        subscription=sub, amount_bif=10000, method=Payment.Method.LUMICASH, reference="TX-9"
    )
    with patch("apps.accounts.notifications.send_mail") as mail:
        notify_admin_new_payment(payment)
    assert mail.called
    assert "TX-9" in str(mail.call_args)


def test_unvalidated_pharmacy_is_invisible_in_search():
    para = Medicine.objects.create(generic_name="Paracétamol")
    p = _pharmacy(Pharmacy.Status.BROUILLON)
    StockItem.objects.create(pharmacy=p, medicine=para, available=True,
                             last_confirmed_at=timezone.now(), confirmed_by=None)
    response = APIClient().get(reverse("search"), {"medicaments": "Paracétamol"})
    assert response.data["data"]["results"] == []


def test_validated_pharmacy_becomes_visible():
    para = Medicine.objects.create(generic_name="Paracétamol")
    p = _pharmacy(Pharmacy.Status.VALIDEE)
    plan, _ = Plan.objects.get_or_create(code="pilote", defaults={"price_bif": 0, "duration_days": 60})
    Subscription.objects.filter(pharmacy=p).delete()
    Subscription.objects.create(
        pharmacy=p, plan=plan, starts_at=timezone.now(),
        ends_at=timezone.now() + timezone.timedelta(days=30),
        status=Subscription.Status.ACTIVE,
    )
    StockItem.objects.create(pharmacy=p, medicine=para, available=True,
                             last_confirmed_at=timezone.now(), confirmed_by=None)
    response = APIClient().get(reverse("search"), {"medicaments": "Paracétamol"})
    assert any(r["id"] == p.pk for r in response.data["data"]["results"])
