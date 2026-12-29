"""Les documents sensibles (ordonnances, licences) ne sont jamais mis en cache."""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.pharmacies.models import LicenseDocument, Membership, Pharmacy, PrescriptionRequest
from apps.subscriptions.models import Plan, Subscription
from django.utils import timezone

pytestmark = pytest.mark.django_db


def test_prescription_file_has_no_store_cache_header(tmp_path, settings):
    settings.PHARMACIE_UPLOAD_DIR = str(tmp_path)
    p = Pharmacy.objects.create(name="P", status=Pharmacy.Status.VALIDEE)
    Subscription.objects.filter(pharmacy=p).delete()
    plan, _ = Plan.objects.get_or_create(code="pilote", defaults={"price_bif": 0, "duration_days": 10})
    Subscription.objects.create(
        pharmacy=p, plan=plan,
        starts_at=timezone.now(), ends_at=timezone.now() + timezone.timedelta(days=10),
    )
    APIClient().post(reverse("prescription-send"), {
        "pharmacy_id": p.pk,
        "file": SimpleUploadedFile("o.pdf", b"%PDF-1.4 ok", content_type="application/pdf"),
    }, format="multipart")
    doc = PrescriptionRequest.objects.get(pharmacy=p)
    u = User.objects.create_user(email="p@b.bi", google_sub="sub-p")
    Membership.objects.create(
        user=u, pharmacy=p,
        role=Membership.Role.TITULAIRE, status=Membership.Status.ACCEPTE,
    )
    c = APIClient()
    c.force_login(u, backend="apps.accounts.backends.GoogleOIDCBackend")
    res = c.get(reverse("prescription-file", args=[doc.pk]))
    assert res.status_code == 200
    assert res["Cache-Control"] == "private, no-store"
