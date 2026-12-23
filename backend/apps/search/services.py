"""Moteur de recherche public : tri serveur et mapping compatible frontend."""
import hashlib

from django.conf import settings
from django.utils import timezone

from apps.catalog.services import resolve_medicine
from apps.pharmacies.models import Pharmacy
from apps.stocks.services import age_days, stock_status, visible_stock_items


def search_medicines(terms, now=None, lat=None, lon=None):
    """Recherche multi-médicaments : pharmacies validées au stock frais.

    Tri serveur : nb trouvés → fraîcheur → distance → id. La distance est
    calculée depuis `lat/lon` si fournis, sinon depuis le centre configuré.
    """
    now = now or timezone.now()
    origin = (lat, lon) if lat is not None and lon is not None else None
    from apps.search.geo import distance_for, origin_from, sort_key

    origin = origin or origin_from({})
    from apps.catalog.query import parse_medicine_query
    from apps.catalog.services import normalize

    ambiguous = []
    resolved = []
    constraints = []
    for term in terms:
        parsed = parse_medicine_query(term)
        medicine = (
            resolve_medicine(parsed["name"])
            or resolve_medicine(term)
        )
        if medicine is None and term.strip():
            ambiguous.append(term.strip())
        elif medicine is not None:
            resolved.append(medicine)
            constraints.append(parsed)
    medicines = resolved
    if not medicines:
        empty = _wrap([], ambiguous)
        return empty
    ids = [m.pk for m in medicines]
    # Contraintes de dosage et de prix : indexées par medicine_id.
    by_med = {}
    for med, parsed in zip(medicines, constraints):
        by_med[med.pk] = parsed
    from apps.subscriptions.models import Subscription

    publishable = set(Subscription.objects.publicly_visible_pharmacies().values_list("id", flat=True))
    items = visible_stock_items(now=now).filter(
        medicine_id__in=ids, pharmacy_id__in=publishable
    ).select_related("pharmacy", "medicine")

    grouped = {}
    for item in items:
        if item.pharmacy.status != Pharmacy.Status.VALIDEE:
            continue
        entry = grouped.setdefault(
            item.pharmacy_id,
            {"pharmacy": item.pharmacy, "items": [], "found_ids": set()},
        )
        parsed = by_med.get(item.medicine_id, {})
        if parsed.get("dosage") and normalize(item.medicine.dosage) != normalize(parsed["dosage"]):
            continue
        if parsed.get("price") is not None:
            if item.price_bif is None or float(item.price_bif) > parsed["price"]:
                continue
        entry["items"].append(item)
        entry["found_ids"].add(item.medicine_id)

    # Fiche pharmacie : afficher TOUT le stock de la pharmacie (pas seulement
    # les médicaments recherchés), avec dosage et prix si autorisé.
    all_stock = visible_stock_items(now=now).filter(
        pharmacy_id__in=[e["pharmacy"].pk for e in grouped.values()]
    ).select_related("pharmacy", "medicine")

    results = []
    for entry in grouped.values():
        if not entry["items"]:
            continue
        pharmacy = entry["pharmacy"]
        found = len(entry["found_ids"])
        ages = [age_days(item, now) for item in entry["items"]]
        freshness = "ok" if all(stock_status(a) == "ok" for a in ages) else "check"
        stock = {}
        for item in all_stock:
            if item.pharmacy_id != pharmacy.pk:
                continue
            row = [bool(item.available)]
            if pharmacy.show_prices and item.price_bif is not None:
                row.append(float(item.price_bif))
            stock[str(item.medicine_id)] = row
        results.append({
            "id": pharmacy.pk,
            "name": pharmacy.name,
            "address": pharmacy.address,
            "quarter": pharmacy.quarter,
            "whatsapp": pharmacy.whatsapp,
            "found": found,
            "total": len(medicines),
            "freshness": freshness,
            "f": freshness == "ok",
            "d": distance_for(pharmacy, *origin),
            "g": pharmacy.on_duty,
            "h": [
                pharmacy.opening_hour.strftime("%H:%M") if pharmacy.opening_hour else None,
                pharmacy.closing_hour.strftime("%H:%M") if pharmacy.closing_hour else None,
            ],
            "t": pharmacy.phone,
            "s": stock,
        })

    results.sort(key=sort_key)
    return _wrap(results, ambiguous)


class SearchResults(list):
    """Liste de résultats portant les termes ambigus (rétro-compatible)."""


def _wrap(results, ambiguous):
    wrapped = SearchResults(results)
    wrapped.ambiguous = ambiguous
    return wrapped


def search_pharmacies(query):
    """Recherche d'une pharmacie par nom (validée ET abonnement actif)."""
    from apps.subscriptions.models import Subscription

    return list(
        Subscription.objects.publicly_visible_pharmacies()
        .filter(name__icontains=query)
        .order_by("pk")
        .values("id", "name", "address", "quarter", "phone", "whatsapp")
    )


def log_search(term):
    """Journal anonymisé : hash du terme, aucune identité ni position."""
    from apps.search.models import SearchLog

    normalized = (term or "").strip().lower()
    return SearchLog.objects.create(
        term=hashlib.sha256(normalized.encode("utf-8")).hexdigest(),
        results_count=0,
    )
