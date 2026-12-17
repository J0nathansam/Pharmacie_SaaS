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


def effective_status(subscription):
    """Statut métier calculé à partir de la date, sans tâche planifiée.

    Le champ `status` en DB reste 'active' : la visibilité est dérivée de
    `ends_at` et `grace_days` (voir SubscriptionQuerySet).
    """
    from django.utils import timezone

    if subscription.status in (
        Subscription.Status.SUSPENDED, Subscription.Status.CLOSED,
    ):
        return "suspended"
    if subscription.status == Subscription.Status.EXPIRED:
        return "expired"
    now = timezone.now()
    if subscription.ends_at >= now:
        return "active"
    if subscription.ends_at >= now - timezone.timedelta(days=subscription.grace_days):
        return "grace"
    return "expired"


class PlanListView(APIView):
    """Tarifs mensuel/annuel (DB) — consultation publique, aucun secret."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        plans = Plan.objects.filter(is_active=True, code__in=("mensuel", "annuel"))
        return Response(ok(PlanSerializer(plans, many=True).data), status=200)


class AdminPlanDetailView(APIView):
    """L'admin ajuste le prix BIF d'une formule ; le frontend le lit via /plans/."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def _admin(self, request):
        user = get_user(request._request)
        if user is None or not user.is_authenticated:
            return None, Response(fail("Authentification requise.", "authentication"), status=401)
        if not user.is_staff:
            return None, Response(fail("Accès refusé.", "forbidden"), status=403)
        return user, None

    def patch(self, request, code):
        _, error = self._admin(request)
        if error:
            return error
        plan = Plan.objects.filter(code=code, is_active=True).first()
        if plan is None:
            return Response(fail("Formule introuvable.", "not_found"), status=404)
        price = request.data.get("price_bif")
        try:
            price = float(price)
        except (TypeError, ValueError):
            return Response(fail("Montant invalide.", "validation"), status=400)
        if price <= 0:
            return Response(fail("Le montant doit être positif.", "validation"), status=400)
        plan.price_bif = price
        plan.save(update_fields=["price_bif"])
        return Response(ok(PlanSerializer(plan).data), status=200)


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
        # Statut effectif et visibilité, calculés côté serveur (aucun cron).
        from django.utils import timezone
        data["effective_status"] = effective_status(subscription)
        data["days_left"] = (subscription.ends_at - timezone.now()).days
        data["publicly_visible"] = Subscription.objects.is_publicly_visible(pharmacy)
        # Dernière déclaration de paiement : statut affiché au pharmacien.
        last_payment = subscription.payments.order_by("-created_at").first()
        data["payment_status"] = last_payment.status if last_payment else None
        data["pending_payment"] = bool(
            last_payment and last_payment.status in PENDING_PAYMENT_STATUSES
        )
        return Response(ok(data), status=200)
