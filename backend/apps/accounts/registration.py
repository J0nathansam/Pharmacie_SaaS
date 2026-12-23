"""Inscriptions : demande d'inscription pharmacie et bootstrap administrateur."""
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.serializers import UserSerializer
from apps.accounts.views import fail, ok
from apps.accounts.validators import validate_pharmacist_email
from apps.pharmacies.models import Membership, Pharmacy
from apps.subscriptions.models import Plan, Subscription


class PharmacyRegistrationView(APIView):
    """Crée une pharmacie en brouillon + son responsable (membership titulaire)."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_scope = "register"
    throttle_classes = [ScopedRateThrottle]

    def post(self, request):
        from django.conf import settings
        from django.contrib.auth import get_user
        from django.db import transaction
        from apps.accounts.serializers import PharmacyRegistrationSerializer

        serializer = PharmacyRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        name = data["pharmacy_name"]

        # Session Django déjà ouverte par le callback Google : source de vérité.
        session_user = get_user(request._request)
        if session_user is not None and session_user.is_authenticated:
            existing = session_user
            sub = existing.google_sub
            created = False
        elif settings.DEBUG:
            # Developpement uniquement : le sub est fourni (tests locaux).
            try:
                email = validate_pharmacist_email(data.get("email", ""))
            except ValueError:
                return Response(fail("Adresse email invalide.", "validation"), status=400)
            sub = (data.get("google_sub") or "").strip()
            if not sub:
                return Response(fail("google_sub requis.", "validation"), status=400)
            existing = User.objects.filter(google_sub=sub).first()
            created = existing is None
        else:
            # En production, l'inscription exige une session Google ouverte.
            return Response(
                fail("Connectez-vous avec Google avant d'inscrire votre pharmacie.", "authentication"),
                status=401,
            )

        if existing is not None and Membership.objects.filter(
            user=existing, status=Membership.Status.ACCEPTE
        ).exists():
            if Pharmacy.objects.filter(name=name, memberships__user=existing).exists():
                return Response(ok({"google_sub": sub, "already_registered": True}), status=200)
            return Response(
                fail("Ce compte est déjà rattaché à une pharmacie.", "already_registered"),
                status=409,
            )
        if existing is None:
            existing = User.objects.create_user(
                email=email, google_sub=sub, full_name=data.get("full_name", "")
            )
        with transaction.atomic():
            pharmacy = Pharmacy.objects.create(
                name=name,
                address=data.get("address", ""),
                quarter=data.get("quarter", ""),
                phone=data.get("phone", ""),
                whatsapp=data.get("whatsapp", ""),
                opening_hour=data.get("opening_hour"),
                closing_hour=data.get("closing_hour"),
                on_duty=data.get("on_duty", False),
                show_prices=data.get("show_prices", False),
                license_number=data["license_number"],
                latitude=data.get("latitude"),
                longitude=data.get("longitude"),
                status=Pharmacy.Status.BROUILLON,
            )
            Membership.objects.create(
                user=existing, pharmacy=pharmacy,
                role=Membership.Role.TITULAIRE, status=Membership.Status.ACCEPTE,
            )
            plan, _ = Plan.objects.get_or_create(
                code="pilote", defaults={"price_bif": 0, "duration_days": 10}
            )
            plan.duration_days = 10
            plan.save(update_fields=["duration_days"])
            from datetime import timedelta
            from django.utils import timezone

            # Le pilote gratuit de 10 jours ne démarre qu'à la validation de
            # l'inscription par l'administration (change_status -> VALIDEE).
            Subscription.objects.create(
                pharmacy=pharmacy, plan=plan,
                starts_at=timezone.now() + timedelta(days=3650),
                ends_at=timezone.now() + timedelta(days=3660),
                status=Subscription.Status.PENDING,
            )
            from apps.catalog.defaults import ensure_default_stock

            ensure_default_stock(pharmacy, existing)
            from apps.pharmacies.models import AuditLog

            AuditLog.objects.create(
                actor=existing, action="pharmacy_created", object_type="pharmacy",
                object_id=str(pharmacy.pk), result=pharmacy.status,
                reason=f"licence={pharmacy.license_number}",
            )
        from apps.accounts.notifications import notify_admin_new_pharmacy

        notify_admin_new_pharmacy(pharmacy)
        # La session retient la pharmacie fraîchement créée comme active.
        request.session["active_pharmacy_id"] = pharmacy.pk
        payload = {
            "user": UserSerializer(existing).data,
            "pharmacy_id": pharmacy.pk,
            "status": pharmacy.status,
        }
        return Response(ok(payload), status=201 if created else 200)


class PharmacyLicenseUploadView(APIView):
    """Dépôt du justificatif d'autorisation d'exercer pour sa propre pharmacie."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_scope = "register"
    throttle_classes = [ScopedRateThrottle]

    def post(self, request):
        from django.contrib.auth import get_user
        from django.core.exceptions import ValidationError
        from apps.pharmacies.license_files import validate_and_save
        from apps.pharmacies.models import AuditLog, LicenseDocument
        from apps.pharmacies.services import active_pharmacy_for

        user = get_user(request._request)
        if user is None or not user.is_authenticated:
            return Response(fail("Authentification requise.", "authentication"), status=401)
        pharmacy = active_pharmacy_for(user, session=request.session)
        if pharmacy is None:
            return Response(fail("Aucune pharmacie associée.", "forbidden"), status=403)
        try:
            path, name, mime, size = validate_and_save(request.FILES.get("file"), pharmacy.pk)
        except ValidationError as exc:
            return Response(fail("; ".join(exc.messages), "validation"), status=400)
        doc, _ = LicenseDocument.objects.update_or_create(
            pharmacy=pharmacy,
            defaults={
                "uploaded_by": user, "file_path": path, "original_name": name,
                "mime_type": mime, "size_bytes": size, "status": LicenseDocument.Status.SUBMITTED,
            },
        )
        AuditLog.objects.create(
            actor=user, action="license_uploaded", object_type="pharmacy",
            object_id=str(pharmacy.pk), result=doc.status,
            reason=f"{mime} ({size} o) — {name}",
        )
        return Response(ok({"pharmacy_id": pharmacy.pk, "status": doc.status}), status=201)


class AdminCreateView(APIView):
    """Bootstrap d'un compte administrateur (à désactiver hors développement)."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        from django.conf import settings

        if not settings.DEBUG:
            return Response(fail("Endpoint désactivé en production.", "forbidden"), status=403)
        email = request.data.get("email", "")
        sub = request.data.get("google_sub", "")
        try:
            email = validate_pharmacist_email(email)
        except ValueError:
            return Response(fail("Adresse email invalide.", "validation"), status=400)
        if not sub:
            return Response(fail("google_sub requis.", "validation"), status=400)
        user, _ = User.objects.get_or_create(
            google_sub=sub,
            defaults={
                "email": email,
                "is_staff": bool(request.data.get("is_staff", False)),
                "is_superuser": bool(request.data.get("is_staff", False)),
            },
        )
        return Response(ok(UserSerializer(user).data), status=201)
