"""Tests du journal d'audit append-only (refactor lot 5)."""
import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.pharmacies.models import Pharmacy

pytestmark = pytest.mark.django_db


def test_ordinary_user_cannot_list_audit_log():
    user = User.objects.create_user(email="a@b.bi", google_sub="a")
    client = APIClient()
    client.force_login(user, backend="apps.accounts.backends.GoogleOIDCBackend")
    assert client.get(reverse("audit-log-list")).status_code == 403


def test_admin_can_list_audit_log():
    admin = User.objects.create_user(email="admin@b.bi", google_sub="admin", is_staff=True)
    AuditLog.objects.create(actor=admin, action="test")
    client = APIClient()
    client.force_login(admin, backend="apps.accounts.backends.GoogleOIDCBackend")
    assert client.get(reverse("audit-log-list")).status_code == 200


def test_no_update_or_delete_view_exists():
    admin = User.objects.create_user(email="admin@b.bi", google_sub="admin", is_staff=True)
    log = AuditLog.objects.create(actor=admin, action="test")
    client = APIClient()
    client.force_login(admin, backend="apps.accounts.backends.GoogleOIDCBackend")
    assert client.patch(reverse("audit-log-detail", args=[log.pk]), {}, format="json").status_code == 405
    assert client.delete(reverse("audit-log-detail", args=[log.pk])).status_code == 405
