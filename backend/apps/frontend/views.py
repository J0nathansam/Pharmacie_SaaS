"""Rendu des pages du prototype existant, rangé selon les conventions Django."""
from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render


def _context(request=None, extra=None):
    client_id = settings.GOOGLE_CLIENT_ID
    is_staff = bool(
        request and request.user.is_authenticated and request.user.is_staff
    )
    return {
        "GOOGLE_CLIENT_ID": client_id,
        "GOOGLE_ENABLED": bool(client_id),
        "is_staff": is_staff,
        **(extra or {}),
    }


def accueil(request):
    return render(request, "recherche.html", _context(request))


def espace_pharmacie(request):
    return render(request, "espace_pharmacie.html", _context(request))


def pages_legales(request):
    return render(request, "pages_legales.html", _context(request))


def index_legales(request):
    return render(request, "mentions_legales.html", _context(request))


def administration(request):
    """Espace admin réservé à is_staff (aucune comparaison d'email en dur)."""
    if not request.user.is_authenticated:
        # Pas de session : on renvoie une page explicite avec le bouton Google
        # au lieu d'un 401 vide (qui ressemblait a une page verte sans texte).
        return render(request, "admin_acces.html", _context(request), status=401)
    if not request.user.is_staff:
        return HttpResponse(status=403)
    from apps.payments.models import Payment
    from apps.pharmacies.models import Pharmacy

    pending_pharmacies = Pharmacy.objects.exclude(
        status=Pharmacy.Status.VALIDEE
    ).order_by("-created_at")[:50]
    pending_payments = Payment.objects.filter(
        status=Payment.Status.PENDING
    ).select_related("subscription").order_by("-created_at")[:50]
    return render(request, "admin.html", _context(request, {
        "pending_pharmacies": pending_pharmacies,
        "pending_payments": pending_payments,
        "audit_url": "/api/v1/admin/audit/",
    }))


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
