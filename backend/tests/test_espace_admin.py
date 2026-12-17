"""Tests de l'espace administration et de l'aiguillage apres connexion."""
import pytest
from django.test import Client
from django.urls import reverse
from unittest.mock import patch

from apps.accounts.models import User

pytestmark = pytest.mark.django_db


def _user(email, staff=False):
    return User.objects.create_user(email=email, google_sub=email, is_staff=staff)


def test_admin_page_requires_authentication():
    response = Client().get(reverse("frontend-admin"))
    assert response.status_code == 401


def test_admin_page_forbidden_for_non_staff():
    u = _user("pharmacien@b.bi")
    c = Client()
    c.force_login(u, backend="apps.accounts.backends.GoogleOIDCBackend")
    response = c.get(reverse("frontend-admin"))
    assert response.status_code == 403


def test_admin_page_ok_for_staff():
    u = _user("admin@b.bi", staff=True)
    c = Client()
    c.force_login(u, backend="apps.accounts.backends.GoogleOIDCBackend")
    response = c.get(reverse("frontend-admin"))
    assert response.status_code == 200
    content = response.content.decode()
    assert "Administration" in content
    assert reverse("frontend-admin-pharmacies") in content
    assert reverse("frontend-admin-audit") in content


def test_callback_redirects_staff_to_admin():
    u = _user("admin@b.bi", staff=True)
    with patch("apps.accounts.oauth_views.verify_google_token", return_value=type(
        "C", (), {"sub": u.google_sub, "email": u.email,
                  "full_name": "Admin", "email_verified": True}
    )()):
        response = Client().post(reverse("auth-google-callback"), {"credential": "fake"})
    assert response.status_code == 302
    assert response["Location"] == "/administration/"


def test_callback_redirects_pharmacist_to_espace():
    u = _user("pharmacien@b.bi")
    with patch("apps.accounts.oauth_views.verify_google_token", return_value=type(
        "C", (), {"sub": u.google_sub, "email": u.email,
                  "full_name": "Pharmacien", "email_verified": True}
    )()):
        response = Client().post(reverse("auth-google-callback"), {"credential": "fake"})
    assert response.status_code == 302
    assert response["Location"] == "/espace-pharmacie/"


def test_no_hardcoded_admin_email():
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    for p in list((root / "apps").rglob("*.py")) + list((root.parent / "static/js").glob("*.js")):
        text = p.read_text(encoding="utf-8")
        assert "charleslebon4707@gmail.com" not in text, str(p)
