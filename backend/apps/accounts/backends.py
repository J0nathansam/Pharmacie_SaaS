"""Backend d'authentification session-only pour Google OIDC."""
from django.contrib.auth.backends import BaseBackend

from apps.accounts.models import User


class GoogleOIDCBackend(BaseBackend):
    """Aucune vérification locale : l'identité est validée par Google dans la vue."""

    def authenticate(self, request, *, google_user=None, **kwargs):
        return google_user

    def get_user(self, user_id):
        try:
            return User.objects.get(pk=user_id, is_active=True)
        except User.DoesNotExist:
            return None
