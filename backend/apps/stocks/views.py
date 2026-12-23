"""Vues de gestion du stock — isolation stricte par pharmacie active."""
from django.contrib.auth import get_user
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.views import fail, ok
from apps.pharmacies.models import AuditLog
from apps.pharmacies.services import active_pharmacy_for
from apps.stocks.imports import parse_preview, verify_preview
from apps.stocks.models import StockItem
from apps.stocks.serializers import StockItemSerializer


class _StockMixin:
    authentication_classes = []
    permission_classes = [AllowAny]

    def _context(self, request):
        user = get_user(request._request)
        if user is None or not user.is_authenticated:
            return None, None, Response(
                fail("Authentification requise.", "authentication"), status.HTTP_401_UNAUTHORIZED
            )
        pharmacy = active_pharmacy_for(user, session=request.session)
        if pharmacy is None:
            return None, None, Response(fail("Aucune pharmacie associée.", "forbidden"), status.HTTP_403_FORBIDDEN)
        return user, pharmacy, None

    def _require_write(self, user, pharmacy):
        """D12 : lecture_seule ne peut pas modifier le stock."""
        from apps.pharmacies.models import Membership

        membership = Membership.objects.filter(
            user=user, pharmacy=pharmacy, status=Membership.Status.ACCEPTE
        ).first()
        if membership is None or membership.role == Membership.Role.LECTURE:
            return Response(fail("Accès en lecture seule.", "forbidden"), status.HTTP_403_FORBIDDEN)
        return None


class StockListView(_StockMixin, APIView):
    def get(self, request):
        _, pharmacy, error = self._context(request)
        if error:
            return error
        items = StockItem.objects.filter(pharmacy=pharmacy).select_related("medicine")
        return Response(ok(StockItemSerializer(items, many=True).data), status.HTTP_200_OK)

    def post(self, request):
        user, pharmacy, error = self._context(request)
        if error:
            return error
        denied = self._require_write(user, pharmacy)
        if denied:
            return denied
        data = {**request.data, "pharmacy_id": pharmacy.pk}
        serializer = StockItemSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        serializer.save(pharmacy=pharmacy, last_confirmed_at=timezone.now())
        return Response(ok(serializer.data), status.HTTP_201_CREATED)


class StockDetailView(_StockMixin, APIView):
    def patch(self, request, pk):
        user, pharmacy, error = self._context(request)
        if error:
            return error
        denied = self._require_write(user, pharmacy)
        if denied:
            return denied
        item = StockItem.objects.filter(pk=pk, pharmacy=pharmacy).first()
        if item is None:
            return Response(fail("Ressource introuvable.", "not_found"), status.HTTP_404_NOT_FOUND)
        serializer = StockItemSerializer(item, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save(last_confirmed_at=timezone.now(), confirmed_by=user)
        return Response(ok(serializer.data), status.HTTP_200_OK)

    def delete(self, request, pk):
        user, pharmacy, error = self._context(request)
        if error:
            return error
        denied = self._require_write(user, pharmacy)
        if denied:
            return denied
        item = StockItem.objects.filter(pk=pk, pharmacy=pharmacy).first()
        if item is None:
            return Response(fail("Ressource introuvable.", "not_found"), status.HTTP_404_NOT_FOUND)
        item.delete()
        return Response(ok({"deleted": pk}), status.HTTP_200_OK)


class StockConfirmAllView(_StockMixin, APIView):
    def post(self, request):
        user, pharmacy, error = self._context(request)
        if error:
            return error
        denied = self._require_write(user, pharmacy)
        if denied:
            return denied
        now = timezone.now()
        count = StockItem.objects.filter(pharmacy=pharmacy).update(
            last_confirmed_at=now, confirmed_by=user, updated_at=now
        )
        AuditLog.objects.create(
            actor=user, action="stock_confirm_all", object_type="pharmacy",
            object_id=str(pharmacy.pk), result=f"{count} lignes confirmées",
        )
        return Response(ok({"count": count, "confirmed_at": now}), status.HTTP_200_OK)


class StockImportPreviewView(_StockMixin, APIView):
    def post(self, request):
        user, pharmacy, error = self._context(request)
        if error:
            return error
        denied = self._require_write(user, pharmacy)
        if denied:
            return denied
        uploaded = request.FILES.get("file")
        if uploaded is None:
            return Response(fail("Fichier requis.", "validation"), status.HTTP_400_BAD_REQUEST)
        preview, error_message = parse_preview(uploaded)
        if error_message:
            return Response(fail(error_message, "validation"), status.HTTP_400_BAD_REQUEST)
        return Response(ok(preview), status.HTTP_200_OK)


class StockImportApplyView(_StockMixin, APIView):
    def post(self, request):
        user, pharmacy, error = self._context(request)
        if error:
            return error
        denied = self._require_write(user, pharmacy)
        if denied:
            return denied
        preview = request.data.get("preview")
        if not isinstance(preview, dict) or not verify_preview(preview):
            return Response(fail("Aperçu invalide ou modifié.", "validation"), status.HTTP_400_BAD_REQUEST)
        now = timezone.now()
        count = 0
        for row in preview.get("rows", []):
            item, _ = StockItem.objects.update_or_create(
                pharmacy=pharmacy, medicine_id=row["medicine_id"],
                defaults={
                    "available": row["available"], "price_bif": row.get("price_bif"),
                    "last_confirmed_at": now, "confirmed_by": user,
                },
            )
            count += 1
        AuditLog.objects.create(
            actor=user, action="stock_import", object_type="pharmacy",
            object_id=str(pharmacy.pk), result=f"{count} lignes importées",
        )
        return Response(ok({"imported": count}), status.HTTP_200_OK)
