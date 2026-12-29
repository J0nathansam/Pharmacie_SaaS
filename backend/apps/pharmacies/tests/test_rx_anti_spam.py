"""RED — anti-envoi instantané même avec un autre fichier, et heure d'envoi exposée."""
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


def _setup(tmp_path, settings):
    settings.PHARMACIE_UPLOAD_DIR = str(tmp_path)
    p = Pharmacy.objects.create(name="P Spam", status=Pharmacy.Status.VALIDEE)
    Subscription.objects.filter(pharmacy=p).delete()
    plan, _ = Plan.objects.get_or_create(code="pilote", defaults={"price_bif": 0, "duration_days": 10})
    Subscription.objects.create(
        pharmacy=p, plan=plan,
        starts_at=timezone.now(), ends_at=timezone.now() + timedelta(days=10),
    )
    return p


def test_second_send_with_different_file_within_60s_is_rejected(tmp_path, settings):
    p = _setup(tmp_path, settings)
    r1 = APIClient().post(reverse("prescription-send"), {
        "pharmacy_id": p.pk,
        "file": SimpleUploadedFile("a.pdf", b"%PDF-1.4 a", content_type="application/pdf"),
        "reference": "rx-1",
    }, format="multipart")
    assert r1.status_code == 201
    r2 = APIClient().post(reverse("prescription-send"), {
        "pharmacy_id": p.pk,
        "file": SimpleUploadedFile("b.pdf", b"%PDF-1.4 b", content_type="application/pdf"),
        "reference": "rx-2",
    }, format="multipart")
    assert r2.status_code == 409
    assert r2.data["error"]["code"] == "already_sent"
    assert PrescriptionRequest.objects.filter(pharmacy=p).count() == 1


def test_list_exposes_created_at():
    p = Pharmacy.objects.create(name="P Heure", status=Pharmacy.Status.VALIDEE)
    u = User.objects.create_user(email="h@b.bi", google_sub="sub-h")
    Membership.objects.create(
        user=u, pharmacy=p,
        role=Membership.Role.TITULAIRE, status=Membership.Status.ACCEPTE,
    )
    doc = PrescriptionRequest.objects.create(
        pharmacy=p, file_path="/tmp/x.pdf", original_name="x.pdf",
        mime_type="application/pdf", size_bytes=10,
    )
    c = APIClient()
    c.force_login(u, backend="apps.accounts.backends.GoogleOIDCBackend")
    data = c.get(reverse("prescription-list")).data["data"]
    assert data[0]["created_at"] == doc.created_at.isoformat()
