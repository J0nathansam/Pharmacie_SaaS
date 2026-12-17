"""Validation et normalisation de l'email du pharmacien.

Contrat : validate() normalise d'abord, puis vérifie. Il renvoie toujours
l'email normalisé, ce qui garantit une seule forme de stockage.
"""
import re

from django.core.validators import validate_email as django_validate_email
from django.core.exceptions import ValidationError

EMAIL_RE = re.compile(
    r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+"
    r"@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$"
)

MAX_LENGTH = 254


def normalize_pharmacist_email(value: str) -> str:
    """Nettoie les espaces et met le domaine en minuscules (local part conservé)."""
    if value is None:
        return ""
    cleaned = str(value).strip()
    if "@" not in cleaned:
        return cleaned
    local, domain = cleaned.rsplit("@", 1)
    return f"{local}@{domain.lower()}"


def validate_pharmacist_email(value: str) -> str:
    """Valide puis renvoie l'email normalisé, ou lève ValueError."""
    email = normalize_pharmacist_email(value)
    if not email or len(email) > MAX_LENGTH:
        raise ValueError("Adresse email invalide ou trop longue.")
    if any(ord(char) < 32 or ord(char) == 127 for char in email):
        raise ValueError("Adresse email invalide (caractère de contrôle).")
    if not EMAIL_RE.fullmatch(email):
        raise ValueError("Adresse email invalide.")
    try:
        django_validate_email(email)
    except ValidationError as exc:
        raise ValueError("Adresse email invalide.") from exc
    return email
