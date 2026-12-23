"""Approuver l'autorisation valide l'inscription et démarre le pilote de 10 jours."""
import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.catalog.defaults import DEFAULT_MEDICINES
from apps.catalog.models import Medicine
from apps.pharmacies.models import LicenseDocument, Pharmacy
from apps.subscriptions.models import Plan, Subscription

pytestmark = pytest.mark.django_db


def test_approving_license_validates_pharmacy_and_starts_10_days():
    admin = User.objects.create_user(email="adm@b.bi", google_sub="adm", is_staff=True)
    p = Pharmacy.objects.create(name="P Approuvee", status=Pharmacy.Status.BROUILLON, license_number="AB-1")
    plan, _ = Plan.objects.get_or_create(
        code="pilote", defaults={"price_bif": 0, "duration_days": 10}
    )
    sub = Subscription.objects.create(
        pharmacy=p, plan=plan,
        starts_at=timezone.now() + timezone.timedelta(days=3650),
        ends_at=timezone.now() + timezone.timedelta(days=3660),
        status=Subscription.Status.PENDING,
    )
    doc = LicenseDocument.objects.create(
        pharmacy=p, file_path="/tmp/x.pdf", original_name="x.pdf",
        mime_type="application/pdf", size_bytes=10,
    )
    c = APIClient()
    c.force_login(admin, backend="apps.accounts.backends.GoogleOIDCBackend")
    res = c.patch(reverse("admin-license-review", args=[doc.pk]), {"status": "approuve"}, format="json")
    assert res.status_code == 200
    p.refresh_from_db(); sub.refresh_from_db()
    assert p.status == Pharmacy.Status.VALIDEE
    assert sub.status == Subscription.Status.ACTIVE
    assert 9 <= (sub.ends_at - timezone.now()).days <= 10
    assert Subscription.objects.is_publicly_visible(p)
