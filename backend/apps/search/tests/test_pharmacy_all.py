"""RED — mode pharmacie sans saisie = toutes les pharmacies, horaires conservés."""
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.pharmacies.models import Pharmacy
from apps.subscriptions.models import Plan, Subscription

pytestmark = pytest.mark.django_db


def _p(name):
    p = Pharmacy.objects.create(
        name=name, status=Pharmacy.Status.VALIDEE,
        opening_hour=__import__("datetime").time(8, 30),
        closing_hour=__import__("datetime").time(19, 45),
    )
    Subscription.objects.filter(pharmacy=p).delete()
    plan, _ = Plan.objects.get_or_create(code="pilote", defaults={"price_bif": 0, "duration_days": 10})
    Subscription.objects.create(
        pharmacy=p, plan=plan,
        starts_at=timezone.now(), ends_at=timezone.now() + timedelta(days=10),
    )
    return p


def test_pharmacy_mode_with_empty_query_lists_all_pharmacies_with_hours():
    _p("Pharmacie A")
    _p("Pharmacie B")
    res = APIClient().get(reverse("search"), {"pharmacie": ""})
    assert res.status_code == 200
    assert len(res.data["data"]["results"]) == 2
    assert res.data["data"]["results"][0]["h"] == ["08:30", "19:45"]
