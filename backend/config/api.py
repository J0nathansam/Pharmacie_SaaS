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
    """404 uniforme (JsonResponse : pas d'AssertionError DRF hors renderer)."""
    from django.http import JsonResponse

    return JsonResponse(
        {"success": False, "data": None, "error": "Ressource introuvable.", "meta": {}},
        status=404,
    )
