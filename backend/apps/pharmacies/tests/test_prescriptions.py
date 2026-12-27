"""RED — envoi d'ordonnance à une pharmacie choisie, visible uniquement par elle."""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.pharmacies.models import AuditLog, Membership, Pharmacy, PrescriptionRequest
from apps.subscriptions.models import Plan, Subscription
from django.utils import timezone

pytestmark = pytest.mark.django_db


def _visible_pharmacy(name="Pharma Ordo"):
    p = Pharmacy.objects.create(name=name, status=Pharmacy.Status.VALIDEE)
    Subscription.objects.filter(pharmacy=p).delete()
    plan, _ = Plan.objects.get_or_create(code="pilote", defaults={"price_bif": 0, "duration_days": 10})
    Subscription.objects.create(
        pharmacy=p, plan=plan,
        starts_at=timezone.now(), ends_at=timezone.now() + timezone.timedelta(days=10),
    )
    return p


def _member(pharmacy, email="ph@b.bi"):
    u = User.objects.create_user(email=email, google_sub=email)
    Membership.objects.create(
        user=u, pharmacy=pharmacy,
        role=Membership.Role.TITULAIRE, status=Membership.Status.ACCEPTE,
    )
    c = APIClient()
    c.force_login(u, backend="apps.accounts.backends.GoogleOIDCBackend")
    return u, c


def test_patient_can_send_prescription_to_selected_pharmacy(tmp_path, settings):
    settings.PHARMACIE_UPLOAD_DIR = str(tmp_path)
    p = _visible_pharmacy()
    res = APIClient().post(reverse("prescription-send"), {
        "pharmacy_id": p.pk,
        "note": "Pour M. X",
        "file": SimpleUploadedFile("ordo.pdf", b"%PDF-1.4 contenu", content_type="application/pdf"),
    }, format="multipart")
    assert res.status_code == 201, res.content
    doc = PrescriptionRequest.objects.get(pharmacy=p)
    assert doc.file_path.startswith(str(tmp_path))
    assert "staticfiles" not in doc.file_path
    assert AuditLog.objects.filter(action="prescription_sent", object_id=str(p.pk)).exists()


def test_fake_prescription_file_is_rejected(tmp_path, settings):
    settings.PHARMACIE_UPLOAD_DIR = str(tmp_path)
    p = _visible_pharmacy()
    res = APIClient().post(reverse("prescription-send"), {
        "pharmacy_id": p.pk,
        "file": SimpleUploadedFile("fake.pdf", b"<script>x</script>", content_type="application/pdf"),
    }, format="multipart")
    assert res.status_code == 400
    assert not PrescriptionRequest.objects.exists()


def test_only_target_pharmacy_sees_and_reads_prescription(tmp_path, settings):
    settings.PHARMACIE_UPLOAD_DIR = str(tmp_path)
    p1, p2 = _visible_pharmacy("P1"), _visible_pharmacy("P2")
    APIClient().post(reverse("prescription-send"), {
        "pharmacy_id": p1.pk,
        "file": SimpleUploadedFile("ordo.pdf", b"%PDF-1.4 ok", content_type="application/pdf"),
    }, format="multipart")
    doc = PrescriptionRequest.objects.get(pharmacy=p1)
    _, c1 = _member(p1, "p1@b.bi")
    _, c2 = _member(p2, "p2@b.bi")
    assert len(c1.get(reverse("prescription-list")).data["data"]) == 1
    assert len(c2.get(reverse("prescription-list")).data["data"]) == 0
    assert c1.get(reverse("prescription-file", args=[doc.pk])).status_code == 200
    assert c2.get(reverse("prescription-file", args=[doc.pk])).status_code == 404
    assert c2.patch(reverse("prescription-status", args=[doc.pk]), {"status": "lue"}, format="json").status_code == 404
    assert c1.patch(reverse("prescription-status", args=[doc.pk]), {"status": "lue"}, format="json").status_code == 200
