"""Règles de fraîcheur des stocks (§4.1 du cahier)."""
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from apps.stocks.models import StockItem


def age_days(item, now=None):
    """Âge en jours depuis la dernière confirmation (jamais la création)."""
    now = now or timezone.now()
    return (now - item.last_confirmed_at).total_seconds() / 86400


def stock_status(age, recent=None, stale=None):
    """Retourne 'ok' (récent), 'check' (à confirmer) ou 'none' (périmé)."""
    recent = settings.FRESHNESS_RECENT_DAYS if recent is None else recent
    stale = settings.FRESHNESS_STALE_DAYS if stale is None else stale
    if age <= recent:
        return "ok"
    if age <= stale:
        return "check"
    return "none"


def visible_stock_items(queryset=None, now=None):
    """Stocks disponibles et dont la confirmation reste valide."""
    now = now or timezone.now()
    queryset = queryset if queryset is not None else StockItem.objects.all()
    recent_days = settings.FRESHNESS_RECENT_DAYS
    stale_days = settings.FRESHNESS_STALE_DAYS
    return queryset.filter(
        available=True,
        last_confirmed_at__gte=now - timedelta(days=stale_days),
    )


def warnings_for(pharmacy, now=None):
    """Stocks devenus périmés pour une pharmacie (avertissement à afficher)."""
    now = now or timezone.now()
    stale_before = now - timedelta(days=settings.FRESHNESS_STALE_DAYS)
    return list(
        StockItem.objects.filter(pharmacy=pharmacy, last_confirmed_at__lt=stale_before).values_list(
            "medicine__generic_name", flat=True
        )
    )
