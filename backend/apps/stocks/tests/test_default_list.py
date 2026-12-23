"""RED gates — liste par défaut, ajout avec dosage, suppression d'une ligne de stock."""
import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.catalog.models import Medicine
from apps.pharmacies.models import Membership, Pharmacy
from apps.stocks.models import StockItem

pytestmark = pytest.mark.django_db


def _pharmacien(email="ph@b.bi"):
    user = User.objects.create_user(email=email, google_sub=email)
    p = Pharmacy.objects.create(name="Pharma " + email, status=Pharmacy.Status.VALIDEE)
    Membership.objects.create(
        user=user, pharmacy=p,
        role=Membership.Role.TITULAIRE, status=Membership.Status.ACCEPTE,
    )
    c = APIClient()
    c.force_login(user, backend="apps.accounts.backends.GoogleOIDCBackend")
    return user, p, c


def test_default_medicines_are_added_at_registration_for_every_pharmacy():
    """La liste par défaut est identique pour deux pharmacies à l'inscription."""
    from apps.catalog.defaults import DEFAULT_MEDICINES

    _, p1, c1 = _pharmacien("p1@b.bi")
    _, p2, c2 = _pharmacien("p2@b.bi")
    # Les pharmacies créées directement en test n'ont pas encore de stock :
    # on appelle le même service que l'inscription.
    from apps.catalog.defaults import ensure_default_stock

    ensure_default_stock(p1)
    ensure_default_stock(p2)
    names1 = set(StockItem.objects.filter(pharmacy=p1).values_list("medicine__generic_name", flat=True))
    names2 = set(StockItem.objects.filter(pharmacy=p2).values_list("medicine__generic_name", flat=True))
    assert names1 == names2
    assert len(names1) == len(DEFAULT_MEDICINES)
    assert Medicine.objects.filter(generic_name="Paracétamol", dosage="500 mg").exists()
    assert Medicine.objects.filter(generic_name="Amoxicilline", dosage="500 mg").exists()
    # Idempotent : un second appel ne duplique rien.
    ensure_default_stock(p1)
    assert StockItem.objects.filter(pharmacy=p1).count() == len(DEFAULT_MEDICINES)


def test_pharmacian_can_delete_their_stock_line():
    _, p, c = _pharmacien()
    m = Medicine.objects.create(generic_name="Test Suppr", dosage="250 mg")
    item = StockItem.objects.create(
        pharmacy=p, medicine=m, available=True,
        last_confirmed_at=__import__("django.utils", fromlist=["timezone"]).timezone.now(),
    )
    res = c.delete(reverse("stock-detail", args=[item.pk]))
    assert res.status_code == 200
    assert not StockItem.objects.filter(pk=item.pk).exists()


def test_pharmacian_cannot_delete_other_pharmacy_stock_line():
    _, p, c = _pharmacien()
    other = Pharmacy.objects.create(name="Autre")
    m = Medicine.objects.create(generic_name="Test Autre")
    item = StockItem.objects.create(
        pharmacy=other, medicine=m, available=True,
        last_confirmed_at=__import__("django.utils", fromlist=["timezone"]).timezone.now(),
    )
    res = c.delete(reverse("stock-detail", args=[item.pk]))
    assert res.status_code == 404
    assert StockItem.objects.filter(pk=item.pk).exists()


def test_add_new_medicine_with_dosage_from_search():
    _, p, c = _pharmacien()
    res = c.post(reverse("stock-list"), {
        "new_medicine_name": "Ibuprofène", "new_dosage": "400 mg",
        "available": True, "price_bif": 1500,
    }, format="json")
    assert res.status_code == 201, res.content
    item = StockItem.objects.get(pharmacy=p, medicine__generic_name="Ibuprofène")
    assert item.medicine.dosage == "400 mg"
    assert float(item.price_bif) == 1500
