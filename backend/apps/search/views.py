"""Endpoint public de recherche (§3)."""
import hashlib

from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.views import ok
from apps.search.models import SearchLog
from apps.search.geo import origin_from
from apps.search.services import search_medicines, search_pharmacies


class SearchView(APIView):
    """Recherche publique, sans session, sans identité, sans position conservée."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_scope = "search"
    throttle_classes = [ScopedRateThrottle]

    def get(self, request):
        terms_raw = request.query_params.get("medicaments") or request.query_params.get("q") or ""
        terms = [t.strip() for t in terms_raw.split(",") if t.strip()]
        pharmacy_mode = "pharmacie" in request.query_params
        pharmacy_query = request.query_params.get("pharmacie", "").strip()
        ambiguous = []
        lat, lon = origin_from(request.query_params)
        supplied = (
            request.query_params.get("lat") is not None
            and request.query_params.get("lon") is not None
        )
        if pharmacy_mode:
            # Sans saisie : toutes les pharmacies enregistrées ; avec nom ou
            # distance : filtre correspondant (voir search_pharmacies).
            results = search_pharmacies(
                pharmacy_query, lat=lat if supplied else None, lon=lon if supplied else None
            )
        elif terms:
            # `origin_from` replie sur le centre : on ne transmet la position patient
            # que si elle etait valide, afin de ne pas la journaliser ni la persister.
            results = search_medicines(
                terms, lat=lat if supplied else None, lon=lon if supplied else None
            )
            ambiguous = getattr(results, "ambiguous", [])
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
                "data": {"results": results, "count": len(results), "ambiguous": ambiguous},
                "error": None,
                "meta": {"requested": len(terms)},
            }
        )
