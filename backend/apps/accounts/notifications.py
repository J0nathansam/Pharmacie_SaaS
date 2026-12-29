"""Notifications email admin et pharmacien (via le backend Resend en prod)."""
import logging

from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


def _send(subject, message, recipient):
    """Envoi tolerant : une panne email ne bloque jamais la requete metier.

    Renvoie True si au moins un message a ete envoye, False sinon.
    """
    try:
        sent = send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient],
            fail_silently=False,
        )
        if not sent:
            logger.error("Notification email non envoyee (0 message): %s", subject)
        return bool(sent)
    except Exception:
        logger.exception("Notification email echouee: %s", subject)
        return False


def notify_admin_new_pharmacy(pharmacy):
    """Previent l'admin qu'une nouvelle pharmacie attend validation."""
    owner = pharmacy.memberships.filter(
        role="titulaire"
    ).select_related("user").first()
    owner_email = owner.user.email if owner else "non renseigne"
    return _send(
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
    return _send(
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


def notify_admin_deletion_request(name, license_number, reason, owner_email):
    """Informe l'admin qu'un pharmacien a supprimé sa pharmacie (pour nettoyage)."""
    return _send(
        subject="[Pharmacie SaaS] Pharmacie supprimée par son responsable",
        message=(
            f"Pharmacie supprimée : {name}\n"
            f"Numéro d'autorisation : {license_number}\n"
            f"Responsable : {owner_email or 'non renseigné'}\n"
            f"Motif : {reason}\n"
            "Toutes les données liées (stock, abonnement, paiements, ordonnances, "
            "justificatif) ont été supprimées. Aucune action de validation n'est requise."
        ),
        recipient=settings.ADMIN_NOTIFICATION_EMAIL,
    )


def notify_pharmacist_expiry(pharmacy, days_left, price_bif, grace_days=7):
    """Rappel d'échéance : invite le pharmacien à renouveler avant masquage."""
    owner = pharmacy.memberships.filter(
        role="titulaire"
    ).select_related("user").first()
    if not owner:
        logger.warning("Rappel d'échéance ignoré : aucun titulaire pour %s", pharmacy.name)
        return False
    return _send(
        subject="[Pharmacie SaaS] Votre abonnement arrive à échéance",
        message=(
            f"Bonjour,\n\nL'abonnement de « {pharmacy.name} » expire dans "
            f"{days_left} jour(s). Passé ce délai, une période de grâce de "
            f"{grace_days} jours s'applique, puis votre profil sera masqué des résultats.\n\n"
            f"Pour renouveler, connectez-vous à votre espace et déclarez votre "
            f"paiement de {price_bif} FBu. Le montant est pré-rempli selon la "
            f"formule choisie (mensuel ou annuel).\n\n"
            "L'équipe Pharmacie SaaS"
        ),
        recipient=owner.user.email,
    )


def notify_pharmacist_validated(pharmacy):
    """Previent le responsable que sa pharmacie est desormais publique."""
    owner = pharmacy.memberships.filter(
        role="titulaire"
    ).select_related("user").first()
    if not owner:
        logger.warning("Rappel d'échéance ignoré : aucun titulaire pour %s", pharmacy.name)
        return False
    return _send(
        subject="[Pharmacie SaaS] Votre pharmacie est validee",
        message=(
            f"Bonjour,\n\nVotre pharmacie « {pharmacy.name} » a ete validee. "
            "Elle est desormais visible dans les resultats de recherche.\n\n"
            "L'equipe Pharmacie SaaS"
        ),
        recipient=owner.user.email,
    )
