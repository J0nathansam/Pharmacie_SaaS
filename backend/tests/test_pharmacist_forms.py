"""Cohérence des formulaires inscription / profil du pharmacien."""
import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.pharmacies.models import Membership, Pharmacy

pytestmark = pytest.mark.django_db


def test_blank_hours_are_saved_as_null_in_profile():
    u = User.objects.create_user(email="h@b.bi", google_sub="sub-h")
    p = Pharmacy.objects.create(name="P")
    Membership.objects.create(
        user=u, pharmacy=p,
        role=Membership.Role.TITULAIRE, status=Membership.Status.ACCEPTE,
    )
    c = APIClient()
    c.force_login(u, backend="apps.accounts.backends.GoogleOIDCBackend")
    res = c.patch(reverse("pharmacy-me"), {"opening_hour": "", "closing_hour": ""}, format="json")
    assert res.status_code == 200
    p.refresh_from_db()
    assert p.opening_hour is None and p.closing_hour is None


def test_registration_checks_proof_before_creating_pharmacy_in_js():
    from pathlib import Path

    js = (Path(__file__).resolve().parents[2] / "static/js/espace.js").read_text(encoding="utf-8")
    proof_pos = js.index('const f=$("#rfile").files[0];')
    post_pos = js.index('await api("auth/register/pharmacy/"')
    assert proof_pos < post_pos  # justificatif vérifié AVANT la création
