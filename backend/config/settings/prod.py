"""Configuration de production : secrets obligatoires, HTTPS uniquement."""
from pathlib import Path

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
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
# Défense en profondeur contre le XSS et l'injection de scripts tiers.
CSP_DEFAULT = (
    "default-src 'self'; "
    "script-src 'self' https://accounts.google.com https://www.gstatic.com https://www.google.com "
    "'unsafe-hashes' 'sha256-b4G87E8yFd755bQi115bDRA9q7eh27X8V5DKH+51jjM=' "
    "'sha256-9MWb4MkdF9zGq+8rqvJEgrJq46S/2yzMjaJq7N2ikgA='; "
    "style-src 'self' 'unsafe-inline' https://accounts.google.com https://www.gstatic.com https://fonts.gstatic.com; "
    "img-src 'self' data: blob: https://www.google.com https://www.gstatic.com; "
    "font-src 'self' https://fonts.gstatic.com; "
    "connect-src 'self' https://accounts.google.com https://www.google.com; "
    "frame-src blob: https://accounts.google.com https://www.google.com; "
    "frame-ancestors 'none'; "
    "object-src 'none'; "
    "base-uri 'self'"
)
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "config.security.CSPMiddleware",
    *[m for m in MIDDLEWARE if m != "django.middleware.security.SecurityMiddleware"],
]

# CSRF : origines de confiance (HTTPS), sinon les POST depuis le navigateur echouent.
CSRF_TRUSTED_ORIGINS = env("DJANGO_CSRF_TRUSTED_ORIGINS")  # noqa: F405
if not CSRF_TRUSTED_ORIGINS:
    CSRF_TRUSTED_ORIGINS = [
        origin.replace("http://", "https://")
        for origin in env("CORS_ALLOWED_ORIGINS")  # noqa: F405
    ] or [f"https://{host}" for host in ALLOWED_HOSTS]

# Le health checker interne arrive souvent en HTTP : ne pas le rediriger.
SECURE_REDIRECT_EXEMPT = [r"^health/$"]

# Base : PostgreSQL si DATABASE_URL est fournie, sinon SQLite persistant
# dans le home PythonAnywhere (PILOTE uniquement — voir docs/DEPLOIEMENT.md).
DATABASE_URL = env("DATABASE_URL", default="").strip()  # noqa: F405
_db = env.db("DATABASE_URL") if DATABASE_URL else None  # noqa: F405
if _db and _db["ENGINE"] == "django.db.backends.postgresql":
    DATABASES = {"default": _db}
elif _db and _db["ENGINE"] == "django.db.backends.sqlite3":
    # Une DATABASE_URL SQLite (ex. le .env local) est ignoree : on utilise
    # le fichier persistant du home, jamais un chemin ecrase par Git.
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": Path.home() / "db.sqlite3",
            "OPTIONS": {"timeout": 20},
        }
    }
else:
    # Le home est persistant sur PythonAnywhere, contrairement a BASE_DIR
    # (ecrase a chaque deploiement Git). Solution temporaire de pilote.
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": Path.home() / "db.sqlite3",
            "OPTIONS": {"timeout": 20},
        }
    }

# Fichiers statiques via WhiteNoise (collectstatic obligatoire avant demarrage).
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    # Storage compresse SANS manifeste : robuste meme si collectstatic n'a pas
    # ete relance apres un deploiement (pas de 500 "Missing manifest entry").
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"
    },
}
