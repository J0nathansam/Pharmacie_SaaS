"""Rendu des pages du prototype existant, rangé selon les conventions Django."""
from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie


def _context(request=None, extra=None):
    client_id = settings.GOOGLE_CLIENT_ID
    is_staff = bool(
        request and request.user.is_authenticated and request.user.is_staff
    )
    return {
        "GOOGLE_CLIENT_ID": client_id,
        "GOOGLE_ENABLED": bool(client_id),
        "GOOGLE_SITE_VERIFICATION": getattr(settings, "GOOGLE_SITE_VERIFICATION", ""),
        "is_staff": is_staff,
        **(extra or {}),
    }


@ensure_csrf_cookie
def accueil(request):
    # Pose le cookie csrftoken : un patient neuf peut envoyer une ordonnance
    # sans avoir jamais ouvert l'espace pharmacien ni l'administration.
    return render(request, "recherche.html", _context(request))


@ensure_csrf_cookie
def espace_pharmacie(request):
    # Pose le cookie csrftoken (non HttpOnly) : le JS le renvoie en X-CSRFToken
    # sur chaque écriture (POST/PATCH), conformément au contrat d'API.
    return render(request, "espace_pharmacie.html", _context(request))


def pages_legales(request):
    return render(request, "pages_legales.html", _context(request))


def index_legales(request):
    return render(request, "mentions_legales.html", _context(request))


def _admin_guard(request):
    if not request.user.is_authenticated:
        return render(request, "admin_acces.html", _context(request), status=401)
    if not request.user.is_staff:
        return HttpResponse(status=403)
    return None


def admin_pharmacies_page(request):
    """Page HTML : liste des pharmacies ou message explicite si vide."""
    denied = _admin_guard(request)
    if denied:
        return denied
    from apps.pharmacies.models import Pharmacy

    items = list(Pharmacy.objects.values("id", "name", "status"))
    return render(request, "admin_liste.html", _context(request, {
        "titre": "Toutes les pharmacies",
        "lignes": [f"{p['name']} — {p['status']}" for p in items],
        "message_vide": "Aucun pharmacien n'est encore enregistré.",
    }))


def admin_audit_page(request):
    """Page HTML : journal d'audit ou message explicite si vide."""
    denied = _admin_guard(request)
    if denied:
        return denied
    from apps.audit.models import AuditLog

    logs = AuditLog.objects.select_related("actor").order_by("-created_at")[:200]
    lignes = [
        f"{log.created_at:%d/%m/%Y %H:%M} — {log.action} — {log.object_type} {log.object_id}"
        for log in logs
    ]
    return render(request, "admin_liste.html", _context(request, {
        "titre": "Journal d'audit",
        "lignes": lignes,
        "message_vide": "Aucune opération enregistrée pour le moment.",
    }))


@ensure_csrf_cookie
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
    from apps.pharmacies.models import LicenseDocument

    pending_licenses = LicenseDocument.objects.filter(
        status=LicenseDocument.Status.SUBMITTED
    ).select_related("pharmacy").order_by("-uploaded_at")[:50]
    return render(request, "admin.html", _context(request, {
        "pending_pharmacies": pending_pharmacies,
        "pending_payments": pending_payments,
        "pending_licenses": pending_licenses,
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
