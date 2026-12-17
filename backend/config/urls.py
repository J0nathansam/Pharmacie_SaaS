"""Routes racines du projet."""
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from config.api import api_exception_handler

def health(request):
    """Endpoint de santé pour l'hébergeur (aucune donnée sensible)."""
    from django.http import JsonResponse

    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("health/", health, name="health"),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="api-docs"),
    path("api/v1/", include("api.v1.urls")),
    path("", include("apps.frontend.urls")),
]

handler404 = "config.api.not_found"
