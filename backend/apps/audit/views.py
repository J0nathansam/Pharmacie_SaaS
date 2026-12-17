"""Journal d'audit en lecture seule pour les administrateurs."""
from django.contrib.auth import get_user
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.views import fail, ok
from apps.audit.models import AuditLog


class AuditLogListView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    http_method_names = ["get"]

    def get(self, request):
        user = get_user(request._request)
        if user is None or not user.is_authenticated:
            return Response(fail("Authentification requise.", "authentication"), status=401)
        if not user.is_staff:
            return Response(fail("Accès refusé.", "forbidden"), status=403)
        logs = AuditLog.objects.select_related("actor")[:200]
        data = [
            {
                "id": log.pk, "actor": log.actor.email if log.actor else None,
                "action": log.action, "object_type": log.object_type,
                "object_id": log.object_id, "result": log.result,
                "reason": log.reason, "created_at": log.created_at,
            }
            for log in logs
        ]
        message = "Aucune opération enregistrée pour le moment." if not data else None
        return Response(ok(data, message=message), status=200)


class AuditLogDetailView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    http_method_names = ["get"]

    def get(self, request, pk):
        user = get_user(request._request)
        if user is None or not user.is_authenticated:
            return Response(fail("Authentification requise.", "authentication"), status=401)
        if not user.is_staff:
            return Response(fail("Accès refusé.", "forbidden"), status=403)
        log = AuditLog.objects.filter(pk=pk).first()
        if log is None:
            return Response(fail("Ressource introuvable.", "not_found"), status=404)
        return Response(ok({"id": log.pk, "action": log.action, "created_at": log.created_at}), status=200)
