"""Modèles de comptes — authentification Google uniquement, sans mot de passe."""
import hashlib
import secrets
from datetime import timedelta

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone


class UserManager(BaseUserManager):
    """Manager de users Google-only : aucun mot de passe n'est accepté ni stocké."""

    use_in_migrations = True

    def create_user(self, email, google_sub, full_name="", **extra_fields):
        if not email:
            raise ValueError("Un email est obligatoire.")
        if not google_sub:
            raise ValueError("Un identifiant Google (sub) est obligatoire.")
        email = self.normalize_email(email)
        user = self.model(
            email=email,
            google_sub=google_sub,
            full_name=full_name,
            **extra_fields,
        )
        user.save(using=self._db)
        return user

    def create_superuser(self, email, google_sub, full_name="", **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if not extra_fields.get("is_staff") or not extra_fields.get("is_superuser"):
            raise ValueError("Un superutilisateur doit avoir is_staff et is_superuser.")
        return self.create_user(email, google_sub, full_name, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """Utilisateur identifié par Google. Aucun champ `password`."""

    password = None

    email = models.EmailField()
    google_sub = models.CharField(max_length=255, unique=True)
    full_name = models.CharField(max_length=255, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    class Meta:
        # Pas d'unicité sur email : §6.1 interdit de fusionner deux comptes Google
        # sur la seule base de l'email. L'identité est `google_sub`.
        indexes = [models.Index(Lower("email"), name="idx_user_email_ci")]

    def __str__(self):
        return self.email

    def set_password(self, raw_password):
        raise NotImplementedError("L'authentification par mot de passe est désactivée.")

    def check_password(self, raw_password):
        return False

    def has_usable_password(self):
        return False

    def set_unusable_password(self):
        """No-op : le mot de passe n'existe pas."""

    def get_session_auth_hash(self):
        """Dérive du `sub` Google plutôt que du champ `password` inexistant."""
        from django.core.signing import salted_hmac

        return salted_hmac(
            "pharmacie.auth.session", f"{self.pk}:{self.google_sub}"
        ).hexdigest()


class AccountRecoveryTokenManager(models.Manager):
    """Crée des tokens de récupération dont seul le hash est stocké."""

    def create_for_user(self, user, raw_token=None, ttl_minutes=30):
        raw = raw_token or secrets.token_urlsafe(32)
        token = self.model(
            user=user,
            token_hash=hashlib.sha256(raw.encode("utf-8")).hexdigest(),
            expires_at=timezone.now() + timedelta(minutes=ttl_minutes),
        )
        token.save(using=self.db)
        return token

    def find_valid(self, raw_token):
        digest = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        return self.filter(
            token_hash=digest, used_at__isnull=True, expires_at__gt=timezone.now()
        ).first()


class AccountRecoveryToken(models.Model):
    """Lien de récupération de compte — remplace le reset de mot de passe."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="recovery_tokens")
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = AccountRecoveryTokenManager()
