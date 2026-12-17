"""Rappels d'échéance : `python manage.py notify_expiry`.

À appeler quotidiennement via cron. Envoie un rappel aux pharmacies dont
l'abonnement expire dans 7, 3 ou 1 jour(s). `ExpiryReminder` garantit un seul
envoi par palier et par jour, même si la commande est rejouée.
"""
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.notifications import notify_pharmacist_expiry
from apps.subscriptions.models import ExpiryReminder, Plan, Subscription

REMINDER_DAYS = (7, 3, 1)


class Command(BaseCommand):
    help = "Avertit les pharmaciens dont l'abonnement approche de l'échéance"

    def handle(self, *args, **options):
        now = timezone.now()
        today = now.date()
        sent = skipped = 0
        # Le prix annoncé est le tarif de renouvellement courant, pas celui du
        # plan (souvent 'pilote' à 0 BIF) de l'abonnement arrivé à échéance.
        current_price = Plan.objects.filter(code="mensuel", is_active=True).first()
        price_bif = current_price.price_bif if current_price else 0
        for sub in Subscription.objects.filter(status=Subscription.Status.ACTIVE):
            # round() évite la troncature de `.days` (J-7 → 6, J-3 → 2, J-1 → 0).
            days = round((sub.ends_at - now).total_seconds() / 86400)
            if days not in REMINDER_DAYS:
                continue
            created = False
            with transaction.atomic():
                _, created = ExpiryReminder.objects.get_or_create(
                    subscription=sub, tier=days, sent_date=today,
                )
            if not created:
                skipped += 1
                continue
            notify_pharmacist_expiry(
                sub.pharmacy, days_left=days, price_bif=price_bif,
                grace_days=sub.grace_days,
            )
            sent += 1
            self.stdout.write(
                f"{sub.pharmacy.name}: rappel J-{days} ({price_bif:,.0f} FBu)".replace(",", " ")
            )
        self.stdout.write(
            self.style.SUCCESS(
                f"{sent} rappel(s) envoyé(s), {skipped} doublon(s) évité(s) le {today}"
            )
        )
