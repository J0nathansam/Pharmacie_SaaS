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
    if request.method != "POST":
        return HttpResponse("POST requis.", status=405)
    id_token = request.POST.get("credential", "") or request.GET.get("credential", "")
    if not id_token:
        return HttpResponse("Jeton absent.", status=400)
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
    return HttpResponseRedirect("/espace-pharmacie/")


@csrf_exempt
def register_credential_callback(request):
    """Callback GIS de l'inscription : redirige avec le credential en query.

    Le navigateur finalise l'inscription avec les champs gardes en sessionStorage.
    """
    if request.method != "POST":
        return HttpResponse("POST requis.", status=405)
    from urllib.parse import urlencode

    credential = request.POST.get("credential", "") or request.GET.get("credential", "")
    if not credential:
        return HttpResponse("Jeton absent.", status=400)
    # Validation immediates du jeton : on ne propage jamais un jeton invalide.
    try:
        verify_google_token(credential)
    except InvalidGoogleToken as exc:
        return JsonResponse(
            {"success": False, "error": f"Jeton Google invalide : {exc}"}, status=401
        )
    return HttpResponseRedirect(
        "/inscription-pharmacie/termine/?" + urlencode({"credential": credential})
    )
