"""RED — anti-doublon d'ordonnance et fenêtre de réenvoi après lecture."""
from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.pharmacies.models import Membership, Pharmacy, PrescriptionRequest
from apps.subscriptions.models import Plan, Subscription

pytestmark = pytest.mark.django_db


def _pharmacy():
    p = Pharmacy.objects.create(name="P Rx", status=Pharmacy.Status.VALIDEE)
    Subscription.objects.filter(pharmacy=p).delete()
    plan, _ = Plan.objects.get_or_create(code="pilote", defaults={"price_bif": 0, "duration_days": 10})
    Subscription.objects.create(
        pharmacy=p, plan=plan,
        starts_at=timezone.now(), ends_at=timezone.now() + timedelta(days=10),
    )
    return p


def _send(p, ref="TX-1"):
    return APIClient().post(reverse("prescription-send"), {
        "pharmacy_id": p.pk,
        "file": SimpleUploadedFile("ordo.pdf", b"%PDF-1.4 ok", content_type="application/pdf"),
        "reference": ref,
    }, format="multipart")


def test_recent_prescription_to_same_pharmacy_is_rejected(tmp_path, settings):
    settings.PHARMACIE_UPLOAD_DIR = str(tmp_path)
    p = _pharmacy()
    assert _send(p, "REF-A").status_code == 201
    res = _send(p, "REF-A")
    assert res.status_code == 409
    assert PrescriptionRequest.objects.filter(pharmacy=p).count() == 1


def test_after_read_patient_message_persists_for_cooldown_then_can_resend(tmp_path, settings):
    settings.PHARMACIE_UPLOAD_DIR = str(tmp_path)
    p = _pharmacy()
    assert _send(p, "REF-B").status_code == 201
    doc = PrescriptionRequest.objects.get(pharmacy=p)
    u = User.objects.create_user(email="ph@b.bi", google_sub="sub-ph")
    Membership.objects.create(
        user=u, pharmacy=p,
        role=Membership.Role.TITULAIRE, status=Membership.Status.ACCEPTE,
    )
    c = APIClient()
    c.force_login(u, backend="apps.accounts.backends.GoogleOIDCBackend")
    assert c.patch(reverse("prescription-status", args=[doc.pk]), {"status": "lue"}, format="json").status_code == 200
    # Le patient qui réessaie dans la fenêtre reçoit un 409 explicite.
    assert _send(p, "REF-B").status_code == 409
    # Après la fenêtre (4 h), un nouvel envoi est autorisé.
    PrescriptionRequest.objects.filter(pk=doc.pk).update(created_at=timezone.now() - timedelta(hours=5))
    assert _send(p, "REF-B").status_code == 201
