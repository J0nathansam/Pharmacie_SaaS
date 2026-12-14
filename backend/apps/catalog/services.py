"""Résolution d'un terme saisi vers un médicament du catalogue."""
import difflib
import re
import unicodedata

from apps.catalog.models import Medicine


def normalize(text: str) -> str:
    """Minuscules, sans accents, espaces réduits — pour la recherche uniquement."""
    if not text:
        return ""
    decomposed = unicodedata.normalize("NFKD", str(text))
    stripped = "".join(c for c in decomposed if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", stripped).strip().lower()


def _candidates():
    """ Toutes les variantes connues, avec le médicament associé."""
    pairs = []
    for medicine in Medicine.objects.filter(is_active=True).select_related():
        pairs.append((normalize(medicine.generic_name), medicine))
        if medicine.brand_name:
            pairs.append((normalize(medicine.brand_name), medicine))
        for synonym in medicine.synonyms.all():
            pairs.append((normalize(synonym.label), medicine))
    return pairs


def resolve_medicine(query: str):
    """Résout un terme vers un médicament, en distinguant forme et dosage.

    Une correspondance exacte ou un synonyme l'emporte. À défaut, une faute
    de frappe n'est acceptée qu'avec une similarité élevée (>= 0.85) et une
    longueur suffisante, pour éviter les correspondances dangereuses.
    """
    q = normalize(query)
    if len(q) < 3:
        return None
    pairs = _candidates()

    for label, medicine in pairs:
        if label == q:
            return medicine

    # Forme / dosage explicites : ils doivent rester discriminants.
    for label, medicine in pairs:
        if q.startswith(label) and len(q) > len(label):
            rest = normalize(q[len(label):])
            expected = normalize(f"{medicine.form} {medicine.dosage}")
            if rest and expected and rest in expected:
                return medicine

    scored = [(difflib.SequenceMatcher(None, q, label).ratio(), label, medicine) for label, medicine in pairs]
    if not scored:
        return None
    best = max(scored, key=lambda item: item[0])
    if best[0] >= 0.85 and len(q) >= 5:
        return best[2]
    return None
