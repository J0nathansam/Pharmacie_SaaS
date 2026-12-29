"""Ordonnances envoyées par un patient à une pharmacie choisie.

- Aucune donnée d'identité patient, aucun compte requis.
- Fichier stocké hors webroot, servi uniquement aux membres de la pharmacie.
"""
from django.contrib.auth import get_user
from django.core.exceptions import ValidationError
from django.http import FileResponse
from django.utils import timezone
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.views import fail, ok
from apps.pharmacies.license_files import validate_and_save
from apps.pharmacies.models import AuditLog, Pharmacy, PrescriptionRequest
from apps.pharmacies.services import active_pharmacy_for, can_write_profile
from apps.subscriptions.models import Subscription


class PrescriptionSendView(APIView):
    """Patient : envoie son ordonnance à UNE pharmacie validée et visible."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_scope = "prescription"
    throttle_classes = [ScopedRateThrottle]

    def post(self, request):
        try:
            pharmacy_id = int(request.data.get("pharmacy_id"))
        except (TypeError, ValueError):
            return Response(fail("Pharmacie invalide.", "validation"), status=400)
        pharmacy = Pharmacy.objects.filter(
            pk=pharmacy_id, status=Pharmacy.Status.VALIDEE
        ).first()
        if pharmacy is None or not Subscription.objects.is_publicly_visible(pharmacy):
            return Response(fail("Pharmacie introuvable.", "not_found"), status=404)
        note = (request.data.get("note") or "").strip()[:1000]
        # Référence anonyme anti-doublon (jamais d'identité patient).
        raw_ref = str(request.data.get("reference") or "").strip()
        import hashlib
        patient_ref = hashlib.sha256(
            f"{pharmacy.pk}:{raw_ref}".encode("utf-8")
        ).hexdigest()[:64]
        from datetime import timedelta

        now = timezone.now()
        # 1) Verrou anti-clics multiples : aucune ordonnance à la même pharmacie
        #    dans les 60 secondes, même avec un fichier différent.
        if PrescriptionRequest.objects.filter(
            pharmacy=pharmacy, created_at__gte=now - timedelta(seconds=60)
        ).exists():
            return Response(
                fail("Ordonnance déjà envoyée à l'instant. Patientez un peu avant de réessayer.", "already_sent"),
                status=409,
            )
        # 2) Fenêtre de 4 h pour la même référence (même fichier) : évite les doublons.
        if PrescriptionRequest.objects.filter(
            pharmacy=pharmacy, patient_ref=patient_ref,
            created_at__gte=now - timedelta(hours=4),
        ).exists():
            return Response(
                fail(
                    "Votre ordonnance a déjà été envoyée à cette pharmacie. "
                    "Vous pourrez en envoyer une nouvelle dans quelques heures.",
                    "already_sent",
                ),
                status=409,
            )
        # Écriture disque uniquement après les verrous : aucun fichier orphelin sur 409.
        try:
            path, name, mime, size = validate_and_save(
                request.FILES.get("file"), pharmacy.pk,
                prefix="ordonnance",
                required_message="Joignez votre ordonnance (PDF, JPEG ou PNG).",
            )
        except ValidationError as exc:
            return Response(fail("; ".join(exc.messages), "validation"), status=400)
        doc = PrescriptionRequest.objects.create(
            pharmacy=pharmacy, file_path=path, original_name=name,
            mime_type=mime, size_bytes=size, note=note, patient_ref=patient_ref,
        )
        AuditLog.objects.create(
            action="prescription_sent", object_type="pharmacy",
            object_id=str(pharmacy.pk), result=f"ordonnance #{doc.pk}",
        )
        return Response(
            ok({"id": doc.pk, "pharmacy": pharmacy.name, "cooldown_hours": 4}), status=201
        )


class PrescriptionStatusView(APIView):
    """Patient : état de son ordonnance pour une pharmacie (sans identité)."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_scope = "prescription_status"
    throttle_classes = [ScopedRateThrottle]

    def get(self, request):
        try:
            pharmacy_id = int(request.query_params.get("pharmacy_id"))
        except (TypeError, ValueError):
            return Response(fail("Pharmacie invalide.", "validation"), status=400)
        ref = (request.query_params.get("reference") or "").strip()
        import hashlib
        patient_ref = hashlib.sha256(f"{pharmacy_id}:{ref}".encode("utf-8")).hexdigest()[:64]
        doc = PrescriptionRequest.objects.filter(
            pharmacy_id=pharmacy_id, patient_ref=patient_ref
        ).order_by("-created_at").first()
        # Jamais d'original_name : un nom de fichier peut contenir une identité.
        return Response(ok({
            "status": doc.status if doc else None,
            "created_at": doc.created_at.isoformat() if doc and doc.created_at else None,
        }), status=200)


class _PharmacyScoped:
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_scope = "admin"
    throttle_classes = [ScopedRateThrottle]

    def _context(self, request):
        user = get_user(request._request)
        if user is None or not user.is_authenticated:
            return None, None, Response(fail("Authentification requise.", "authentication"), status=401)
        pharmacy = active_pharmacy_for(user, session=request.session)
        if pharmacy is None:
            return None, None, Response(fail("Aucune pharmacie associée.", "forbidden"), status=403)
        return user, pharmacy, None


class PrescriptionListView(_PharmacyScoped, APIView):
    """Pharmacien : liste des ordonnances envoyées à SA pharmacie uniquement."""

    def get(self, request):
        _, pharmacy, error = self._context(request)
        if error:
            return error
        docs = PrescriptionRequest.objects.filter(pharmacy=pharmacy)
        return Response(ok([
            {
                "id": d.pk, "original_name": d.original_name, "mime_type": d.mime_type,
                "note": d.note, "status": d.status,
                "created_at": d.created_at.isoformat() if d.created_at else None,
            }
            for d in docs
        ]), status=200)


class PrescriptionFileView(_PharmacyScoped, APIView):
    """Pharmacien : télécharger une ordonnance de SA pharmacie uniquement."""

    def get(self, request, pk):
        _, pharmacy, error = self._context(request)
        if error:
            return error
        doc = PrescriptionRequest.objects.filter(pk=pk, pharmacy=pharmacy).first()
        if doc is None:
            return Response(fail("Ressource introuvable.", "not_found"), status=404)
        try:
            fh = open(doc.file_path, "rb")
        except OSError:
            return Response(fail("Fichier indisponible.", "not_found"), status=404)
        resp = FileResponse(fh, content_type=doc.mime_type, as_attachment=False, filename=doc.original_name)
        resp["Cache-Control"] = "private, no-store"
        return resp


class PrescriptionReviewView(_PharmacyScoped, APIView):
    """Pharmacien : marquer une ordonnance comme lue ou traitée."""

    def patch(self, request, pk):
        user, pharmacy, error = self._context(request)
        if error:
            return error
        if not can_write_profile(user, pharmacy):
            return Response(fail("Accès en lecture seule.", "forbidden"), status=403)
        doc = PrescriptionRequest.objects.filter(pk=pk, pharmacy=pharmacy).first()
        if doc is None:
            return Response(fail("Ressource introuvable.", "not_found"), status=404)
        status = request.data.get("status")
        if status not in (PrescriptionRequest.Status.LUE, PrescriptionRequest.Status.TRAITEE):
            return Response(fail("Statut invalide.", "validation"), status=400)
        doc.status = status
        if status == PrescriptionRequest.Status.LUE and doc.read_at is None:
            doc.read_at = timezone.now()
        doc.save(update_fields=["status", "read_at"])
        return Response(ok({"id": doc.pk, "status": doc.status}), status=200)
