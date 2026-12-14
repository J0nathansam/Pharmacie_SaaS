"""Moteur de recherche public : tri serveur et mapping compatible frontend."""
import hashlib

from django.conf import settings
from django.utils import timezone

from apps.catalog.services import resolve_medicine
from apps.pharmacies.models import Pharmacy
from apps.stocks.services import age_days, stock_status, visible_stock_items


def search_medicines(terms, now=None, lat=None, lon=None):
    """Recherche multi-médicaments : seules les pharmacies validées et au stock frais.

    Le tri applique : nb trouvés → fraîcheur → distance → id (départage stable).
    La distance est omise tant qu'aucune position n'est fournie (D3).
    """
    now = now or timezone.now()
    medicines = [resolve_medicine(term) for term in terms]
    medicines = [m for m in medicines if m is not None]
    if not medicines:
        return []
    ids = [m.pk for m in medicines]
    items = visible_stock_items(now=now).filter(medicine_id__in=ids).select_related(
        "pharmacy", "medicine"
    )

    grouped = {}
    for item in items:
        if item.pharmacy.status != Pharmacy.Status.VALIDEE:
            continue
        entry = grouped.setdefault(
            item.pharmacy_id,
            {"pharmacy": item.pharmacy, "items": [], "found_ids": set()},
        )
        entry["items"].append(item)
        entry["found_ids"].add(item.medicine_id)

    results = []
    for entry in grouped.values():
        pharmacy = entry["pharmacy"]
        found = len(entry["found_ids"])
        ages = [age_days(item, now) for item in entry["items"]]
        freshness = "ok" if all(stock_status(a) == "ok" for a in ages) else "check"
        stock = {}
        for item in entry["items"]:
            row = [bool(item.available)]
            if pharmacy.show_prices and item.price_bif is not None:
                row.append(float(item.price_bif))
            stock[str(item.medicine_id)] = row
        results.append({
            "id": pharmacy.pk,
            "name": pharmacy.name,
            "address": pharmacy.address,
            "found": found,
            "total": len(medicines),
            "freshness": freshness,
            "f": freshness == "ok",
            "d": None,
            "g": pharmacy.on_duty,
            "h": [
                pharmacy.opening_hour.hour if pharmacy.opening_hour else None,
                pharmacy.closing_hour.hour if pharmacy.closing_hour else None,
            ],
            "t": pharmacy.phone,
            "s": stock,
        })

    # nb trouvés (desc) → fraîcheur (desc) → distance (asc, absente ici) → id (asc)
    results.sort(
        key=lambda r: (-r["found"], 0 if r["f"] else 1, r["d"] if r["d"] is not None else 0, r["id"])
    )
    return results


def search_pharmacies(query):
    """Recherche d'une pharmacie par nom (parmi les établissements validés)."""
    return list(
        Pharmacy.objects.publicly_visible()
        .filter(name__icontains=query)
        .order_by("pk")
        .values("id", "name", "address", "phone", "whatsapp")
    )


def log_search(term):
    """Journal anonymisé : hash du terme, aucune identité ni position."""
    from apps.search.models import SearchLog

    normalized = (term or "").strip().lower()
    return SearchLog.objects.create(
        term=hashlib.sha256(normalized.encode("utf-8")).hexdigest(),
        results_count=0,
    )
