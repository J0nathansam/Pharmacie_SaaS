"""Routes de la recherche publique."""
from django.urls import path

from apps.search.views import SearchView

urlpatterns = [path("", SearchView.as_view(), name="search")]
