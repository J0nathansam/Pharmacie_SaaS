"""RED — coordonnées GPS éditables dans le profil pharmacien, avec validation."""
import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.pharmacies.models import Membership, Pharmacy

pytestmark = pytest.mark.django_db


def _client():
    user = User.objects.create_user(email="gps@b.bi", google_sub="sub-gps")
    p = Pharmacy.objects.create(name="P GPS")
    Membership.objects.create(
        user=user, pharmacy=p,
        role=Membership.Role.TITULAIRE, status=Membership.Status.ACCEPTE,
    )
    c = APIClient()
    c.force_login(user, backend="apps.accounts.backends.GoogleOIDCBackend")
    return p, c


def test_profile_accepts_valid_gps_coordinates():
    p, c = _client()
    res = c.patch(reverse("pharmacy-me"), {
        "latitude": -3.3819, "longitude": 29.3586,
    }, format="json")
    assert res.status_code == 200
    p.refresh_from_db()
    assert float(p.latitude) == pytest.approx(-3.3819, abs=1e-4)
    assert float(p.longitude) == pytest.approx(29.3586, abs=1e-4)


def test_profile_rejects_out_of_range_gps():
    p, c = _client()
    res = c.patch(reverse("pharmacy-me"), {"latitude": 120}, format="json")
    assert res.status_code == 400


def test_search_uses_pharmacy_gps_for_distance_in_meters():
    from datetime import timedelta
    from django.utils import timezone
    from apps.stocks.models import StockItem
    from apps.catalog.models import Medicine
    from apps.subscriptions.models import Plan, Subscription

    p, _ = _client()
    p.status = Pharmacy.Status.VALIDEE
    p.latitude, p.longitude = -3.3819, 29.3586
    p.save()
    Subscription.objects.filter(pharmacy=p).delete()
    plan, _ = Plan.objects.get_or_create(code="pilote", defaults={"price_bif": 0, "duration_days": 10})
    Subscription.objects.create(
        pharmacy=p, plan=plan,
        starts_at=timezone.now(), ends_at=timezone.now() + timedelta(days=10),
    )
    m = Medicine.objects.create(generic_name="Paracétamol", dosage="500 mg")
    StockItem.objects.create(
        pharmacy=p, medicine=m, available=True,
        last_confirmed_at=timezone.now(),
    )
    res = APIClient().get(reverse("search"), {
        "medicaments": "Paracétamol", "lat": -3.3819, "lon": 29.3586,
    })
    assert res.status_code == 200
    d = res.data["data"]["results"][0]["d"]
    assert d < 0.1  # < 100 m -> affiché en mètres
