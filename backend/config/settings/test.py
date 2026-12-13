"""Configuration de test : base SQLite rapide, email en mémoire."""
from config.settings.base import *  # noqa: F403

DEBUG = False
SECRET_KEY = "test-only-secret-not-for-production"
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
AXES_ENABLED = False
