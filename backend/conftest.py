"""Fixtures globales : toute pharmacie créée en test reçoit un abonnement actif.

Le lot 5 exige un abonnement actif pour apparaître dans la recherche publique.
Les tests des lots précédents créent des pharmacies sans abonnement : ce signal
maintient leur intention (« pharmacie visible ») sans toucher à chaque test.
"""
from datetime import timedelta

import pytest
from django.db.models.signals import post_save
from django.utils import timezone

from apps.pharmacies.models import Pharmacy


@pytest.fixture(autouse=True)
def clear_throttle_cache():
    """Isolation des compteurs de throttle entre tests."""
    from django.core.cache import cache

    cache.clear()
    yield
    cache.clear()


@pytest.fixture(autouse=True)
def auto_active_subscription():
    from apps.subscriptions.models import Plan, Subscription

    def handler(sender, instance, created, **kwargs):
        if created and not Subscription.objects.filter(pharmacy=instance).exists():
            plan, _ = Plan.objects.get_or_create(
                code="test-actif", defaults={"price_bif": 0, "duration_days": 60}
            )
            Subscription.objects.create(
                pharmacy=instance, plan=plan,
                starts_at=timezone.now() - timedelta(days=1),
                ends_at=timezone.now() + timedelta(days=60),
                status=Subscription.Status.ACTIVE,
            )

    post_save.connect(handler, sender=Pharmacy, weak=False)
    yield
    post_save.disconnect(handler, sender=Pharmacy)
