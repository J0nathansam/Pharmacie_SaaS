"""Backend d'email via l'API HTTP Resend (compatible PythonAnywhere gratuit).

Aucun SMTP : les ports sortants sont bloques sur PythonAnywhere gratuit.
Resend envoie via HTTPS avec une cle API, via `requests` deja installe.
"""
import os

import requests
from django.core.mail.backends.base import BaseEmailBackend

RESEND_URL = "https://api.resend.com/emails"


class ResendEmailBackend(BaseEmailBackend):
    """Envoie les emails Django via l'API Resend."""

    def send_messages(self, email_messages):
        if not email_messages:
            return 0
        api_key = os.environ.get("RESEND_API_KEY", "")
        if not api_key:
            if not self.fail_silently:
                raise RuntimeError("RESEND_API_KEY non configuree.")
            return 0
        sent = 0
        for message in email_messages:
            payload = {
                "from": message.from_email or os.environ.get(
                    "DEFAULT_FROM_EMAIL", "onboarding@resend.dev"
                ),
                "to": list(message.recipients()),
                "subject": message.subject,
                "text": message.body,
            }
            try:
                response = requests.post(
                    RESEND_URL,
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                    timeout=15,
                )
            except requests.RequestException:
                if not self.fail_silently:
                    raise
                continue
            if response.status_code in (200, 201, 202):
                sent += 1
            elif not self.fail_silently:
                raise RuntimeError(
                    f"Resend HTTP {response.status_code}: {response.text[:200]}"
                )
        return sent
