"""La fiche pharmacie renvoie tout son stock, dosage et prix."""
import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.catalog.models import Medicine
from apps.pharmacies.models import Pharmacy
from apps.stocks.models import StockItem
from apps.subscriptions.models import Plan, Subscription

pytestmark = pytest.mark.django_db


def test_search_returns_all_pharmacy_stock_not_only_queried_medicine():
    para = Medicine.objects.create(generic_name="Paracétamol", dosage="500 mg")
    amox = Medicine.objects.create(generic_name="Amoxicilline", dosage="1 g")
    p = Pharmacy.objects.create(
        name="P Complete", status=Pharmacy.Status.VALIDEE, show_prices=True
    )
    Subscription.objects.filter(pharmacy=p).delete()
    plan, _ = Plan.objects.get_or_create(code="pilote", defaults={"price_bif": 0, "duration_days": 10})
    Subscription.objects.create(
        pharmacy=p, plan=plan,
        starts_at=timezone.now(), ends_at=timezone.now() + timezone.timedelta(days=10),
    )
    for med, price, avail in ((para, 1500, True), (amox, 4000, True)):
        StockItem.objects.create(
            pharmacy=p, medicine=med, available=avail, price_bif=price,
            last_confirmed_at=timezone.now(),
        )
    res = APIClient().get(reverse("search"), {"medicaments": "Paracétamol"})
    assert res.status_code == 200
    r = res.data["data"]["results"][0]
    assert r["found"] == 1
    assert len(r["s"]) == 2  # les 2 médicaments de la pharmacie
    assert r["s"][str(para.pk)] == [True, 1500.0]
    assert r["s"][str(amox.pk)] == [True, 4000.0]
