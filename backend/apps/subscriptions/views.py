"""Vues de l'abonnement de la pharmacie active et des formules tarifaires."""
from django.contrib.auth import get_user
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.views import fail, ok
from apps.pharmacies.services import active_pharmacy_for
from apps.subscriptions.models import Plan, Subscription
from apps.subscriptions.serializers import PlanSerializer, SubscriptionSerializer

# Statuts considérés comme « demande en cours d'examen » côté pharmacien.
PENDING_PAYMENT_STATUSES = (
    "en_attente", "soumis", "en_verification",
)


class PlanListView(APIView):
    """Tarifs mensuel/annuel (DB) — consultation publique, aucun secret."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        plans = Plan.objects.filter(is_active=True, code__in=("mensuel", "annuel"))
        return Response(ok(PlanSerializer(plans, many=True).data), status=200)


class SubscriptionMeView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        user = get_user(request._request)
        if user is None or not user.is_authenticated:
            return Response(fail("Authentification requise.", "authentication"), status=401)
        pharmacy = active_pharmacy_for(user, session=request.session)
        if pharmacy is None:
            return Response(fail("Aucune pharmacie associée.", "forbidden"), status=403)
        subscription = Subscription.objects.filter(pharmacy=pharmacy).order_by("-created_at").first()
        if subscription is None:
            return Response(ok(None), status=200)
        data = dict(SubscriptionSerializer(subscription).data)
        # Dernière déclaration de paiement : statut affiché au pharmacien.
        last_payment = subscription.payments.order_by("-created_at").first()
        data["payment_status"] = last_payment.status if last_payment else None
        data["pending_payment"] = bool(
            last_payment and last_payment.status in PENDING_PAYMENT_STATUSES
        )
        return Response(ok(data), status=200)
