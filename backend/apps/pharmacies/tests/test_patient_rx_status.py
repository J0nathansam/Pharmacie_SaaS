"""RED — le patient peut voir l'état de son ordonnance pour une pharmacie."""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework.test import APIClient

from apps.pharmacies.models import Pharmacy, PrescriptionRequest
from apps.subscriptions.models import Plan, Subscription
from django.utils import timezone

pytestmark = pytest.mark.django_db


def test_patient_sees_none_then_sent_status(tmp_path, settings):
    settings.PHARMACIE_UPLOAD_DIR = str(tmp_path)
    p = Pharmacy.objects.create(name="P Etat", status=Pharmacy.Status.VALIDEE)
    Subscription.objects.filter(pharmacy=p).delete()
    plan, _ = Plan.objects.get_or_create(code="pilote", defaults={"price_bif": 0, "duration_days": 10})
    Subscription.objects.create(
        pharmacy=p, plan=plan,
        starts_at=timezone.now(), ends_at=timezone.now() + timezone.timedelta(days=10),
    )
    res = APIClient().get(reverse("prescription-status-patient"), {
        "pharmacy_id": p.pk, "reference": "rx-abc",
    })
    assert res.data["data"]["status"] is None

    sent = APIClient().post(reverse("prescription-send"), {
        "pharmacy_id": p.pk, "reference": "rx-abc",
        "file": SimpleUploadedFile("o.pdf", b"%PDF-1.4 ok", content_type="application/pdf"),
    }, format="multipart")
    assert sent.status_code == 201
    doc = PrescriptionRequest.objects.get(pharmacy=p)
    doc.status = PrescriptionRequest.Status.LUE
    doc.save(update_fields=["status"])

    res2 = APIClient().get(reverse("prescription-status-patient"), {
        "pharmacy_id": p.pk, "reference": "rx-abc",
    })
    assert res2.data["data"]["status"] == "lue"
