"""Fichier WSGI pour PythonAnywhere — domaine SaaSPharmacie.pythonanywhere.com.

A copier dans /var/www/SaaSPharmacie_pythonanywhere_com_wsgi.py sur PythonAnywhere,
en remplaçant SEULEMENT la valeur de USER par ton nom de compte PythonAnywhere.
"""
import os
import sys

# 1) Remplace "TON_COMPTE" par ton nom de compte PythonAnywhere.
USER = "TON_COMPTE"

PROJECT = f"/home/{USER}/Pharmacie_SaaS/backend"
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)

# 2) Forcer la production (aucun debug,aucune base locale).
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings.prod"

# 3) Seuls les réglages non secrets sont fixés ici. Les secrets (DJANGO_SECRET_KEY,
# GOOGLE_CLIENT_SECRET, EMAIL_HOST_PASSWORD, RESEND_API_KEY, DATABASE_URL...) doivent
# être chargés depuis un fichier hors Git (ex. /home/<USER>/prod_env.sh en mode 0600),
# par exemple : exec(open(f"/home/{USER}/prod_env.sh").read())
# GOOGLE_SITE_VERIFICATION est un jeton PUBLIC de vérification Search Console.
os.environ["GOOGLE_SITE_VERIFICATION"] = "TON_JETON_PUBLIC_SEARCH_CONSOLE"
os.environ["DJANGO_SECRET_KEY"] = "GENERE_AVEC_get_random_secret_key"
os.environ["DJANGO_ALLOWED_HOSTS"] = "SaaSPharmacie.pythonanywhere.com"
os.environ["CORS_ALLOWED_ORIGINS"] = "https://SaaSPharmacie.pythonanywhere.com"
os.environ["DJANGO_CSRF_TRUSTED_ORIGINS"] = "https://SaaSPharmacie.pythonanywhere.com"
# PILOTE GRATUIT : ne PAS definir DATABASE_URL -> SQLite persistant dans
# /home/<USER>/db.sqlite3 (PostgreSQL est payant sur PythonAnywhere gratuit).
# Pour PostgreSQL : definir DATABASE_URL dans prod_env.sh (jamais dans ce fichier).
os.environ["GOOGLE_CLIENT_ID"] = "TON_CLIENT_ID.apps.googleusercontent.com"
os.environ["GOOGLE_CLIENT_SECRET"] = "TON_SECRET_CLIENT"
os.environ["EMAIL_BACKEND"] = "django.core.mail.backends.smtp.EmailBackend"
os.environ["DEFAULT_FROM_EMAIL"] = "no-reply@SaaSPharmacie.pythonanywhere.com"
# EMAIL_HOST / EMAIL_PORT / EMAIL_HOST_USER / EMAIL_HOST_PASSWORD / EMAIL_USE_TLS
# sont à définir ici aussi (voir docs/DEPLOIEMENT.md).

from django.core.wsgi import get_wsgi_application

application = get_wsgi_application()
