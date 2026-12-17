# Déploiement — choisir un hébergeur et passer en production

Notre stack : **Django 5.2 + DRF + PostgreSQL + fichiers statiques + HTTPS**. Les offres purement statiques (Cloudflare Pages, Netlify seuls) **ne conviennent pas** : il faut un hébergeur qui exécute du Python et fournit une base PostgreSQL.

> ⚠️ Les offres gratuites évoluent vite. Vérifiez toujours les conditions sur le site officiel de l'hébergeur avant de vous engager. Ce document donne la démarche, pas une garantie de prix.

## 1. Comparatif rapide (à vérifier)

| Hébergeur | Pour | Contre | Recommandation |
|---|---|---|---|
| **PythonAnywhere** | Django préinstallé, interface web, domaine `compte.pythonanywhere.com` (avec un point → **Google l'accepte**) | Base PostgreSQL selon l'offre ; réveil après inactivité ; ressources limitées | ⭐ **Meilleur point de départ pour tester** |
| **Render** | Web Service + PostgreSQL gratuit au début | Postgres gratuit expire après ~7 jours ; sommeil | Test rapide seulement |
| **Railway** | Crédit mensuel gratuit, Postgres facile | Pas « gratuit illimité » | Pilote court |
| **Fly.io** | VM + Postgres, bon pour scaled | Docker + CLI nécessaires | Plus technique |
| **Cloudflare Pages / Netlify** | Statique uniquement | ❌ pas de Django/Postgres | À écarter |

## 2. Pourquoi passer en prod peut régler Google

Google refusait `The given origin is not allowed` avec `localhost` (pas de point dans le domaine). Un domaine public comme `votrecompte.pythonanywhere.com` contient un point → l'origine `https://votrecompte.pythonanywhere.com` est valide et sera acceptée par Google Identity Services.

**Dans Google Cloud, remplace :**
- Origines JavaScript autorisées : `https://votrecompte.pythonanywhere.com`
- URI de redirection : `https://votrecompte.pythonanywhere.com/espace-pharmacie/`
- Domaines autorisés : `votrecompte.pythonanywhere.com`

## 3. Déploiement sur PythonAnywhere (procédure type)

### 3.1 Préparer le dépôt
Le code est sur GitHub : `https://github.com/J0nathansam/Pharmacie_SaaS.git`, branche `backend/fondations`.

### 3.2 Sur PythonAnywhere
1. Créer un compte → **Web** → **Add a new web app** → **Manual configuration** → **Python 3.11+**.
2. **Console Bash** :
   ```bash
   git clone https://github.com/J0nathansam/Pharmacie_SaaS.git
   cd Pharmacie_SaaS/backend
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements/prod.txt
   ```
3. **Fichier WSGI** (`/var/www/votrecompte_pythonanywhere_com_wsgi.py`) :
   ```python
   import os, sys
   path = "/home/votrecompte/Pharmacie_SaaS/backend"
   if path not in sys.path:
       sys.path.insert(0, path)
   os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings.prod"
   from django.core.wsgi import get_wsgi_application
   application = get_wsgi_application()
   ```
⚠️ **Ne jamais copier le `backend/.env` local sur l'hébergeur** : il contient des valeurs de développement et un Client ID lié à `localhost`. Créer un **nouveau Client ID Google pour le domaine de production** (voir `GOOGLE_LOGIN.md`).

4. **Variables d'environnement** (dans le fichier WSGI, avant `get_wsgi_application()`), **jamais dans Git** :
   ```python
   os.environ["DJANGO_SECRET_KEY"] = "..."
   os.environ["GOOGLE_CLIENT_ID"] = "..."
   os.environ["GOOGLE_CLIENT_SECRET"] = "..."
   os.environ["DATABASE_URL"] = "postgres://user:pass@host:5432/db"
   os.environ["DJANGO_ALLOWED_HOSTS"] = "votrecompte.pythonanywhere.com"
   os.environ["CORS_ALLOWED_ORIGINS"] = "https://votrecompte.pythonanywhere.com"
   os.environ["DJANGO_CSRF_TRUSTED_ORIGINS"] = "https://votrecompte.pythonanywhere.com"
   # Email SMTP OBLIGATOIRE en prod (sinon la récupération écrit dans les logs) :
   os.environ["EMAIL_BACKEND"] = "django.core.mail.backends.smtp.EmailBackend"
   os.environ["EMAIL_HOST"] = "smtp.votre-fournisseur.com"
   os.environ["EMAIL_PORT"] = "587"
   os.environ["EMAIL_HOST_USER"] = "no-reply@votre-domaine.fr"
   os.environ["EMAIL_HOST_PASSWORD"] = "..."
   os.environ["EMAIL_USE_TLS"] = "true"
   os.environ["DEFAULT_FROM_EMAIL"] = "no-reply@votre-domaine.fr"
   ```
   ⚠️ `DJANGO_SECRET_KEY` doit être généré (`python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`) et faire > 40 caractères. `prod.py` refuse une valeur faible.
5. **Static files** dans l'onglet Web :
   - URL : `/static/` → Directory : `/home/votrecompte/Pharmacie_SaaS/backend/staticfiles`
   - puis en console : `python manage.py collectstatic --noinput`
6. **Base de données** :

   > ⚠️ Sur le **forfait gratuit** PythonAnywhere, ni MySQL ni PostgreSQL ne sont disponibles sans upgrade payant. Pour ce pilote, `prod.py` utilise donc un fichier **SQLite persistant dans `/home/<votre-compte>/db.sqlite3`** (le home est conservé, contrairement au dépôt écrasé par Git). C'est une **solution temporaire de démonstration** : avant toute ouverture commerciale, migratez vers PostgreSQL en définissant `DATABASE_URL` — `prod.py` repassera automatiquement en PostgreSQL.

   ```bash
   DJANGO_SETTINGS_MODULE=config.settings.prod python manage.py migrate
   DJANGO_SETTINGS_MODULE=config.settings.prod python manage.py collectstatic --noinput
   ```
   ⚠️ Sans `DJANGO_SETTINGS_MODULE=config.settings.prod`, `manage.py` utilise `dev` et migrerait une base SQLite locale différente.

   Optionnel (recommandé), activer WAL une fois après le premier `migrate` :
   ```bash
   DJANGO_SETTINGS_MODULE=config.settings.prod python manage.py shell -c \
     "from django.db import connection; c=connection.cursor(); c.execute('PRAGMA journal_mode=WAL'); print(c.fetchone())"
   ```

   **Vraie base PostgreSQL gratuite (recommandé) :** créez une base sur **Supabase** ou **Neon** (tiers gratuit), copiez leur `DATABASE_URL`, définissez-la dans le WSGI — aucun changement de code nécessaire.
7. **Redémarrer** l'application depuis l'onglet Web.

## 4. Vérifications après déploiement

| Test | Attendu |
|---|---|
| `https://votrecompte.pythonanywhere.com/health/` | `{"status": "ok"}` |
| `https://.../` | page de recherche avec texte lisible |
| `https://.../espace-pharmacie/` | bouton Google affiché |
| `https://.../api/docs/` | Swagger |
| Clic Google | fenêtre Google s'ouvre, connexion, `GET /auth/me/` renvoie email + pharmacie |

✓ Si le domaine est public, l'erreur `The given origin is not allowed` doit disparaître (attendre 1-2 min après modification Google Cloud).

## 5. Alternatives

- **Render** : créer un Web Service depuis GitHub, `build: pip install -r requirements/prod.txt`, `start: gunicorn config.wsgi:application`, ajouter PostgreSQL. Attention à l'expiration du free Postgres.
- **Railway** : `railway up`, ajouter un service PostgreSQL, définir les variables d'env.

## 6. Sécurité prod (déjà dans `settings/prod.py`)

- `DEBUG=False`, `SECRET_KEY` obligatoire
- HTTPS forcé, HSTS, cookies `Secure`/`HttpOnly`
- `ALLOWED_HOSTS` et `CORS_ALLOWED_ORIGINS` explicites
- Aucun secret dans Git (`.env` ignoré)
