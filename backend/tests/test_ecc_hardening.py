"""Tests de non-régression ECC : ID uniques, contrat d'inscription, rôles, callback."""
import re
from unittest.mock import patch

import pytest
from django.core import mail
from django.test import Client, override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.accounts.services import GoogleClaims
from apps.pharmacies.models import AuditLog, Membership, Pharmacy
from apps.subscriptions.models import Subscription

pytestmark = pytest.mark.django_db


def test_no_duplicate_ids_in_espace_template(client):
    """Régression CRITICAL : #rf (formulaire inscription) vs #rf (référence paiement)."""
    html = client.get(reverse("frontend-espace")).content.decode()
    ids = re.findall(r'id="([^"]+)"', html)
    assert len(ids) == len(set(ids)), [i for i in ids if ids.count(i) > 1]
    assert 'id="rf-inscription"' in html
    assert 'id="rf"' in html  # champ référence du paiement


def test_production_callback_new_user_and_full_registration():
    """Flux complet DEBUG=False : Google (name réel) → session → inscription 10 j → audit."""
    claims = GoogleClaims(
        sub="sub-new-pharma", email="jean@pharma.bi",
        full_name="Jean Dupont", email_verified=True,
    )
    with override_settings(DEBUG=False):
        with patch("apps.accounts.oauth_views.verify_google_token", return_value=claims):
            response = Client().post(
                reverse("auth-google-callback"), {"credential": "fake"}
            )
        assert response.status_code == 302
        assert response["Location"] == "/espace-pharmacie/"
        user = User.objects.get(google_sub="sub-new-pharma")
        assert user.full_name == "Jean Dupont"

        c = Client()
        c.force_login(user, backend="apps.accounts.backends.GoogleOIDCBackend")
        res = c.post(reverse("auth-register-pharmacy"), {
            "pharmacy_name": "Pharmacie Jean",
            "address": "Bujumbura", "quarter": "Centre",
            "phone": "+25779999999", "whatsapp": "+25778888888",
            "opening_hour": "08:00", "closing_hour": "20:00",
            "on_duty": True, "show_prices": True,
            "license_number": "AB-2026-01",
        }, format="json", HTTP_X_CSRFTOKEN="ignored-en-force_login")
        assert res.status_code == 200, res.content
        p = Pharmacy.objects.get(name="Pharmacie Jean")
        assert p.status == Pharmacy.Status.BROUILLON
        assert p.quarter == "Centre"
        assert p.license_number == "AB-2026-01"
        assert AuditLog.objects.filter(
            action="pharmacy_created", object_id=str(p.pk)
        ).exists()
        assert len(mail.outbox) == 1
        assert c.session.get("active_pharmacy_id") == p.pk
        assert not Subscription.objects.is_publicly_visible(p)
        sub = Subscription.objects.filter(pharmacy=p, plan__code="pilote").first()
        assert sub and sub.status == Subscription.Status.PENDING
        assert sub.effective_status() == "en_attente"
        # La validation admin démarre les 10 jours gratuits.
        from apps.pharmacies.services import change_status
        change_status(p, Pharmacy.Status.VALIDEE, reason="Licence vérifiée")
        sub.refresh_from_db()
        assert sub.status == Subscription.Status.ACTIVE
        assert 9 <= (sub.ends_at - __import__("django.utils", fromlist=["timezone"]).timezone.now()).days <= 10

        # Une 2e inscription avec un autre nom est refusée (409).
        res2 = c.post(reverse("auth-register-pharmacy"), {
            "pharmacy_name": "Une autre", "license_number": "AB-2026-02",
        }, format="json")
        assert res2.status_code == 409
        # Idempotence sur le même nom → 200, pas de doublon.
        res3 = c.post(reverse("auth-register-pharmacy"), {
            "pharmacy_name": "Pharmacie Jean", "license_number": "AB-2026-01",
        }, format="json")
        assert res3.status_code == 200
        assert res3.data["data"]["already_registered"] is True
        assert Pharmacy.objects.filter(name="Pharmacie Jean").count() == 1


def test_production_registration_without_session_is_401():
    with override_settings(DEBUG=False):
        response = APIClient().post(reverse("auth-register-pharmacy"), {
            "pharmacy_name": "Pharmacie Sans Session", "license_number": "AB-999",
        }, format="json")
    assert response.status_code == 401


def test_registration_serializer_rejects_bad_hours_and_short_license():
    from apps.accounts.serializers import PharmacyRegistrationSerializer

    s = PharmacyRegistrationSerializer(data={
        "pharmacy_name": "Pharmacie", "license_number": "A",
        "opening_hour": "20:00", "closing_hour": "08:00",
    })
    assert not s.is_valid()
    assert "license_number" in s.errors

    s2 = PharmacyRegistrationSerializer(data={
        "pharmacy_name": "Pharmacie", "license_number": "AB-123",
        "opening_hour": "20:00", "closing_hour": "08:00",
    })
    assert not s2.is_valid()
    assert "closing_hour" in s2.errors


def test_read_only_member_cannot_modify_profile_or_close():
    user = User.objects.create_user(email="lect@b.bi", google_sub="sub-lect")
    p = Pharmacy.objects.create(name="P Lecteur")
    Membership.objects.create(
        user=user, pharmacy=p,
        role=Membership.Role.LECTURE, status=Membership.Status.ACCEPTE,
    )
    client = APIClient()
    client.force_login(user, backend="apps.accounts.backends.GoogleOIDCBackend")
    assert client.patch(reverse("pharmacy-me"), {"address": "X"}, format="json").status_code == 403
    assert client.delete(reverse("pharmacy-detail", args=[p.pk])).status_code == 403
