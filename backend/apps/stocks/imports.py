"""Import CSV sécurisé : aperçu, validation, rapport, aucune exécution de contenu."""
import csv
import hashlib
import io
import json

from django.conf import settings

from apps.catalog.models import Medicine

MAX_IMPORT_BYTES = getattr(settings, "STOCK_IMPORT_MAX_BYTES", 1_000_000)
ALLOWED_EXTENSIONS = {".csv", ".txt"}
FORMULA_PREFIXES = ("=", "+", "-", "@")
TRUE_VALUES = {"1", "oui", "yes", "y", "o", "disponible", "available"}
FALSE_VALUES = {"0", "non", "no", "n", "rupture", "out"}


def _safe_row(row):
    """Remplace toute valeur pouvant être interprétée comme une formule."""
    return ["" if str(value).strip().startswith(FORMULA_PREFIXES) else str(value) for value in row]


def parse_preview(uploaded):
    """Analyse un fichier uploaded et renvoie (preview, error)."""
    name = (uploaded.name or "").lower()
    if not any(name.endswith(ext) for ext in ALLOWED_EXTENSIONS):
        return None, "Format de fichier non autorisé (CSV ou texte uniquement)."
    if uploaded.size > MAX_IMPORT_BYTES:
        return None, "Fichier trop volumineux."
    try:
        text = uploaded.read().decode("utf-8-sig")
    except UnicodeDecodeError:
        return None, "Encodage du fichier invalide."
    reader = csv.reader(io.StringIO(text), delimiter=";")
    rows, errors = [], []
    for index, raw in enumerate(reader, start=1):
        if not any(str(cell).strip() for cell in raw):
            continue
        cells = _safe_row(raw)
        label = cells[0].strip() if cells else ""
        medicine = Medicine.objects.filter(generic_name__iexact=label).first()
        if medicine is None:
            errors.append({"line": index, "reason": f"Médicament inconnu : {label[:60]}"})
            continue
        value = cells[1].strip().lower() if len(cells) > 1 else ""
        if value in TRUE_VALUES:
            available = True
        elif value in FALSE_VALUES:
            available = False
        else:
            errors.append({"line": index, "reason": f"Disponibilité invalide : {value[:30]}"})
            continue
        raw_price = cells[2].strip() if len(cells) > 2 else ""
        price = None
        if raw_price:
            if not raw_price.isdigit():
                errors.append({"line": index, "reason": "Prix invalide."})
                continue
            price = int(raw_price)
        rows.append({
            "line": index, "medicine_id": medicine.pk, "name": medicine.generic_name,
            "available": available, "price_bif": price,
        })
    preview = {
        "rows": rows,
        "valid_rows": len(rows),
        "errors": errors,
        "checksum": hashlib.sha256(
            json.dumps(rows, sort_keys=True).encode("utf-8")
        ).hexdigest(),
    }
    return preview, None


def verify_preview(preview):
    """Vérifie qu'un aperçu n'a pas été modifié entre aperçu et application."""
    rows = preview.get("rows", [])
    checksum = hashlib.sha256(json.dumps(rows, sort_keys=True).encode("utf-8")).hexdigest()
    return checksum == preview.get("checksum")
