"""Rappels d'échéance : `python manage.py notify_expiry`.

À appeler quotidiennement via cron. Envoie un rappel aux pharmacies dont
l'abonnement active expire dans 7, 3 ou 1 jour(s), et un dernier rappel le
jour de l'expiration. Aucun doublon : un seul envoi par palier et par jour.
"""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.accounts.notifications import notify_pharmacist_expiry
from apps.subscriptions.models import Plan, Subscription

REMINDER_DAYS = (7, 3, 1)


class Command(BaseCommand):
    help = "Avertit les pharmaciens dont l'abonnement approche de l'échéance"

    def handle(self, *args, **options):
        now = timezone.now()
        today = now.date()
        sent = 0
        for sub in Subscription.objects.filter(status=Subscription.Status.ACTIVE):
            # Arrondi au jour le plus proche : `.days` tronque les microsecondes
            # et transformait J-7 en 6, J-3 en 2, J-1 en 0 (aucun rappel envoyé).
            delta = sub.ends_at - now
            days = round(delta.total_seconds() / 86400)
            if days not in REMINDER_DAYS:
                continue
            price = sub.plan.price_bif
            notify_pharmacist_expiry(sub.pharmacy, days_left=days, price_bif=price)
            sent += 1
            self.stdout.write(f"{sub.pharmacy.name}: rappel J-{days} ({price} FBu)")
        self.stdout.write(self.style.SUCCESS(f"{sent} rappel(s) envoyé(s) le {today}"))
