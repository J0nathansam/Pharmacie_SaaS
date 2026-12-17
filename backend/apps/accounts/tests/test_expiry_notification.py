"""RED gate — rappel d'échéance envoyé au pharmacien."""
import pytest
from django.core import mail

from apps.accounts.models import User
from apps.accounts.notifications import notify_pharmacist_expiry
from apps.pharmacies.models import Membership, Pharmacy

pytestmark = pytest.mark.django_db


def test_expiry_notification_reaches_pharmacist_with_days_and_price():
    pharmacy = Pharmacy.objects.create(name="Pharma Test")
    owner = User.objects.create_user(
        email="owner@b.bi", google_sub="owner", is_staff=False
    )
    Membership.objects.create(
        user=owner, pharmacy=pharmacy,
        role=Membership.Role.TITULAIRE, status=Membership.Status.ACCEPTE,
    )
    notify_pharmacist_expiry(pharmacy, days_left=3, price_bif=25000)
    assert len(mail.outbox) == 1
    body = mail.outbox[0].body
    assert "3" in body
    assert "25000" in body or "25 000" in body
    assert owner.email in mail.outbox[0].to
