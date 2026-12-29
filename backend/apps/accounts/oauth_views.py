"""Callback GIS en mode redirect : Google POSTe le credential sur cette vue."""
import logging

from django.contrib.auth import login
from django.core.cache import cache
from django.http import HttpResponseNotAllowed, HttpResponseRedirect, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from apps.accounts.models import User
from apps.accounts.services import InvalidGoogleToken, verify_google_token

logger = logging.getLogger(__name__)


def _throttled(request):
    """Limite les POST au callback (20/min par IP) pour éviter l'abus de verify_oauth2_token."""
    # REMOTE_ADDR uniquement : HTTP_X_FORWARDED_FOR est contrôlable par le client.
    ip = request.META.get("REMOTE_ADDR", "?")
    key = f"oauth-cb:{ip}"
    n = cache.get(key, 0)
    if n >= 20:
        return True
    cache.set(key, n + 1, 60)
    return False


@csrf_exempt
def google_credential_callback(request):
    """Reçoit `credential` (id_token) de Google via POST uniquement.

    GET est refuse : un jeton dans l'URL fuirait dans les logs/Referer et
    permettrait un login-CSF. CSRF est compense par la verification serveur
    du jeton Google (signature, aud, iss, exp).
    """
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    if _throttled(request):
        return JsonResponse({"success": False, "error": "Trop de tentatives."}, status=429)
    id_token = (
        request.POST.get("credential", "")
        or request.POST.get("id_token", "")
    )
    if not id_token:
        return JsonResponse({"success": False, "error": "Jeton absent."}, status=400)
    try:
        claims = verify_google_token(id_token)
    except InvalidGoogleToken as exc:
        logger.warning("Callback Google : jeton invalide : %s", exc)
        return JsonResponse({"success": False, "error": "Jeton Google invalide."}, status=401)

    user = User.objects.filter(google_sub=claims.sub).first()
    if user is None:
        user = User.objects.create_user(
            email=claims.email, google_sub=claims.sub, full_name=claims.full_name
        )
    user.backend = "apps.accounts.backends.GoogleOIDCBackend"
    request.session.cycle_key()  # évite la fixation de session
    login(request, user)
    # Aiguillage par le drapeau serveur is_staff (jamais par l'email en dur).
    return HttpResponseRedirect(
        "/administration/" if user.is_staff else "/espace-pharmacie/"
    )
