"""Vue de l'abonnement de la pharmacie active."""
from django.contrib.auth import get_user
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.views import fail, ok
from apps.pharmacies.services import active_pharmacy_for
from apps.subscriptions.models import Subscription
from apps.subscriptions.serializers import SubscriptionSerializer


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
        return Response(ok(SubscriptionSerializer(subscription).data), status=200)
