"""Inscriptions : demande d'inscription pharmacie et bootstrap administrateur."""
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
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

    def post(self, request):
        from django.conf import settings
        from django.contrib.auth import get_user
        from apps.accounts.services import InvalidGoogleToken, verify_google_token

        data = request.data
        name = (data.get("pharmacy_name") or data.get("name") or "").strip()
        if not name:
            return Response(fail("pharmacy_name requis.", "validation"), status=400)

        # Session Django déjà ouverte par le callback Google : source de vérité.
        session_user = get_user(request._request)
        if session_user is not None and session_user.is_authenticated:
            existing = session_user
            sub = existing.google_sub
            email = existing.email
            created = False
        elif settings.DEBUG:
            # Developpement : le sub est fourni (tests locaux, sans Google).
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
            # Production sans session : l'email est d'abord valide, puis
            # l'identite est verifiee par le jeton Google (jamais par le client).
            try:
                validate_pharmacist_email(data.get("email", ""))
            except ValueError:
                return Response(fail("Adresse email invalide.", "validation"), status=400)
            id_token = data.get("id_token", "")
            try:
                claims = verify_google_token(id_token)
            except InvalidGoogleToken:
                return Response(fail("Jeton Google invalide.", "invalid_token"), status=401)
            sub = claims.sub
            email = claims.email
            existing = User.objects.filter(google_sub=sub).first()
            created = existing is None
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
        pharmacy = Pharmacy.objects.create(
            name=name,
            address=data.get("address", ""),
            quarter=data.get("quarter", ""),
            phone=data.get("phone", ""),
            whatsapp=data.get("whatsapp", ""),
            opening_hour=data.get("opening_hour") or None,
            closing_hour=data.get("closing_hour") or None,
            on_duty=bool(data.get("on_duty", False)),
            show_prices=bool(data.get("show_prices", False)),
            license_number=data.get("license_number", ""),
            status=Pharmacy.Status.BROUILLON,
        )
        Membership.objects.create(
            user=existing, pharmacy=pharmacy,
            role=Membership.Role.TITULAIRE, status=Membership.Status.ACCEPTE,
        )
        from apps.accounts.notifications import notify_admin_new_pharmacy

        notify_admin_new_pharmacy(pharmacy)
        plan, _ = Plan.objects.get_or_create(
            code="pilote", defaults={"price_bif": 0, "duration_days": 10}
        )
        from django.utils import timezone
        from datetime import timedelta

        Subscription.objects.create(
            pharmacy=pharmacy, plan=plan,
            starts_at=timezone.now(), ends_at=timezone.now() + timedelta(days=plan.duration_days),
            status=Subscription.Status.ACTIVE,
        )
        # La session retient la pharmacie fraîchement créée comme active.
        request.session["active_pharmacy_id"] = pharmacy.pk
        payload = {
            "user": UserSerializer(existing).data,
            "pharmacy_id": pharmacy.pk,
            "status": pharmacy.status,
        }
        return Response(ok(payload), status=201 if created else 200)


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
