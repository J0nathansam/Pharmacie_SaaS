"""Suppression de sa pharmacie par le pharmacien, avec vérifications et notification admin.

L'admin ne prend aucune décision : il est simplement informé (email + audit)
afin de pouvoir vérifier/vider les données avant la mise en production.
"""
from django.contrib.auth import get_user
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.views import fail, ok
from apps.pharmacies.models import AuditLog, Pharmacy
from apps.pharmacies.services import active_pharmacy_for, can_write_profile


class PharmacyDeleteView(APIView):
    """Supprime la pharmacie active et ses données liées, puis prévient l'admin."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_scope = "register"
    throttle_classes = [ScopedRateThrottle]

    def delete(self, request):
        user = get_user(request._request)
        if user is None or not user.is_authenticated:
            return Response(fail("Authentification requise.", "authentication"), status=401)
        pharmacy = active_pharmacy_for(user, session=request.session)
        if pharmacy is None:
            return Response(fail("Aucune pharmacie associée.", "forbidden"), status=403)
        if not can_write_profile(user, pharmacy):
            return Response(fail("Accès refusé.", "forbidden"), status=403)
        if request.data.get("confirm") is not True:
            return Response(fail("Confirmation requise.", "validation"), status=400)
        reason = (request.data.get("reason") or "").strip()
        if len(reason) < 10:
            return Response(
                fail("Indiquez un motif d'au moins 10 caractères.", "validation"), status=400
            )
        name, pk, license_number = pharmacy.name, pharmacy.pk, pharmacy.license_number
        # Traçabilité AVANT suppression (AuditLog est indépendant de Pharmacy).
        AuditLog.objects.create(
            actor=user, action="pharmacy_deleted", object_type="pharmacy",
            object_id=str(pk), result="supprimee",
            reason=f"{name} (licence {license_number}) : {reason}",
        )
        pharmacy.delete()  # CASCADE : stocks, memberships, abonnements, paiements,
                           # reçus, justificatifs, ordonnances, rappels.
        request.session.pop("active_pharmacy_id", None)
        from apps.accounts.notifications import notify_admin_deletion_request

        notify_admin_deletion_request(name, license_number, reason, user.email)
        return Response(ok({"deleted": pk, "name": name}), status=200)
