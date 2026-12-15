#!/usr/bin/env bash
# Script de deploiement (a executer sur l'hebergeur, depuis backend/).
# Les variables d'environnement doivent deja etre configurees par l'hebergeur.
set -euo pipefail

echo "==> Installation des dependances de production"
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements/prod.txt

echo "==> Verification de la configuration"
python3 manage.py check --deploy

echo "==> Migrations"
python3 manage.py migrate --noinput

echo "==> Fichiers statiques"
python3 manage.py collectstatic --noinput

echo "==> Pret. Demarrer avec : gunicorn config.wsgi:application --bind 0.0.0.0:\$PORT"
