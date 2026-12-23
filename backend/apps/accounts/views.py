"""Vues d'authentification Google-only et de récupération de compte."""
from django.contrib.auth import get_user, login, logout
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.models import AccountRecoveryToken, User
from apps.accounts.serializers import (
    GoogleLoginSerializer,
    RecoverConfirmSerializer,
    RecoverSerializer,
    UserSerializer,
)
from apps.accounts.services import (
    InvalidGoogleToken,
    create_recovery_token,
    get_email_sender,
    verify_google_token,
)
from apps.accounts.throttling import EmailRateThrottle


def ok(data=None, message=None):
    """Enveloppe de réponse uniforme {success, data, error, meta}.

    Une liste vide doit rester [] (pas {}), sinon les listes admin/search
    deviennent inexploitables cote frontend. Un message explicite peut etre
    fourni dans meta quand une liste est vide.
    """
    if data is None:
        data = {}
    meta = {"message": message} if message else {}
    return {"success": True, "data": data, "error": None, "meta": meta}


def fail(message, code="error"):
    return {"success": False, "data": None, "error": {"code": code, "message": message}, "meta": {}}


class GoogleLoginView(APIView):
    """Seule porte d'entrée : Google vérifie l'identité, le backend gère les droits."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_scope = "auth"
    throttle_classes = [ScopedRateThrottle]

    def post(self, request):
        serializer = GoogleLoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(fail("id_token requis.", "validation"), status=status.HTTP_400_BAD_REQUEST)
        try:
            claims = verify_google_token(serializer.validated_data["id_token"])
        except InvalidGoogleToken as exc:
            return Response(fail("Jeton Google invalide.", "invalid_token"), status=status.HTTP_401_UNAUTHORIZED)
        except Exception:
            # Erreur inattendue : ne pas la masquer en 401 (la revue TDD l'a signalé).
            raise

        # Les claims peuvent être un dataclass (prod) ou un dict (tests/mocks).
        get = claims.get if isinstance(claims, dict) else lambda key, default=None: getattr(claims, key, default)
        sub = get("sub")
        user = User.objects.filter(google_sub=sub).first()
        if user is None:
            user = User.objects.create_user(
                email=get("email"),
                google_sub=sub,
                full_name=get("name", "") or get("full_name", ""),
            )
        user.backend = "apps.accounts.backends.GoogleOIDCBackend"
        # `login()` attend l'HttpRequest sous-jacent pour écrire le cookie de session.
        login(request._request, user)
        return Response(ok(UserSerializer(user).data), status=status.HTTP_200_OK)


class LogoutView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        # `authentication_classes = []` : on lit l'utilisateur depuis la session
        # (plutôt que `request.user`, qui reste AnonymousUser quand DRF n'authentifie pas).
        user = get_user(request._request)
        if user is None or not user.is_authenticated:
            return Response(fail("Authentification requise.", "authentication"), status=status.HTTP_401_UNAUTHORIZED)
        logout(request._request)
        return Response(ok(), status=status.HTTP_200_OK)


class MeView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        user = get_user(request._request)
        if user is None or not user.is_authenticated:
            return Response(fail("Authentification requise.", "authentication"), status=status.HTTP_401_UNAUTHORIZED)
        # Import local pour éviter un cycle accounts.views <-> pharmacies.services.
        from apps.pharmacies.serializers import PharmacyPrivateSerializer
        from apps.pharmacies.services import active_pharmacy_for

        data = UserSerializer(user).data
        pharmacy = active_pharmacy_for(user, session=request.session)
        data["pharmacy"] = PharmacyPrivateSerializer(pharmacy).data if pharmacy else None
        return Response(ok(data), status=status.HTTP_200_OK)


class RecoverView(APIView):
    """Récupération silencieuse : réponse identique dans tous les cas."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [EmailRateThrottle]

    _RESPONSE = ok()

    def post(self, request):
        serializer = RecoverSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        if email:
            user = User.objects.filter(email__iexact=email).first()
            if user is not None:
                token, raw = create_recovery_token(user)
                link = f"/api/v1/auth/recover/confirm/?token={raw}"
                get_email_sender().send_recovery(user.email, link)
        return Response(self._RESPONSE, status=status.HTTP_202_ACCEPTED)


class RecoverConfirmView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = RecoverConfirmSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(fail("Token requis.", "validation"), status=status.HTTP_400_BAD_REQUEST)
        raw = serializer.validated_data["token"]
        token = AccountRecoveryToken.objects.find_valid(raw)
        if token is None:
            return Response(fail("Lien invalide ou expiré.", "invalid_token"), status=status.HTTP_400_BAD_REQUEST)
        token.used_at = timezone.now()
        token.save(update_fields=["used_at"])
        return Response(ok(), status=status.HTTP_202_ACCEPTED)
