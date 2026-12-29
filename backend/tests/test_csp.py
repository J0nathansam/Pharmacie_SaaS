"""La CSP de production est émise et autorise Google Identity Services."""
import ast
from pathlib import Path

import pytest
from django.test import override_settings

pytestmark = pytest.mark.django_db


def _prod_csp():
    src = (Path(__file__).resolve().parent.parent / "config/settings/prod.py").read_text()
    tree = ast.parse(src)
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "CSP_DEFAULT" for t in node.targets
        ):
            return ast.literal_eval(node.value)
    raise AssertionError("CSP_DEFAULT absent de prod.py")


def test_prod_csp_allows_google_identity_services():
    csp = _prod_csp()
    assert "https://accounts.google.com" in csp
    assert "https://www.gstatic.com" in csp
    assert "frame-src blob: https://accounts.google.com" in csp
    assert "frame-ancestors 'none'" in csp


def test_prod_csp_header_is_set(client):
    with override_settings(
        CSP_DEFAULT="default-src 'self'; frame-ancestors 'none'",
        MIDDLEWARE=[
            "django.middleware.security.SecurityMiddleware",
            "config.security.CSPMiddleware",
            "django.contrib.sessions.middleware.SessionMiddleware",
            "django.middleware.common.CommonMiddleware",
            "django.middleware.csrf.CsrfViewMiddleware",
            "django.contrib.auth.middleware.AuthenticationMiddleware",
            "django.contrib.messages.middleware.MessageMiddleware",
            "django.middleware.clickjacking.XFrameOptionsMiddleware",
        ],
    ):
        response = client.get("/espace-pharmacie/")
    assert response.status_code == 200
    assert response["Content-Security-Policy"] == "default-src 'self'; frame-ancestors 'none'"
