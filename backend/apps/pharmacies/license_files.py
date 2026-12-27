"""Stockage sécurisé du justificatif d'autorisation d'exercer.

- Hors webroot : répertoire `PHARMACIE_UPLOAD_DIR` (défaut `~/pharmacie_uploads`),
  jamais sous `staticfiles`, jamais servi par `/static/`.
- Validation par magic bytes (PDF / JPEG / PNG), pas par l'extension fournie.
- Taille max 5 Mo, nom de fichier généré côté serveur.
"""
import os
import secrets
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError

MAX_BYTES = 5 * 1024 * 1024
ALLOWED = (
    ("application/pdf", b"%PDF-"),
    ("image/jpeg", b"\xff\xd8\xff"),
    ("image/png", b"\x89PNG\r\n\x1a\n"),
)


def upload_dir():
    path = Path(getattr(settings, "PHARMACIE_UPLOAD_DIR", "") or Path.home() / "pharmacie_uploads")
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    return path


def validate_and_save(uploaded_file, pharmacy_id, prefix="licence", required_message=None):
    """Valide le contenu et enregistre le fichier ; renvoie (path, name, mime, size)."""
    if uploaded_file is None:
        raise ValidationError(required_message or "Le justificatif d'autorisation d'exercer est obligatoire.")
    content = uploaded_file.read(MAX_BYTES + 1)
    if not content:
        raise ValidationError("Le fichier est vide.")
    if len(content) > MAX_BYTES:
        raise ValidationError("Le fichier dépasse 5 Mo.")
    mime = next((m for m, magic in ALLOWED if content.startswith(magic)), None)
    if mime is None:
        raise ValidationError("Format non accepté : PDF, JPEG ou PNG uniquement.")
    ext = {"application/pdf": "pdf", "image/jpeg": "jpg", "image/png": "png"}[mime]
    safe_name = f"{prefix}-{int(pharmacy_id)}-{secrets.token_hex(12)}.{ext}"
    dest = upload_dir() / safe_name
    with open(dest, "wb") as fh:
        fh.write(content)
    os.chmod(dest, 0o600)
    return str(dest), Path(uploaded_file.name or safe_name).name[:255], mime, len(content)
