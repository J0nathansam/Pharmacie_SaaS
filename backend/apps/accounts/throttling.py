"""Limitation des tentatives sur les endpoints sensibles."""
from django.core.cache import cache
from rest_framework.throttling import BaseThrottle


class EmailRateThrottle(BaseThrottle):
    """Limite par adresse email normalisée (indépendante de l'IP)."""

    rate = 3
    window = 3600

    def allow_request(self, request, view):
        email = str(request.data.get("email", "")).strip().lower()
        if not email:
            return True
        key = f"recover:{email}"
        count = cache.get(key, 0)
        if count >= self.rate:
            return False
        cache.set(key, count + 1, self.window)
        return True

    def wait(self):
        return self.window
