"""Callback GIS en mode redirect : Google POSTe le credential sur cette vue."""
from django.contrib.auth import login
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from apps.accounts.models import User
from apps.accounts.services import InvalidGoogleToken, verify_google_token


@csrf_exempt
def google_credential_callback(request):
    """Reçoit `credential` (id_token) de Google via form POST, ouvre la session.

    CSRF est compense par la verification serveur du jeton Google (signature,
    aud, iss, exp). Aucune donnee utilisateur n'est acceptee du navigateur.
    """
    params = request.POST if request.method == "POST" else request.GET
    id_token = (
        params.get("credential", "")
        or params.get("id_token", "")
        or request.GET.get("credential", "")
        or request.GET.get("id_token", "")
    )
    if not id_token:
        # Diagnostic : on renvoie ce que Google a reellement envoye.
        return JsonResponse({
            "success": False,
            "error": "Jeton absent.",
            "debug": {
                "method": request.method,
                "params": list(params.keys()),
                "get": list(request.GET.keys()),
            },
        }, status=400)
    try:
        claims = verify_google_token(id_token)
    except InvalidGoogleToken as exc:
        # On renvoie le detail (audience/expiration/email) pour diagnostiquer.
        return JsonResponse(
            {"success": False, "error": f"Jeton Google invalide : {exc}"}, status=401
        )

    user = User.objects.filter(google_sub=claims.sub).first()
    if user is None:
        user = User.objects.create_user(
            email=claims.email, google_sub=claims.sub, full_name=claims.full_name
        )
    user.backend = "apps.accounts.backends.GoogleOIDCBackend"
    login(request, user)
    # Aiguillage par le drapeau serveur is_staff (jamais par l'email en dur).
    return HttpResponseRedirect(
        "/administration/" if user.is_staff else "/espace-pharmacie/"
    )

