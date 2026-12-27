"""Calcul de distance (D3) — origine de confiance, position optionnelle, sentinelle."""
import math
from decimal import InvalidOperation

from django.conf import settings

UNKNOWN_DISTANCE = getattr(settings, "SEARCH_UNKNOWN_DISTANCE_KM", 999.0)
MIN_DISTANCE = 0.001  # 1 m minimum (jamais de plancher à 50 m)


def haversine(lat1, lon1, lat2, lon2):
    """Distance en km entre deux points WGS84, précise au mètre (3 décimales)."""
    radius = 6371.0088
    phi1, phi2 = math.radians(float(lat1)), math.radians(float(lat2))
    dphi = phi2 - phi1
    dlambda = math.radians(float(lon2) - float(lon1))
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return round(2 * radius * math.asin(math.sqrt(a)), 3)


def coords(pharmacy):
    """Coordonnées valides, ou None (absentes, sentinelle 0/0, hors bornes)."""
    try:
        lat, lon = float(pharmacy.latitude), float(pharmacy.longitude)
    except (TypeError, ValueError, InvalidOperation):
        return None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180) or (lat == 0 and lon == 0):
        return None
    return lat, lon


def distance_for(pharmacy, origin_lat, origin_lon):
    """Distance depuis l'origine ; sentinelle si coordonnées inconnues."""
    point = coords(pharmacy)
    if point is None:
        return UNKNOWN_DISTANCE
    return max(MIN_DISTANCE, haversine(origin_lat, origin_lon, *point))


def origin_from(params):
    """Position fournie par le patient si valide, sinon centre configuré."""
    try:
        lat, lon = float(params.get("lat")), float(params.get("lon"))
        if -90 <= lat <= 90 and -180 <= lon <= 180:
            return lat, lon
    except (TypeError, ValueError):
        pass
    return (
        getattr(settings, "SEARCH_DISTANCE_ORIGIN_LAT", -3.3822),
        getattr(settings, "SEARCH_DISTANCE_ORIGIN_LON", 29.3586),
    )


def parse_distance_query(text):
    """Reconnaît une distance maximale ('500 m', '2 km', '1,5 km') -> km, sinon None."""
    import re
    from apps.catalog.services import normalize

    s = normalize(text)
    m = re.fullmatch(r"(\d{1,3}(?:[\s\u202f]\d{3})+|\d+(?:[.,]\d+)?)\s*(km|kilometers?|kilometres?|m|meters?|metres?)\b", s)
    if not m:
        return None
    raw = m.group(1)
    value = float(raw.replace(" ", "").replace("\u202f", "").replace(",", "."))
    km = value if m.group(2).startswith("km") else value / 1000
    if km <= 0 or km > 100:
        return None
    return km


def sort_key(result):
    """nb trouvés → fraîcheur → distance (inconnus en fin) → id."""
    d = result.get("d")
    d = UNKNOWN_DISTANCE if d is None else d
    bucket = 0 if d < UNKNOWN_DISTANCE else 1
    return (-result["found"], 0 if result["f"] else 1, bucket, d, result["id"])
