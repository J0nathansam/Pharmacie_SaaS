"""Résolution d'un terme saisi vers un médicament du catalogue (D4)."""
import difflib
import re
import unicodedata

from apps.catalog.models import Medicine

THRESHOLD = 0.90
MIN_LEN = 6
MARGIN = 0.15


def normalize(text: str) -> str:
    """Minuscules, sans accents, espaces réduits — pour la recherche uniquement."""
    if not text:
        return ""
    decomposed = unicodedata.normalize("NFKD", str(text))
    stripped = "".join(c for c in decomposed if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", stripped).strip().lower()


def _candidates():
    """Variantes connues (synonymes validés seulement) avec leur médicament."""
    pairs = []
    for medicine in Medicine.objects.filter(is_active=True).prefetch_related("synonyms"):
        labels = [medicine.generic_name, medicine.brand_name]
        # Variantes complètes nom + forme + dosage pour résoudre une saisie précise.
        full = " ".join(filter(None, [medicine.generic_name, medicine.form, medicine.dosage]))
        if full != medicine.generic_name:
            labels.append(full)
        labels += [s.label for s in medicine.synonyms.all() if s.validated]
        for label in filter(None, labels):
            pairs.append((normalize(label), medicine))
    return pairs


def resolve_medicine(query: str):
    """Résout un terme vers un médicament, en rejetant les correspondances ambiguës.

    - correspondance exacte : toujours prioritaire ;
    - faute de frappe : score >= 0.90, requête >= 6 caractères ;
    - ambiguïté : si un AUTRE médicament a un score >= meilleur - 0.05, rien n'est
      renvoyé (le frontend affiche alors « médicament non reconnu ») ;
    - forme/dosage : comparés sur le suffixe complet, jamais en sous-chaîne.
    """
    q = normalize(query)
    if len(q) < 3:
        return None
    pairs = _candidates()
    for label, medicine in pairs:
        if label == q:
            return medicine

    if len(q) < MIN_LEN or not pairs:
        return None
    scored = [
        (difflib.SequenceMatcher(None, q, label).ratio(), medicine.pk, medicine)
        for label, medicine in pairs
    ]
    best = max(scored, key=lambda item: (item[0], -item[1]))
    if best[0] < THRESHOLD:
        return None
    rival = max((s for s in scored if s[1] != best[1]), key=lambda s: s[0], default=None)
    if rival and rival[0] >= best[0] - MARGIN:
        return None

    # Forme/dosage : le suffixe saisi doit coller à celui du médicament retenu.
    _, separator, tail = q.partition(" ")
    if separator:
        expected = normalize(f"{best[2].form} {best[2].dosage}")
        # Suffixe explicite = égalité stricte (jamais de sous-chaîne ni de similarité),
        # sinon "50 mg" pourrait être pris pour "500 mg".
        if expected and tail != expected:
            return None
    return best[2]
