"""Catalogue public en lecture seule (pour l'auto-complétion du frontend)."""
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.views import ok
from apps.catalog.models import Medicine


class MedicineListView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        items = Medicine.objects.filter(is_active=True).order_by("generic_name")
        data = [
            {
                "id": m.pk,
                "name": m.generic_name,
                "form": m.form,
                "dosage": m.dosage,
                "prescription_only": m.prescription_only,
            }
            for m in items
        ]
        return Response(ok(data))
