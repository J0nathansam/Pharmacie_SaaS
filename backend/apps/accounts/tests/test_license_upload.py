"""RED gates — justificatif d'autorisation d'exercer à l'inscription."""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.pharmacies.models import AuditLog, LicenseDocument, Membership, Pharmacy

pytestmark = pytest.mark.django_db


def _pharmacien():
    user = User.objects.create_user(email="lic@b.bi", google_sub="sub-lic")
    p = Pharmacy.objects.create(name="Pharma Lic", license_number="AB-123")
    Membership.objects.create(
        user=user, pharmacy=p,
        role=Membership.Role.TITULAIRE, status=Membership.Status.ACCEPTE,
    )
    client = APIClient()
    client.force_login(user, backend="apps.accounts.backends.GoogleOIDCBackend")
    return user, p, client


def test_valid_pdf_license_is_stored_outside_webroot(client):
    import tempfile

    _, p, c = _pharmacien()
    with tempfile.TemporaryDirectory() as tmp:
        from django.test import override_settings

        with override_settings(PHARMACIE_UPLOAD_DIR=tmp):
            res = c.post(reverse("pharmacy-license-upload"), {
                "file": SimpleUploadedFile("autorisation.pdf", b"%PDF-1.4 fake content", content_type="application/pdf")
            }, format="multipart")
            assert res.status_code == 201, res.content
            doc = LicenseDocument.objects.get(pharmacy=p)
            assert doc.mime_type == "application/pdf"
            assert doc.file_path.startswith(tmp)
            assert "staticfiles" not in doc.file_path
            assert AuditLog.objects.filter(action="license_uploaded", object_id=str(p.pk)).exists()


def test_fake_pdf_extension_is_rejected():
    import tempfile

    _, p, c = _pharmacien()
    with tempfile.TemporaryDirectory() as tmp:
        from django.test import override_settings

        with override_settings(PHARMACIE_UPLOAD_DIR=tmp):
            res = c.post(reverse("pharmacy-license-upload"), {
                "file": SimpleUploadedFile("fake.pdf", b"<script>alert(1)</script>", content_type="application/pdf")
            }, format="multipart")
            assert res.status_code == 400
            assert not LicenseDocument.objects.filter(pharmacy=p).exists()


def test_other_pharmacy_cannot_upload_license():
    user, p, c = _pharmacien()
    other = Pharmacy.objects.create(name="Autre", license_number="AB-999")
    from django.test import override_settings
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        with override_settings(PHARMACIE_UPLOAD_DIR=tmp):
            res = c.post(reverse("pharmacy-license-upload"), {
                "pharmacy_id": other.pk,
                "file": SimpleUploadedFile("ok.pdf", b"%PDF-1.4 ok", content_type="application/pdf"),
            }, format="multipart")
            assert res.status_code in (201, 400)
            assert not LicenseDocument.objects.filter(pharmacy=other).exists()
