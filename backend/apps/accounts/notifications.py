"""Notifications email admin et pharmacien (via le backend Resend en prod)."""
import logging

from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


def _send(subject, message, recipient):
    """Envoi tolerant : une panne email ne bloque jamais la requete metier."""
    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient],
            fail_silently=True,
        )
    except Exception:
        logger.exception("Notification email echouee: %s", subject)


def notify_admin_new_pharmacy(pharmacy):
    """Previent l'admin qu'une nouvelle pharmacie attend validation."""
    owner = pharmacy.memberships.filter(
        role="titulaire"
    ).select_related("user").first()
    owner_email = owner.user.email if owner else "non renseigne"
    _send(
        subject="[Pharmacie SaaS] Nouvelle demande d'inscription",
        message=(
            f"Pharmacie : {pharmacy.name}\n"
            f"Responsable : {owner_email}\n"
            f"Adresse : {pharmacy.address}\n"
            f"Statut : {pharmacy.status}\n"
            "Connectez-vous a l'espace administration pour la verifier."
        ),
        recipient=settings.ADMIN_NOTIFICATION_EMAIL,
    )


def notify_admin_new_payment(payment):
    """Previent l'admin qu'un nouveau paiement attend verification."""
    pharmacy = payment.subscription.pharmacy
    _send(
        subject="[Pharmacie SaaS] Nouveau paiement a verifier",
        message=(
            f"Pharmacie : {pharmacy.name}\n"
            f"Montant : {payment.amount_bif} FBu\n"
            f"Reference : {payment.reference}\n"
            f"Methode : {payment.method}\n"
            "Connectez-vous a l'espace administration pour le valider."
        ),
        recipient=settings.ADMIN_NOTIFICATION_EMAIL,
    )


def notify_pharmacist_validated(pharmacy):
    """Previent le responsable que sa pharmacie est desormais publique."""
    owner = pharmacy.memberships.filter(
        role="titulaire"
    ).select_related("user").first()
    if not owner:
        return
    _send(
        subject="[Pharmacie SaaS] Votre pharmacie est validee",
        message=(
            f"Bonjour,\n\nVotre pharmacie « {pharmacy.name} » a ete validee. "
            "Elle est desormais visible dans les resultats de recherche.\n\n"
            "L'equipe Pharmacie SaaS"
        ),
        recipient=owner.user.email,
    )
