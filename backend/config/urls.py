"""Routes racines du projet."""
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from config.api import api_exception_handler

urlpatterns = [
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="api-docs"),
    # Include activé au GREEN, lorsque apps.accounts.views existera (phase RED ici).
    # path("api/v1/", include("api.v1.urls")),
]

handler404 = "config.api.not_found"
