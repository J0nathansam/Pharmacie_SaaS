"""Consultation et décision admin sur les justificatifs d'autorisation d'exercer."""
from django.contrib.auth import get_user
from django.http import FileResponse, HttpResponse
from django.utils import timezone
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.views import fail, ok
from apps.pharmacies.models import AuditLog, LicenseDocument


class AdminLicenseFileView(APIView):
    """Sert le justificatif uniquement à is_staff (jamais publiquement)."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_scope = "admin"
    throttle_classes = [ScopedRateThrottle]

    def get(self, request, pk):
        user = get_user(request._request)
        if user is None or not user.is_authenticated:
            return Response(fail("Authentification requise.", "authentication"), status=401)
        if not user.is_staff:
            return Response(fail("Accès refusé.", "forbidden"), status=403)
        doc = LicenseDocument.objects.filter(pk=pk).select_related("pharmacy").first()
        if doc is None:
            return Response(fail("Ressource introuvable.", "not_found"), status=404)
        try:
            fh = open(doc.file_path, "rb")
        except OSError:
            return Response(fail("Fichier indisponible.", "not_found"), status=404)
        resp = FileResponse(
            fh, content_type=doc.mime_type, as_attachment=False,
            filename=doc.original_name,
        )
        resp["Cache-Control"] = "private, no-store"
        return resp


class AdminLicenseReviewView(APIView):
    """Approuve ou rejette le justificatif, tracé dans l'audit."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_scope = "admin"
    throttle_classes = [ScopedRateThrottle]

    def patch(self, request, pk):
        user = get_user(request._request)
        if user is None or not user.is_authenticated:
            return Response(fail("Authentification requise.", "authentication"), status=401)
        if not user.is_staff:
            return Response(fail("Accès refusé.", "forbidden"), status=403)
        decision = request.data.get("status")
        if decision not in (LicenseDocument.Status.APPROVED, LicenseDocument.Status.REJECTED):
            return Response(fail("Décision invalide.", "validation"), status=400)
        doc = LicenseDocument.objects.filter(pk=pk).first()
        if doc is None:
            return Response(fail("Ressource introuvable.", "not_found"), status=404)
        doc.status = decision
        doc.reviewed_by = user
        doc.reviewed_at = timezone.now()
        doc.save(update_fields=["status", "reviewed_by", "reviewed_at"])
        AuditLog.objects.create(
            actor=user, action="license_reviewed", object_type="pharmacy",
            object_id=str(doc.pharmacy_id), result=decision,
            reason=request.data.get("reason", ""),
        )
        # Approuver l'autorisation valide l'inscription en un seul geste :
        # la pharmacie passe en `validee` et le pilote de 10 jours démarre.
        if decision == LicenseDocument.Status.APPROVED:
            from apps.pharmacies.models import Pharmacy
            from apps.pharmacies.services import change_status

            if doc.pharmacy.status in (Pharmacy.Status.BROUILLON, Pharmacy.Status.DEMANDE_SOUMISE, Pharmacy.Status.EN_VERIFICATION):
                change_status(
                    doc.pharmacy, Pharmacy.Status.VALIDEE,
                    reason="Autorisation d'exercer vérifiée", actor=user,
                )
        return Response(ok({"id": doc.pk, "status": doc.status}), status=200)
