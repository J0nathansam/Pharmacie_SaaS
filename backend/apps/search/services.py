"""Moteur de recherche public : tri serveur et mapping compatible frontend."""
import hashlib

from django.conf import settings
from django.utils import timezone

from apps.catalog.services import resolve_medicine
from apps.search.geo import UNKNOWN_DISTANCE, distance_for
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
            "latitude": float(pharmacy.latitude) if pharmacy.latitude is not None else None,
            "longitude": float(pharmacy.longitude) if pharmacy.longitude is not None else None,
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


def search_pharmacies(query, lat=None, lon=None):
    """Recherche par nom OU par distance maximale ('500 m', '2 km').

    Pharmacies validées ET abonnement actif, triées de la plus proche à la plus
    éloignée, avec tout le stock visible pour la fiche pharmacie.
    """
    from apps.subscriptions.models import Subscription
    from apps.search.geo import UNKNOWN_DISTANCE, origin_from, parse_distance_query, sort_key

    max_km = parse_distance_query(query)
    origin = origin_from({}) if lat is None or lon is None else (lat, lon)
    qs = Subscription.objects.publicly_visible_pharmacies()

    if max_km is None:
        qs = qs.filter(name__icontains=query)
    pharmacies = list(qs)
    results = []
    for pharmacy in pharmacies:
        d = distance_for(pharmacy, *origin)
        if max_km is not None and (d >= UNKNOWN_DISTANCE or d > max_km):
            continue
        hours = [
            pharmacy.opening_hour.strftime("%H:%M") if pharmacy.opening_hour else None,
            pharmacy.closing_hour.strftime("%H:%M") if pharmacy.closing_hour else None,
        ]
        stock = {}
        for item in visible_stock_items(now=timezone.now()).filter(pharmacy=pharmacy).select_related("medicine"):
            row = [bool(item.available)]
            if pharmacy.show_prices and item.price_bif is not None:
                row.append(float(item.price_bif))
            stock[str(item.medicine_id)] = row
        results.append({
            "id": pharmacy.pk,
            "name": pharmacy.name,
            "address": pharmacy.address,
            "quarter": pharmacy.quarter,
            "latitude": float(pharmacy.latitude) if pharmacy.latitude is not None else None,
            "longitude": float(pharmacy.longitude) if pharmacy.longitude is not None else None,
            "whatsapp": pharmacy.whatsapp,
            "found": len(stock),
            "total": len(stock),
            "freshness": "ok",
            "f": True,
            "d": d if lat is not None and lon is not None else None,
            "g": pharmacy.on_duty,
            "h": hours,
            "t": pharmacy.phone,
            "s": stock,
        })
    # Proximité d'abord (la plus proche en tête), puis stabilité par id.
    results.sort(key=lambda r: (r["d"] if r["d"] is not None else UNKNOWN_DISTANCE, r["id"]))
    return results


def log_search(term):
    """Journal anonymisé : hash du terme, aucune identité ni position."""
    from apps.search.models import SearchLog

    normalized = (term or "").strip().lower()
    return SearchLog.objects.create(
        term=hashlib.sha256(normalized.encode("utf-8")).hexdigest(),
        results_count=0,
    )
