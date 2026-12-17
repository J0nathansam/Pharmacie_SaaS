"""Services d'authentification Google et de récupération de compte."""
import hashlib
import secrets
from dataclasses import dataclass

from django.conf import settings

from apps.accounts.validators import validate_pharmacist_email


class InvalidGoogleToken(Exception):
    """Le jeton Google est invalide, expiré ou émis pour un autre destinataire."""


@dataclass(frozen=True)
class GoogleClaims:
    sub: str
    email: str
    full_name: str
    email_verified: bool


def verify_google_token(id_token: str, nonce: str | None = None) -> GoogleClaims:
    """Vérifie le jeton côté serveur (signature, iss, aud, exp, nonce).

    L'import de google-auth est paresseux pour que les tests puissent mocker
    cette fonction sans dépendre de la bibliothèque.
    """
    if not id_token:
        raise InvalidGoogleToken("Jeton absent.")
    try:
        from google.auth.transport import requests as google_requests
        from google.oauth2 import id_token as google_id_token
    except ImportError as exc:  # pragma: no cover - dépendance de production
        raise InvalidGoogleToken("Bibliothèque de vérification Google indisponible.") from exc

    client_id = settings.GOOGLE_CLIENT_ID
    if not client_id:
        raise InvalidGoogleToken("GOOGLE_CLIENT_ID non configuré.")
    try:
        claims = google_id_token.verify_oauth2_token(
            id_token, google_requests.Request(), audience=client_id
        )
    except ValueError as exc:
        raise InvalidGoogleToken(str(exc)) from exc

    if claims.get("iss") not in ("accounts.google.com", "https://accounts.google.com"):
        raise InvalidGoogleToken("Émetteur invalide.")
    if nonce and claims.get("nonce") != nonce:
        raise InvalidGoogleToken("Nonce invalide.")
    if not claims.get("email_verified"):
        raise InvalidGoogleToken("Email non vérifié par Google.")
    try:
        email = validate_pharmacist_email(claims["email"])
    except (KeyError, ValueError) as exc:
        raise InvalidGoogleToken("Email invalide.") from exc
    sub = claims.get("sub")
    if not sub:
        raise InvalidGoogleToken("Identifiant Google absent.")
    return GoogleClaims(
        sub=sub,
        email=email,
        full_name=claims.get("name", ""),
        email_verified=True,
    )


@dataclass
class EmailSender:
    """Abstraction d'envoi : console en dev, SMTP en prod."""

    def send_recovery(self, email: str, link: str) -> None:
        from django.core.mail import send_mail

        send_mail(
            subject="Récupération de votre compte Pharmacie",
            message=f"Utilisez ce lien pour récupérer votre compte : {link}",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=False,
        )


def get_email_sender() -> EmailSender:
    """Point d'injection unique pour le backend d'envoi d'emails."""
    return EmailSender()


def create_recovery_token(user, raw_token=None, ttl_minutes=None):
    """Crée un token de récupération et renvoie (modele, token brut)."""
    from apps.accounts.models import AccountRecoveryToken

    raw = raw_token or secrets.token_urlsafe(32)
    token = AccountRecoveryToken.objects.create_for_user(
        user,
        raw_token=raw,
        ttl_minutes=ttl_minutes or settings.RECOVERY_TOKEN_MINUTES,
    )
    return token, raw


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
