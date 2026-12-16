"""Rendu des pages du prototype existant, rangé selon les conventions Django."""
from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render


def _context(extra=None):
    client_id = settings.GOOGLE_CLIENT_ID
    return {
        "GOOGLE_CLIENT_ID": client_id,
        "GOOGLE_ENABLED": bool(client_id),
        **(extra or {}),
    }


def accueil(request):
    return render(request, "recherche.html", _context())


def espace_pharmacie(request):
    return render(request, "espace_pharmacie.html", _context())


def pages_legales(request):
    return render(request, "pages_legales.html", _context())


def index_legales(request):
    return render(request, "mentions_legales.html", _context())


def inscription_pharmacie(request):
    """Parcours d'inscription réservé aux pharmaciens (jamais aux patients)."""
    return render(request, "inscription_pharmacie.html", _context())


def inscription_terminee(request):
    """Finalisation après le retour Google (champs + credential envoyés à l'API)."""
    return render(request, "inscription_terminee.html", _context())


def i18n(request, lang):
    """Traductions servies depuis static/i18n — aucune donnée dans le JS."""
    import json
    from django.contrib.staticfiles import finders

    if lang not in ("fr", "en", "rn"):
        return JsonResponse({"error": "Langue inconnue"}, status=404)
    path = finders.find(f"i18n/{lang}.json")
    if not path:
        return JsonResponse({"error": "Traduction introuvable"}, status=404)
    with open(path, encoding="utf-8") as fh:
        return JsonResponse(json.load(fh), json_dumps_params={"ensure_ascii": False})
