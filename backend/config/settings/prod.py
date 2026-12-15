"""Configuration de production : secrets obligatoires, HTTPS uniquement."""
from config.settings.base import *  # noqa: F403

DEBUG = False

# Secret : interdiction formelle de la valeur de developpement.
SECRET_KEY = env("DJANGO_SECRET_KEY")  # noqa: F405
if SECRET_KEY.startswith("dev-only") or len(SECRET_KEY) < 40:
    raise RuntimeError(
        "DJANGO_SECRET_KEY doit etre une valeur forte et specifique a la production."
    )

ALLOWED_HOSTS = env("DJANGO_ALLOWED_HOSTS")  # noqa: F405
if not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS:
    raise RuntimeError("DJANGO_ALLOWED_HOSTS doit contenir le domaine exact (pas '*').")

# HTTPS / securite
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# CSRF : origines de confiance (HTTPS), sinon les POST depuis le navigateur echouent.
CSRF_TRUSTED_ORIGINS = env("DJANGO_CSRF_TRUSTED_ORIGINS")  # noqa: F405
if not CSRF_TRUSTED_ORIGINS:
    CSRF_TRUSTED_ORIGINS = [
        origin.replace("http://", "https://")
        for origin in env("CORS_ALLOWED_ORIGINS")  # noqa: F405
    ] or [f"https://{host}" for host in ALLOWED_HOSTS]

# Le health checker interne arrive souvent en HTTP : ne pas le rediriger.
SECURE_REDIRECT_EXEMPT = [r"^health/$"]

# Base : PostgreSQL obligatoire en production (jamais SQLite).
DATABASE_URL = env("DATABASE_URL", default="")  # noqa: F405
if not DATABASE_URL.startswith(("postgres://", "postgresql://")):
    raise RuntimeError("DATABASE_URL doit pointer vers PostgreSQL en production.")
_db = env.db("DATABASE_URL")  # noqa: F405
if _db["ENGINE"] != "django.db.backends.postgresql":
    raise RuntimeError("PostgreSQL obligatoire en production.")
DATABASES = {"default": _db}

# Fichiers statiques via WhiteNoise (collectstatic obligatoire avant demarrage).
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
    },
}
