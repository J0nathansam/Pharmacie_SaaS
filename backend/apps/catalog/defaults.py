"""Liste de médicaments par défaut, identique pour chaque nouvelle pharmacie.

Appelé à l'inscription : idempotent, n'écrase jamais les personnalisations
du pharmacien (nom, dosage, prix, disponibilité).
"""
from django.utils import timezone

from apps.catalog.models import Medicine
from apps.stocks.models import StockItem

DEFAULT_MEDICINES = [
    ("Paracétamol", "Comprimé", "500 mg"),
    ("Amoxicilline", "Gélule", "500 mg"),
    ("Ibuprofène", "Comprimé", "400 mg"),
    ("Métformine", "Comprimé", "500 mg"),
    ("Amlodipine", "Comprimé", "5 mg"),
    ("Artéméther-Luméfantrine", "Comprimé", "20/120 mg"),
    ("Ciprofloxacine", "Comprimé", "500 mg"),
    ("Oméprazole", "Gélule", "20 mg"),
    ("Ceftriaxone", "Injectable", "1 g"),
    ("Sérum physiologique", "Solution", "100 ml"),
]


def ensure_default_stock(pharmacy, user=None):
    """Ajoute la liste par défaut au stock d'une pharmacie, sans doublons."""
    now = timezone.now()
    for name, form, dosage in DEFAULT_MEDICINES:
        medicine, _ = Medicine.objects.get_or_create(
            generic_name=name, form=form, dosage=dosage,
            defaults={"is_active": True},
        )
        StockItem.objects.get_or_create(
            pharmacy=pharmacy, medicine=medicine,
            defaults={
                "available": True, "price_bif": None,
                "last_confirmed_at": now, "confirmed_by": user,
            },
        )
