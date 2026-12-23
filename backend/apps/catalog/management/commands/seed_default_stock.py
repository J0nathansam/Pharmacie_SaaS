"""Ajoute la liste de médicaments par défaut aux pharmacies existantes.

Idempotent : ne touche pas aux lignes déjà présentes, ne modifie ni prix ni
disponibilité. À lancer une fois après mise à jour :
    python manage.py seed_default_stock
"""
from django.core.management.base import BaseCommand

from apps.catalog.defaults import DEFAULT_MEDICINES, ensure_default_stock
from apps.pharmacies.models import Pharmacy
from apps.stocks.models import StockItem


class Command(BaseCommand):
    help = "Ajoute la liste de médicaments par défaut à toutes les pharmacies existantes"

    def handle(self, *args, **options):
        pharmacies = Pharmacy.objects.all().order_by("pk")
        total_added = 0
        for pharmacy in pharmacies:
            before = StockItem.objects.filter(pharmacy=pharmacy).count()
            ensure_default_stock(pharmacy)
            after = StockItem.objects.filter(pharmacy=pharmacy).count()
            added = after - before
            total_added += added
            self.stdout.write(f"{pharmacy.name}: +{added} médicament(s) (total {after})")
        self.stdout.write(
            self.style.SUCCESS(
                f"{pharmacies.count()} pharmacie(s) traitée(s), "
                f"{total_added} ligne(s) ajoutée(s) sur {len(DEFAULT_MEDICINES)} par défaut."
            )
        )
