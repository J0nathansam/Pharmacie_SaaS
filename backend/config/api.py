"""Gestion uniforme des erreurs API et des réponses."""
from rest_framework.views import exception_handler as drf_exception_handler


def api_exception_handler(exc, context):
    """Enveloppe les erreurs DRF dans le format {success, data, error, meta}."""
    response = drf_exception_handler(exc, context)
    if response is None:
        return None
    detail = response.data
    if isinstance(detail, dict) and "detail" in detail and len(detail) == 1:
        message = detail["detail"]
    else:
        message = detail
    response.data = {"success": False, "data": None, "error": message, "meta": {}}
    return response


def not_found(request, exception):
    """Réponse JSON uniforme pour les 404 (évite de révéler l'existence de ressources privées)."""
    from rest_framework.response import Response
    from rest_framework.status import HTTP_404_NOT_FOUND

    return Response(
        {"success": False, "data": None, "error": "Ressource introuvable.", "meta": {}},
        status=HTTP_404_NOT_FOUND,
    )
