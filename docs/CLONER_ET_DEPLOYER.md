# Cloner et déployer sur PythonAnywhere — `SaaSPharmacie.pythonanywhere.com`

## 1. Lien pour cloner le dépôt

```bash
git clone -b backend/fondations https://github.com/J0nathansam/Pharmacie_SaaS.git
```

Dépôt public : https://github.com/J0nathansam/Pharmacie_SaaS
Branche : `backend/fondations` (commit `2020213`)

## 2. Sur PythonAnywhere — console Bash

```bash
cd ~
git clone -b backend/fondations https://github.com/J0nathansam/Pharmacie_SaaS.git
cd Pharmacie_SaaS/backend
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements/prod.txt
```

## 3. Fichier WSGI

Copier `backend/wsgi_pythonanywhere.py` du dépôt vers :
```
/var/www/SaaSPharmacie_pythonanywhere_com_wsgi.py
```

⚠️ Remplacer **TON_COMPTE** par ton vrai nom de compte PythonAnywhere, puis toutes les valeurs `GENERE_...`, `TON_...`, et la `DATABASE_URL`.

Générer le secret :
```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

## 4. Base de données et statiques

```bash
cd ~/Pharmacie_SaaS/backend
source .venv/bin/activate
export DJANGO_SETTINGS_MODULE=config.settings.prod
export DATABASE_URL="postgres://user:pass@host:5432/db"
export DJANGO_SECRET_KEY="le-secret-genere"
export DJANGO_ALLOWED_HOSTS="SaaSPharmacie.pythonanywhere.com"

python manage.py migrate --noinput
python manage.py collectstatic --noinput
```

⚠️ **Sans `DJANGO_SETTINGS_MODULE=config.settings.prod`**, `manage.py` utiliserait `dev` et migrerait une base SQLite locale.

Dans l'onglet **Web** de PythonAnywhere :
- **Static files** : URL `/static/` → `/home/TON_COMPTE/Pharmacie_SaaS/backend/staticfiles`
- **Reload** le site.

## 5. Google Cloud — Nouveau Client ID pour LE DOMAINE PUBLIC

Le Client ID actuel est lié à `localhost` → il ne fonctionnera pas ici. Crée-en un nouveau :

**API et services → Identifiants → Créer un identifiant → ID client OAuth → Application Web**
- Origines JavaScript autorisées :
  ```
  https://SaaSPharmacie.pythonanywhere.com
  ```
- URI de redirection :
  ```
  https://SaaSPharmacie.pythonanywhere.com/espace-pharmacie/
  ```
- Écran de consentement : domaine autorisé `SaaSPharmacie.pythonanywhere.com`, utilisateurs de test = ton email Google.

Copie le nouveau Client ID et secret dans le WSGI, puis **Reload**.

## 6. Vérifications

| URL | Attendu |
|---|---|
| `https://SaaSPharmacie.pythonanywhere.com/health/` | `{"status": "ok"}` |
| `https://SaaSPharmacie.pythonanywhere.com/` | recherche avec texte lisible |
| `https://SaaSPharmacie.pythonanywhere.com/espace-pharmacie/` | bouton Google |
| `https://SaaSPharmacie.pythonanywhere.com/api/docs/` | Swagger |

## 7. Compte admin en production

`POST /auth/admin/create/` est désactivé (`DEBUG=False`). Après une première connexion Google avec ton compte :

```bash
python manage.py shell -c "from apps.accounts.models import User; u=User.objects.get(email='TON_EMAIL_GOOGLE'); u.is_staff=True; u.is_superuser=True; u.save()"
```
