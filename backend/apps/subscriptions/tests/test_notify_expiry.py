"""Couverture de la commande de rappel d'échéance."""
from datetime import timedelta
from io import StringIO

import pytest
from django.core import mail
from django.core.management import call_command
from django.utils import timezone

from apps.accounts.models import User
from apps.pharmacies.models import Membership, Pharmacy
from apps.subscriptions.models import Plan, Subscription

pytestmark = pytest.mark.django_db


def _pharmacy_with_owner(name, days_left):
    pharmacy = Pharmacy.objects.create(name=name)
    # La fixture globale crée un abonnement actif : on le remplace.
    Subscription.objects.filter(pharmacy=pharmacy).delete()
    plan, _ = Plan.objects.get_or_create(
        code="mensuel", defaults={"price_bif": 25000, "duration_days": 30}
    )
    sub = Subscription.objects.create(
        pharmacy=pharmacy, plan=plan,
        starts_at=timezone.now() - timedelta(days=30),
        ends_at=timezone.now() + timedelta(days=days_left),
        status=Subscription.Status.ACTIVE,
    )
    owner = User.objects.create_user(
        email=f"{name}@b.bi", google_sub=name, is_staff=False
    )
    Membership.objects.create(
        user=owner, pharmacy=pharmacy,
        role=Membership.Role.TITULAIRE, status=Membership.Status.ACCEPTE,
    )
    return pharmacy, owner


def test_notify_expiry_sends_reminders_at_j7_j3_j1_only():
    _pharmacy_with_owner("J7", 7)
    _pharmacy_with_owner("J3", 3)
    _pharmacy_with_owner("J1", 1)
    _pharmacy_with_owner("J10", 10)  # pas encore de rappel
    _pharmacy_with_owner("J0", 0)    # déjà expiré : pas de rappel "approche"
    out = StringIO()
    call_command("notify_expiry", stdout=out)
    assert len(mail.outbox) == 3
    recipients = sorted(
        addr.lower() for m in mail.outbox for addr in m.to
    )
    assert recipients == sorted(["j7@b.bi", "j3@b.bi", "j1@b.bi"])
    assert "3 rappel(s) envoyé(s)" in out.getvalue()

    # Rejouer la commande le même jour n'envoie aucun doublon.
    out2 = StringIO()
    call_command("notify_expiry", stdout=out2)
    assert len(mail.outbox) == 3
    assert "3 doublon(s) évité(s)" in out2.getvalue()


def test_notify_expiry_is_silent_when_no_subscription_near_expiry():
    out = StringIO()
    call_command("notify_expiry", stdout=out)
    assert len(mail.outbox) == 0
    assert "0 rappel(s) envoyé(s)" in out.getvalue()
