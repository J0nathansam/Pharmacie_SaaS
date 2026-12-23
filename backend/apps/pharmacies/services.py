"""Services métier des pharmacies : transitions de statut et pharmacie active."""
from apps.pharmacies.models import AuditLog, Membership, Pharmacy


def change_status(pharmacy, new_status, reason="", actor=None):
    """Applique une transition de statut tracée dans le journal d'audit."""
    needs_reason = new_status in (Pharmacy.Status.REFUSEE, Pharmacy.Status.SUSPENDUE)
    if needs_reason and not reason:
        raise ValueError("Un motif est obligatoire pour un refus ou une suspension.")
    old_status = pharmacy.status
    pharmacy.status = new_status
    pharmacy.status_reason = reason
    pharmacy.save(update_fields=["status", "status_reason", "updated_at"])
    if new_status == Pharmacy.Status.VALIDEE:
        # Les 10 jours gratuits commencent uniquement lorsque l'admin valide
        # l'inscription (jamais avant, même si le stock est déjà saisi).
        from datetime import timedelta
        from django.utils import timezone
        from apps.subscriptions.models import Subscription

        now = timezone.now()
        pending = Subscription.objects.filter(
            pharmacy=pharmacy, status=Subscription.Status.PENDING
        ).order_by("-created_at").first()
        if pending is not None:
            pending.starts_at = now
            pending.ends_at = now + timedelta(days=pending.plan.duration_days)
            pending.status = Subscription.Status.ACTIVE
            pending.save(update_fields=["starts_at", "ends_at", "status", "updated_at"])
    AuditLog.objects.create(
        actor=actor,
        action="status_change",
        object_type="pharmacy",
        object_id=str(pharmacy.pk),
        result=f"{old_status}->{new_status}",
        reason=reason,
    )
    return pharmacy


WRITE_ROLES = (Membership.Role.TITULAIRE, Membership.Role.GESTIONNAIRE)


def can_write_profile(user, pharmacy):
    """Seuls titulaire et gestionnaire peuvent modifier le profil ou clôturer."""
    return Membership.objects.filter(
        user=user, pharmacy=pharmacy,
        status=Membership.Status.ACCEPTE,
        role__in=WRITE_ROLES,
    ).exists()


def active_pharmacy_for(user, session=None):
    """Résout la pharmacie active depuis les memberships acceptés.

    Un `active_pharmacy_id` peut être fourni par la session, jamais par le client :
    il est toujours vérifié contre les memberships de l'utilisateur.
    """
    memberships = Membership.objects.filter(
        user=user, status=Membership.Status.ACCEPTE
    ).select_related("pharmacy").order_by("pk")
    if not memberships.exists():
        return None
    if session:
        requested = session.get("active_pharmacy_id")
        if requested:
            match = next((m for m in memberships if m.pharmacy_id == requested), None)
            if match:
                return match.pharmacy
    return memberships.first().pharmacy
