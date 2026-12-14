"""Endpoint public de recherche (§3)."""
import hashlib

from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.views import ok
from apps.search.models import SearchLog
from apps.search.services import search_medicines, search_pharmacies


class SearchView(APIView):
    """Recherche publique, sans session, sans identité, sans position conservée."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        terms_raw = request.query_params.get("medicaments") or request.query_params.get("q") or ""
        terms = [t.strip() for t in terms_raw.split(",") if t.strip()]
        pharmacy_query = request.query_params.get("pharmacie", "").strip()
        if pharmacy_query:
            results = search_pharmacies(pharmacy_query)
        elif terms:
            results = search_medicines(terms)
        else:
            results = []

        normalized = terms_raw.strip().lower()
        SearchLog.objects.create(
            term=hashlib.sha256(normalized.encode("utf-8")).hexdigest(),
            results_count=len(results),
        )
        return Response(
            {
                "success": True,
                "data": {"results": results, "count": len(results)},
                "error": None,
                "meta": {"requested": len(terms)},
            }
        )
