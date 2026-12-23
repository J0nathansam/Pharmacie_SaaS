"""Vues pharmacies avec isolation stricte côté serveur (§7.5)."""
from django.contrib.auth import get_user
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.views import fail, ok
from apps.pharmacies.models import Pharmacy
from apps.pharmacies.serializers import PharmacyPrivateSerializer, PharmacyPublicSerializer
from apps.pharmacies.services import active_pharmacy_for


class _SessionMixin:
    """Résout l'utilisateur connecté depuis la session, sans DRF authentication."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def _current_user(self, request):
        return get_user(request._request)


class PharmacyMeView(_SessionMixin, APIView):
    """Pharmacie active de l'utilisateur, jamais celle d'un autre."""

    def _get_active(self, request):
        user = self._current_user(request)
        if user is None or not user.is_authenticated:
            return None, Response(
                fail("Authentification requise.", "authentication"), status.HTTP_401_UNAUTHORIZED
            )
        pharmacy = active_pharmacy_for(user, session=request.session)
        if pharmacy is None:
            return None, Response(fail("Aucune pharmacie associée.", "forbidden"), status.HTTP_403_FORBIDDEN)
        return pharmacy, None

    def get(self, request):
        pharmacy, error = self._get_active(request)
        if error:
            return error
        return Response(ok(PharmacyPrivateSerializer(pharmacy).data), status.HTTP_200_OK)

    def patch(self, request):
        pharmacy, error = self._get_active(request)
        if error:
            return error
        from apps.pharmacies.services import can_write_profile

        if not can_write_profile(self._current_user(request), pharmacy):
            return Response(fail("Accès refusé.", "forbidden"), status.HTTP_403_FORBIDDEN)
        # Tout `id` envoyé par le client est ignoré ( serializer read_only ).
        serializer = PharmacyPrivateSerializer(pharmacy, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(ok(serializer.data), status.HTTP_200_OK)


class PharmacyDetailView(_SessionMixin, APIView):
    """Endpoint privé : 404 pour toute pharmacie dont l'utilisateur n'est pas membre."""

    def _get_owned(self, request, pk):
        user = self._current_user(request)
        if user is None or not user.is_authenticated:
            return None, Response(
                fail("Authentification requise.", "authentication"), status.HTTP_401_UNAUTHORIZED
            )
        pharmacy = active_pharmacy_for(user, session=request.session)
        if pharmacy is None or pharmacy.pk != pk:
            return None, Response(fail("Ressource introuvable.", "not_found"), status.HTTP_404_NOT_FOUND)
        return pharmacy, None

    def get(self, request, pk):
        pharmacy, error = self._get_owned(request, pk)
        if error:
            return error
        return Response(ok(PharmacyPrivateSerializer(pharmacy).data), status.HTTP_200_OK)

    def patch(self, request, pk):
        pharmacy, error = self._get_owned(request, pk)
        if error:
            return error
        from apps.pharmacies.services import can_write_profile

        if not can_write_profile(self._current_user(request), pharmacy):
            return Response(fail("Accès refusé.", "forbidden"), status.HTTP_403_FORBIDDEN)
        serializer = PharmacyPrivateSerializer(pharmacy, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(ok(serializer.data), status.HTTP_200_OK)

    def delete(self, request, pk):
        pharmacy, error = self._get_owned(request, pk)
        if error:
            return error
        user = self._current_user(request)
        from apps.pharmacies.services import can_write_profile, change_status

        if not can_write_profile(user, pharmacy):
            return Response(fail("Accès refusé.", "forbidden"), status.HTTP_403_FORBIDDEN)
        # Pas de suppression destructive : on clôture l'établissement (§4.2), tracé.
        change_status(pharmacy, Pharmacy.Status.CLOTUREE, reason="Clôture demandée par le pharmacien", actor=user)
        return Response(ok(), status.HTTP_200_OK)


class PharmacyPublicView(APIView):
    """Profil public : whitelist et uniquement les pharmacies validées."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, pk):
        from apps.subscriptions.models import Subscription

        pharmacy = Subscription.objects.publicly_visible_pharmacies().filter(
            pk=pk, status=Pharmacy.Status.VALIDEE
        ).first()
        if pharmacy is None:
            return Response(fail("Ressource introuvable.", "not_found"), status.HTTP_404_NOT_FOUND)
        return Response(ok(PharmacyPublicSerializer(pharmacy).data), status.HTTP_200_OK)


class AdminPharmaciesView(_SessionMixin, APIView):
    """Liste admin : réservée aux superutilisateurs."""

    def get(self, request):
        user = self._current_user(request)
        if user is None or not user.is_authenticated:
            return Response(
                fail("Authentification requise.", "authentication"), status.HTTP_401_UNAUTHORIZED
            )
        if not user.is_staff:
            return Response(fail("Accès refusé.", "forbidden"), status.HTTP_403_FORBIDDEN)
        items = list(Pharmacy.objects.values("id", "name", "status"))
        message = "Aucun pharmacien n'est encore enregistré." if not items else None
        return Response(ok(items, message=message), status.HTTP_200_OK)


class AdminPharmacyStatusView(_SessionMixin, APIView):
    """Transition de statut réservée aux administrateurs, tracée en audit."""

    def patch(self, request, pk):
        user = self._current_user(request)
        if user is None or not user.is_authenticated:
            return Response(
                fail("Authentification requise.", "authentication"), status.HTTP_401_UNAUTHORIZED
            )
        if not user.is_staff:
            return Response(fail("Accès refusé.", "forbidden"), status.HTTP_403_FORBIDDEN)
        pharmacy = Pharmacy.objects.filter(pk=pk).first()
        if pharmacy is None:
            return Response(fail("Ressource introuvable.", "not_found"), status.HTTP_404_NOT_FOUND)
        new_status = request.data.get("status")
        if new_status not in Pharmacy.Status.values:
            return Response(fail("Statut invalide.", "validation"), status.HTTP_400_BAD_REQUEST)
        try:
            from apps.pharmacies.services import change_status

            change_status(
                pharmacy, new_status,
                reason=request.data.get("reason", ""), actor=user,
            )
        except ValueError as exc:
            return Response(fail(str(exc), "validation"), status.HTTP_400_BAD_REQUEST)
        if new_status == Pharmacy.Status.VALIDEE:
            from apps.accounts.notifications import notify_pharmacist_validated

            notify_pharmacist_validated(pharmacy)
        return Response(ok({"id": pharmacy.pk, "status": pharmacy.status}), status.HTTP_200_OK)
