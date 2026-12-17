"""Vues des paiements (déclaration pharmacien, validation admin)."""
from django.contrib.auth import get_user
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.views import fail, ok
from apps.payments.models import Payment
from apps.payments.serializers import PaymentSerializer
from apps.payments.services import validate_payment
from apps.pharmacies.services import active_pharmacy_for
from apps.subscriptions.models import Subscription


class PaymentListView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        user = get_user(request._request)
        if user is None or not user.is_authenticated:
            return Response(fail("Authentification requise.", "authentication"), status=401)
        pharmacy = active_pharmacy_for(user, session=request.session)
        if pharmacy is None:
            return Response(fail("Aucune pharmacie associée.", "forbidden"), status=403)
        payments = Payment.objects.filter(subscription__pharmacy=pharmacy).select_related("subscription")
        return Response(ok(PaymentSerializer(payments, many=True).data), status=200)

    def get_throttles(self):
        # Limite les déclarations abusives (chaque POST notifie l'admin par email).
        return [ScopedRateThrottle()] if self.request.method == "POST" else []

    throttle_scope = "payment"

    def post(self, request):
        user = get_user(request._request)
        if user is None or not user.is_authenticated:
            return Response(fail("Authentification requise.", "authentication"), status=401)
        pharmacy = active_pharmacy_for(user, session=request.session)
        if pharmacy is None:
            return Response(fail("Aucune pharmacie associée.", "forbidden"), status=403)
        subscription = Subscription.objects.filter(pharmacy=pharmacy).order_by("-created_at").first()
        if subscription is None:
            return Response(fail("Aucun abonnement.", "validation"), status=400)
        serializer = PaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payment = serializer.save(subscription=subscription)
        from apps.accounts.notifications import notify_admin_new_payment

        notify_admin_new_payment(payment)
        return Response(ok(serializer.data), status=201)


class PaymentValidateView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request, pk):
        user = get_user(request._request)
        if user is None or not user.is_authenticated:
            return Response(fail("Authentification requise.", "authentication"), status=401)
        if not user.is_staff:
            return Response(fail("Accès refusé.", "forbidden"), status=403)
        payment = Payment.objects.filter(pk=pk).first()
        if payment is None:
            return Response(fail("Ressource introuvable.", "not_found"), status=404)
        try:
            validate_payment(payment, user, reason=request.data.get("reason", ""))
        except ValueError as exc:
            return Response(fail(str(exc), "conflict"), status=409)
        return Response(ok({"id": payment.pk, "status": payment.status}), status=200)


class PaymentRejectView(APIView):
    """Rejet d'une déclaration par l'administrateur, avec motif tracé."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request, pk):
        user = get_user(request._request)
        if user is None or not user.is_authenticated:
            return Response(fail("Authentification requise.", "authentication"), status=401)
        if not user.is_staff:
            return Response(fail("Accès refusé.", "forbidden"), status=403)
        payment = Payment.objects.filter(pk=pk).first()
        if payment is None:
            return Response(fail("Ressource introuvable.", "not_found"), status=404)
        reason = (request.data.get("reason") or "").strip()
        if not reason:
            return Response(fail("Un motif est obligatoire.", "validation"), status=400)
        from apps.payments.services import reject_payment
        try:
            reject_payment(payment, user, reason)
        except ValueError as exc:
            return Response(fail(str(exc), "conflict"), status=409)
        return Response(ok({"id": payment.pk, "status": payment.status}), status=200)
