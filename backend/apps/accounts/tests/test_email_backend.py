"""Tests du backend d'email Resend."""
import pytest
from django.core.mail import EmailMessage

from apps.accounts.email_backend import ResendEmailBackend


def test_send_messages_uses_resend_api(monkeypatch):
    called = {}

    class FakeResponse:
        status_code = 200
        text = "ok"

    def fake_post(url, headers, json, timeout):
        called["url"] = url
        called["headers"] = headers
        called["json"] = json
        return FakeResponse()

    monkeypatch.setenv("RESEND_API_KEY", "re_test")
    monkeypatch.setattr("apps.accounts.email_backend.requests.post", fake_post)
    backend = ResendEmailBackend()
    message = EmailMessage(
        "Sujet", "Corps", "onboarding@resend.dev", ["dest@example.com"]
    )
    assert backend.send_messages([message]) == 1
    assert called["url"] == "https://api.resend.com/emails"
    assert called["headers"]["Authorization"] == "Bearer re_test"
    assert called["json"]["to"] == ["dest@example.com"]


def test_missing_api_key_is_silent_when_fail_silently():
    import os

    old = os.environ.pop("RESEND_API_KEY", None)
    try:
        backend = ResendEmailBackend(fail_silently=True)
        assert backend.send_messages([EmailMessage("s", "b", "a@x.bi", ["c@x.bi"])]) == 0
    finally:
        if old is not None:
            os.environ["RESEND_API_KEY"] = old
