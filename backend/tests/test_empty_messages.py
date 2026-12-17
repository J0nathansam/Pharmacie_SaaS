"""Messages explicites quand les listes admin sont vides + liaison médicament↔pharmacie."""
import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.catalog.models import Medicine
from apps.pharmacies.models import Pharmacy
from apps.stocks.models import StockItem
from apps.subscriptions.models import Plan, Subscription

pytestmark = pytest.mark.django_db


def _admin():
    u = User.objects.create_user(email="admin@b.bi", google_sub="admin", is_staff=True)
    c = APIClient()
    c.force_login(u, backend="apps.accounts.backends.GoogleOIDCBackend")
    return c


def test_html_pages_show_explicit_empty_message():
    from django.test import Client

    admin = User.objects.create_user(email="a@b.bi", google_sub="a", is_staff=True)
    c = Client()
    c.force_login(admin, backend="apps.accounts.backends.GoogleOIDCBackend")
    r1 = c.get(reverse("frontend-admin-pharmacies"))
    assert r1.status_code == 200
    assert "Aucun pharmacien" in r1.content.decode()
    r2 = c.get(reverse("frontend-admin-audit"))
    assert r2.status_code == 200
    assert "Aucune opération enregistrée pour le moment." in r2.content.decode()


def test_html_pages_require_staff():
    from django.test import Client

    c = Client()
    assert c.get(reverse("frontend-admin-pharmacies")).status_code == 401
    u = User.objects.create_user(email="p@b.bi", google_sub="p")
    c.force_login(u, backend="apps.accounts.backends.GoogleOIDCBackend")
    assert c.get(reverse("frontend-admin-audit")).status_code == 403


def test_ok_accepts_optional_message():
    from apps.accounts.views import ok

    response = ok([], message="Aucun pharmacien enregistré.")
    assert response["data"] == []
    assert response["meta"]["message"] == "Aucun pharmacien enregistré."


def test_admin_pharmacies_empty_has_message():
    response = _admin().get(reverse("admin-pharmacies"))
    assert response.status_code == 200
    assert response.data["data"] == []
    assert "pharmacien" in response.data["meta"]["message"].lower()


def test_admin_audit_empty_has_message():
    response = _admin().get(reverse("audit-log-list"))
    assert response.status_code == 200
    assert response.data["data"] == []
    assert "opération" in response.data["meta"]["message"].lower()


def test_medicine_without_stock_gives_no_result():
    Medicine.objects.create(generic_name="Paracétamol")
    response = APIClient().get(reverse("search"), {"medicaments": "Paracétamol"})
    assert response.data["data"]["results"] == []


def test_medicine_with_valid_pharmacy_stock_gives_result():
    para = Medicine.objects.create(generic_name="Paracétamol")
    p = Pharmacy.objects.create(name="Pharmacie A", status=Pharmacy.Status.VALIDEE)
    plan, _ = Plan.objects.get_or_create(code="pilote", defaults={"price_bif": 0, "duration_days": 60})
    Subscription.objects.filter(pharmacy=p).delete()
    Subscription.objects.create(
        pharmacy=p, plan=plan, starts_at=timezone.now(),
        ends_at=timezone.now() + timezone.timedelta(days=30),
        status=Subscription.Status.ACTIVE,
    )
    StockItem.objects.create(
        pharmacy=p, medicine=para, available=True,
        last_confirmed_at=timezone.now(), confirmed_by=None,
    )
    response = APIClient().get(reverse("search"), {"medicaments": "Paracétamol"})
    assert any(r["id"] == p.pk for r in response.data["data"]["results"])


def test_medicine_with_unvalidated_pharmacy_gives_no_result():
    para = Medicine.objects.create(generic_name="Paracétamol")
    p = Pharmacy.objects.create(name="Brouillon", status=Pharmacy.Status.BROUILLON)
    StockItem.objects.create(
        pharmacy=p, medicine=para, available=True,
        last_confirmed_at=timezone.now(), confirmed_by=None,
    )
    response = APIClient().get(reverse("search"), {"medicaments": "Paracétamol"})
    assert response.data["data"]["results"] == []
