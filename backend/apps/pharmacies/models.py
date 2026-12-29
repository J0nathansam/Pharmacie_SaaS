"""Modèles du domaine pharmacie : établissements, appartenances, audit."""
from django.conf import settings
from django.db import models


class PharmacyManager(models.Manager):
    """Manager exposant uniquement les pharmacies autorisées à être publiques."""

    def publicly_visible(self):
        return self.filter(status=Pharmacy.Status.VALIDEE)


class Pharmacy(models.Model):
    """Établissement pharmaceutique visible publiquement seulement si validé."""

    class Status(models.TextChoices):
        BROUILLON = "brouillon", "Brouillon"
        DEMANDE_SOUMISE = "demande_soumise", "Demande soumise"
        EN_VERIFICATION = "en_verification", "En vérification"
        VALIDEE = "validee", "Validée"
        REFUSEE = "refusee", "Refusée"
        SUSPENDUE = "suspendue", "Suspendue"
        CLOTUREE = "cloturee", "Clôturée"

    name = models.CharField(max_length=200)
    type = models.CharField(max_length=50, blank=True)
    address = models.CharField(max_length=300, blank=True)
    quarter = models.CharField(max_length=100, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    whatsapp = models.CharField(max_length=20, blank=True)
    opening_hour = models.TimeField(null=True, blank=True)
    closing_hour = models.TimeField(null=True, blank=True)
    on_duty = models.BooleanField(default=False)
    show_prices = models.BooleanField(default=False)
    license_number = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.BROUILLON)
    status_reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = PharmacyManager()

    def __str__(self):
        return self.name


class PrescriptionRequest(models.Model):
    """Ordonnance envoyée volontairement par un patient à UNE pharmacie choisie.

    Aucune identité patient, aucun compte : fichier stocké hors webroot, accès
    strictement réservé aux membres de la pharmacie destinataire.
    """

    class Status(models.TextChoices):
        ENVOYEE = "envoyee", "Envoyée"
        LUE = "lue", "Lue"
        TRAITEE = "traitee", "Traitée"

    pharmacy = models.ForeignKey(
        Pharmacy, on_delete=models.CASCADE, related_name="prescriptions"
    )
    file_path = models.CharField(max_length=500)
    original_name = models.CharField(max_length=255)
    mime_type = models.CharField(max_length=50)
    size_bytes = models.PositiveIntegerField()
    note = models.TextField(blank=True)
    # Référence anonyme fournie par le navigateur pour éviter les doubles envois
    # (aucune identité ni IP du patient n'est enregistrée).
    patient_ref = models.CharField(max_length=64, blank=True, db_index=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ENVOYEE)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]


class LicenseDocument(models.Model):
    """Justificatif d'autorisation d'exercer, stocké hors webroot (jamais servi publiquement)."""

    class Status(models.TextChoices):
        SUBMITTED = "soumis", "Soumis"
        APPROVED = "approuve", "Approuvé"
        REJECTED = "rejete", "Rejeté"

    pharmacy = models.OneToOneField(
        Pharmacy, on_delete=models.CASCADE, related_name="license_document"
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    file_path = models.CharField(max_length=500)
    original_name = models.CharField(max_length=255)
    mime_type = models.CharField(max_length=50)
    size_bytes = models.PositiveIntegerField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.SUBMITTED)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="reviewed_licenses",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)


class Membership(models.Model):
    """Lien explicite entre un compte Google et une pharmacie, avec rôle."""

    class Role(models.TextChoices):
        TITULAIRE = "titulaire", "Titulaire"
        GESTIONNAIRE = "gestionnaire_stock", "Gestionnaire de stock"
        LECTURE = "lecture_seule", "Consultation"

    class Status(models.TextChoices):
        INVITE = "invite", "Invité"
        ACCEPTE = "accepte", "Accepté"
        REVOQUE = "revoque", "Révoqué"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="memberships"
    )
    pharmacy = models.ForeignKey(Pharmacy, on_delete=models.CASCADE, related_name="memberships")
    role = models.CharField(max_length=30, choices=Role.choices, default=Role.LECTURE)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.INVITE)
    invited_at = models.DateTimeField(auto_now_add=True)
    accepted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "pharmacy"], name="uniq_membership_user_pharmacy"),
        ]

    @property
    def is_active(self):
        return self.status == self.Status.ACCEPTE


# Le journal d'audit a été déplacé vers apps.audit (table conservée).
# Réexport de compatibilité pour les imports existants.
from apps.audit.models import AuditLog  # noqa: E402,F401
