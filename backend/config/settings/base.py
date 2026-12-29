"""Configuration Django commune à tous les environnements."""
from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent
env = environ.Env(
    DJANGO_SETTINGS_MODULE=(str, "config.settings.dev"),
    DJANGO_DEBUG=(bool, False),
    DJANGO_ALLOWED_HOSTS=(list, ["localhost", "127.0.0.1", "testserver"]),
    CORS_ALLOWED_ORIGINS=(list, []),
    EMAIL_BACKEND=(str, "django.core.mail.backends.console.EmailBackend"),
    DEFAULT_FROM_EMAIL=(str, "no-reply@pharmacie.local"),
    GOOGLE_CLIENT_ID=(str, ""),
    GOOGLE_CLIENT_SECRET=(str, ""),
    FRESHNESS_RECENT_DAYS=(int, 2),
    FRESHNESS_STALE_DAYS=(int, 7),
    SUBSCRIPTION_GRACE_DAYS=(int, 7),
    DJANGO_CSRF_TRUSTED_ORIGINS=(list, []),
    SEARCH_DISTANCE_ORIGIN_LAT=(float, -3.3822),
    SEARCH_DISTANCE_ORIGIN_LON=(float, 29.3586),
    SEARCH_UNKNOWN_DISTANCE_KM=(float, 999.0),
    ADMIN_NOTIFICATION_EMAIL=(str, "admin@pharmacie.test"),
)

# Charge backend/.env (si present) avant de lire les variables.
# Les vraies valeurs de production viennent de l'environnement de l'hebergeur.
ENV_FILE = BASE_DIR / ".env"
if ENV_FILE.exists():
    # overwrite=False : les variables de l'environnement de l'hebergeur
    # (production) priment toujours sur le fichier .env local.
    env.read_env(str(ENV_FILE), overwrite=False)

SECRET_KEY = env("DJANGO_SECRET_KEY", default="dev-only-not-for-production")
DEBUG = env("DJANGO_DEBUG")
ALLOWED_HOSTS = env("DJANGO_ALLOWED_HOSTS")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "drf_spectacular",
    "axes",
    "apps.accounts",
    "apps.pharmacies",
    "apps.catalog",
    "apps.stocks",
    "apps.search",
    "apps.subscriptions",
    "apps.payments",
    "apps.audit",
    "apps.frontend",
    *(
        ["corsheaders"]
        if __import__("importlib").util.find_spec("corsheaders")
        else []
    ),
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    *(
        ["whitenoise.middleware.WhiteNoiseMiddleware"]
        if __import__("importlib").util.find_spec("whitenoise")
        else []
    ),
    *(
        ["corsheaders.middleware.CorsMiddleware"]
        if __import__("importlib").util.find_spec("corsheaders")
        else []
    ),
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "axes.middleware.AxesMiddleware",
]

AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesBackend",
    "apps.accounts.backends.GoogleOIDCBackend",
]
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = 1

ROOT_URLCONF = "config.urls"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR.parent / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

DATABASES = {
    "default": env.db(
        "DATABASE_URL", default="sqlite:///" + str(BASE_DIR / "db.sqlite3")
    )
}

AUTH_PASSWORD_VALIDATORS = []
LANGUAGE_CODE = "fr"
TIME_ZONE = "Africa/Bujumbura"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
# Justificatifs d'autorisation d'exercer : hors webroot, jamais servis by /static/.
PHARMACIE_UPLOAD_DIR = env("PHARMACIE_UPLOAD_DIR", default="")
STATICFILES_DIRS = [
    BASE_DIR.parent / "static",
    BASE_DIR.parent / "pwa",
]
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework.authentication.SessionAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "EXCEPTION_HANDLER": "config.api.api_exception_handler",
    "DEFAULT_THROTTLE_RATES": {
        "payment": "10/hour",
        "register": "5/hour",
        "auth": "20/min",
        "admin": "120/min",
        "search": "120/min",
        "prescription": "20/hour",
        "prescription_status": "60/hour",
    },
}
SPECTACULAR_SETTINGS = {
    "TITLE": "Pharmacie SaaS API",
    "DESCRIPTION": "API de recherche de médicaments et de gestion des pharmacies au Burundi.",
    "VERSION": "1.0.0",
}

EMAIL_BACKEND = env("EMAIL_BACKEND")
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL")
GOOGLE_CLIENT_ID = env("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = env("GOOGLE_CLIENT_SECRET")
GOOGLE_SITE_VERIFICATION = env("GOOGLE_SITE_VERIFICATION", default="")
GOOGLE_DISCOVERY_URL = "https://accounts.google.com/.well-known/openid-configuration"

FRESHNESS_RECENT_DAYS = env("FRESHNESS_RECENT_DAYS")
FRESHNESS_STALE_DAYS = env("FRESHNESS_STALE_DAYS")
SUBSCRIPTION_GRACE_DAYS = env("SUBSCRIPTION_GRACE_DAYS")
SEARCH_DISTANCE_ORIGIN_LAT = env("SEARCH_DISTANCE_ORIGIN_LAT")
SEARCH_DISTANCE_ORIGIN_LON = env("SEARCH_DISTANCE_ORIGIN_LON")
SEARCH_UNKNOWN_DISTANCE_KM = env("SEARCH_UNKNOWN_DISTANCE_KM")
RECOVERY_TOKEN_MINUTES = 30
RECOVERY_MAX_PER_HOUR = 3

CORS_ALLOWED_ORIGINS = env("CORS_ALLOWED_ORIGINS")
CORS_ALLOW_CREDENTIALS = bool(CORS_ALLOWED_ORIGINS)
ADMIN_NOTIFICATION_EMAIL = env("ADMIN_NOTIFICATION_EMAIL")
