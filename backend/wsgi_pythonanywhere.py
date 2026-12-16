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

# 3) Secrets et configuration — à remplacer par tes vraies valeurs.
os.environ["DJANGO_SECRET_KEY"] = "GENERE_AVEC_get_random_secret_key"
os.environ["DJANGO_ALLOWED_HOSTS"] = "SaaSPharmacie.pythonanywhere.com"
os.environ["CORS_ALLOWED_ORIGINS"] = "https://SaaSPharmacie.pythonanywhere.com"
os.environ["DJANGO_CSRF_TRUSTED_ORIGINS"] = "https://SaaSPharmacie.pythonanywhere.com"
# PILOTE GRATUIT : ne PAS definir DATABASE_URL -> SQLite persistant dans
# /home/<USER>/db.sqlite3 (PostgreSQL est payant sur PythonAnywhere gratuit).
# Pour un vrai Postgres GRATUIT : creer une base Supabase/Neon et décommenter :
# os.environ["DATABASE_URL"] = "postgres://user:pass@host:5432/db"
os.environ["GOOGLE_CLIENT_ID"] = "TON_CLIENT_ID.apps.googleusercontent.com"
os.environ["GOOGLE_CLIENT_SECRET"] = "TON_SECRET_CLIENT"
os.environ["EMAIL_BACKEND"] = "django.core.mail.backends.smtp.EmailBackend"
os.environ["DEFAULT_FROM_EMAIL"] = "no-reply@SaaSPharmacie.pythonanywhere.com"
# EMAIL_HOST / EMAIL_PORT / EMAIL_HOST_USER / EMAIL_HOST_PASSWORD / EMAIL_USE_TLS
# sont à définir ici aussi (voir docs/DEPLOIEMENT.md).

from django.core.wsgi import get_wsgi_application

application = get_wsgi_application()
