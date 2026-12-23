"""Découpage d'une saisie libre : nom + dosage + prix, dans n'importe quel ordre.

Exemples :
  "Paracétamol"                  -> name="Paracétamol"
  "Paracétamol 500 mg"           -> name="Paracétamol", dosage="500 mg"
  "Paracétamol 1500"             -> name="Paracétamol", price=1500
  "1500 Paracétamol 500 mg"      -> name="Paracétamol", dosage="500 mg", price=1500
  "Paracétamol 500 mg 1 500 FBu" -> name="Paracétamol", dosage="500 mg", price=1500
"""
import re
import unicodedata

DOSAGE_RE = re.compile(
    r"\b(\d+(?:[./]\d+)?\s*(?:mg|g|ml|l|µg|mcg))\b", re.IGNORECASE
)
PRICE_RE = re.compile(
    r"\b(\d{1,3}(?:[\s\u202f]\d{3})+|\d{3,})\s*(?:fbu|bif|fb)?\b", re.IGNORECASE
)


def _fold(text):
    """Minuscules sans accents, même longueur approximative pour retrouver les tokens."""
    dec = unicodedata.normalize("NFKD", str(text))
    return "".join(c for c in dec if not unicodedata.combining(c)).lower()


def _fold_find(haystack, needle):
    h, n = _fold(haystack), _fold(needle)
    idx = h.find(n)
    if idx < 0:
        return -1, -1
    # Tolère les accents combinés : même index dans la chaîne d'origine.
    return idx, idx + len(n)


def parse_medicine_query(term):
    """Extrait nom (casse d'origine), dosage et prix d'un terme saisi librement."""
    original = re.sub(r"\s+", " ", str(term or "")).strip()
    rest = original
    dosage = ""
    m = DOSAGE_RE.search(original)
    if m:
        dosage = re.sub(r"\s+", " ", m.group(1)).strip()
        rest = original[:m.start()] + " " + original[m.end():]

    price = None
    m = PRICE_RE.search(rest)
    if m:
        digits = re.sub(r"[\s\u202f]", "", m.group(1))
        if digits.isdigit() and int(digits) >= 100:  # <100 = dosage seul, pas un prix
            price = int(digits)
            rest = rest[:m.start()] + " " + rest[m.end():]

    name = re.sub(r"\s+", " ", rest).strip(" ,.-/")
    return {"name": name, "dosage": dosage, "price": price}
