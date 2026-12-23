"""Le dosage est exposé dans le catalogue (recherche patient) et le stock pharmacien."""
import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.catalog.models import Medicine
from apps.pharmacies.models import Membership, Pharmacy
from apps.stocks.models import StockItem
from django.utils import timezone

pytestmark = pytest.mark.django_db


def test_catalog_exposes_dosage_for_patient_search():
    Medicine.objects.create(generic_name="Paracétamol", dosage="500 mg", form="Comprimé")
    data = APIClient().get(reverse("medicine-list")).data["data"]
    item = next(x for x in data if x["name"] == "Paracétamol")
    assert item["dosage"] == "500 mg"


def test_stock_api_exposes_name_and_dosage_and_allows_dosage_update():
    user = User.objects.create_user(email="s@b.bi", google_sub="sub-s")
    p = Pharmacy.objects.create(name="P")
    Membership.objects.create(
        user=user, pharmacy=p,
        role=Membership.Role.TITULAIRE, status=Membership.Status.ACCEPTE,
    )
    m = Medicine.objects.create(generic_name="Ibuprofène", dosage="400 mg")
    item = StockItem.objects.create(
        pharmacy=p, medicine=m, available=True,
        last_confirmed_at=timezone.now(),
    )
    c = APIClient()
    c.force_login(user, backend="apps.accounts.backends.GoogleOIDCBackend")
    res = c.get(reverse("stock-list"))
    assert res.data["data"][0]["medicine_name"] == "Ibuprofène"
    assert res.data["data"][0]["dosage"] == "400 mg"

    res2 = c.patch(reverse("stock-detail", args=[item.pk]), {"dosage": "200 mg"}, format="json")
    assert res2.status_code == 200
    m.refresh_from_db()
    assert m.dosage == "200 mg"


def test_espace_and_interface_templates_have_expected_controls(client):
    html = client.get(reverse("frontend-espace")).content.decode()
    assert 'id="addm"' in html and 'id="nm"' in html and 'id="nd"' in html
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    espace_js = (root / "static/js/espace.js").read_text(encoding="utf-8")
    assert 't("dosage")' in espace_js
    search_js = (root / "static/js/interface.js").read_text(encoding="utf-8")
    assert 'm.dosage?" "+m.dosage:""' in search_js
