# CE QUI RESTE À FAIRE — Pharmacie_SaaS

**Date :** 17 décembre 2026
**État actuel :** site en ligne sur `https://SaaSPharmacie.pythonanywhere.com` (PythonAnywhere gratuit), connexion Google ✅, emails Resend ✅ (expéditeur `onboarding@resend.dev`).

Ce document rassemble les actions restantes, dans l'ordre, avec les chemins exacts.

---

## 1. OÙ SONT LES FICHIERS STATIQUES (et comment les modifier)

### 1.1 Les sources (à modifier ici, sur ton poste)

```
Pharmacie_SaaS/
├── static/                      # ← SOURCES des fichiers statiques
│   ├── css/                     # interface.css, espace.css, legales.css, inscription.css
│   ├── js/                      # interface.js, espace.js, legales.js, ...
│   └── i18n/                    # fr.json, en.json, rn.json (traductions)
├── pwa/                         # ← SOURCES de la PWA
│   ├── manifest.json
│   ├── sw.js                    # service worker
│   ├── icon.svg
│   └── icon-maskable.svg
└── templates/                   # les pages Django (base.html, recherche.html, ...)
```

⚠️ **Ne jamais modifier directement** `backend/staticfiles/` sur PythonAnywhere : c'est un dossier **généré** par `collectstatic` (écrasé à chaque déploiement). Modifie toujours les sources dans `static/`, `pwa/` ou `templates/`.

### 1.2 Le chemin sur PythonAnywhere

| Rôle | Chemin |
|---|---|
| Sources (clone Git) | `/home/SaaSPharmacie/Pharmacie_SaaS/` |
| CSS/JS/i18n sources | `/home/SaaSPharmacie/Pharmacie_SaaS/static/` |
| PWA sources | `/home/SaaSPharmacie/Pharmacie_SaaS/pwa/` |
| Templates | `/home/SaaSPharmacie/Pharmacie_SaaS/templates/` |
| **Statiques servis (générés)** | `/home/SaaSPharmacie/Pharmacie_SaaS/backend/staticfiles/` |
| **WSGI (hors Git)** | `/var/www/saaspharmacie_pythonanywhere_com_wsgi.py` |
| **Variables d'env (hors Git)** | `/home/SaaSPharmacie/prod_env.sh` |
| Base SQLite pilote | `/home/SaaSPharmacie/db.sqlite3` |

### 1.3 Procédure pour modifier un fichier statique

**Sur ton poste :**
```bash
cd /home/charles/Projets_Python/Pharmacie_SaaS
# modifier static/css/interface.css (par ex.)
git add static/css/interface.css
git commit -m "style: ..."
git push origin backend/fondations
```

**Sur PythonAnywhere :**
```bash
cd ~/Pharmacie_SaaS
git fetch origin
git reset --hard origin/backend/fondations
cd backend
source .venv/bin/activate
source ~/prod_env.sh
python manage.py collectstatic --noinput --clear
```
Puis **Reload** dans l'onglet Web, et **Ctrl+F5** dans le navigateur.

💡 `STATICFILES_DIRS` dans `backend/config/settings/base.py` pointe sur `../static` et `../pwa` — c'est pour ça que `collectstatic` les copie dans `backend/staticfiles/`.

---

## 2. EMAILS — personnalisation et réponses

### 2.1 État actuel ✅

- Backend `apps/accounts/email_backend.py` envoie via **l'API Resend** (HTTPS, pas de SMTP — PythonAnywhere bloque les ports SMTP sortants).
- Expéditeur actuel : `onboarding@resend.dev` (domaine de test Resend).
- Destinataire possible pour l'instant : **ton propre email** uniquement (`charleslebon4707@gmail.com`).
- Clé dans `~/prod_env.sh` : `RESEND_API_KEY`.

### 2.2 Décision du propriétaire (17/12/2026)

> **On reste avec Resend pour les tests pour le moment.** Pour la personnalisation
> définitive des emails (expéditeur `no-reply@ton-domaine`), on fera un **upgrade
> PythonAnywhere** plutôt que de configurer Resend avec un domaine vérifié.
> L'upgrade PythonAnywhere débloquera notamment le SMTP sortant et/ou un domaine
> personnalisé — à faire plus tard, quand on achètera le nom de domaine.

**À faire plus tard (upgrade PythonAnywhere) :**
1. Acheter un nom de domaine (ex. `medicaments.bi`, ~10-15 $/an).
2. Pointer le domaine vers PythonAnywhere (CNAME/A chez le registrar).
3. Ajouter le domaine dans PythonAnywhere → Web → Domaines.
4. Passer le compte PythonAnywhere à un forfait payant (SMTP sortant débloqué).
5. Remplacer dans `~/prod_env.sh` :
   ```bash
   export EMAIL_BACKEND="django.core.mail.backends.smtp.EmailBackend"
   export EMAIL_HOST="smtp.ton-fournisseur.com"
   export EMAIL_PORT="587"
   export EMAIL_HOST_USER="no-reply@ton-domaine.bi"
   export EMAIL_HOST_PASSWORD="..."
   export EMAIL_USE_TLS="true"
   export DEFAULT_FROM_EMAIL="no-reply@ton-domaine.bi"
   ```
6. **Reload** sur PythonAnywhere.

⚠️ Le backend Resend (`apps/accounts/email_backend.py`) reste en place et fonctionnel :
on pourra revenir dessus à tout moment en remettant
`EMAIL_BACKEND="apps.accounts.email_backend.ResendEmailBackend"`.

### 2.3 Pour recevoir les RÉPONSES des pharmaciens

Resend = **envoi seulement** (pas de boîte de réception). Il faut une adresse de réception :

- **Option simple** : utiliser ton Gmail avec un alias (ex. `contact@ton-domaine` redirigé vers Gmail via les paramètres Gmail).
- **Option propre** : Zoho Mail (plan gratuit) ou Google Workspace pour héberger `contact@ton-domaine.bi`.
- Mettre cette adresse dans les templates d'email (« Pour répondre, écrivez à contact@… »).

### 2.4 Personnaliser le CONTENU des emails

Je peux créer des templates Django dans `templates/emails/` :
- `recuperation.txt` / `recuperation.html` — lien de récupération avec le nom du pharmacien,
- `confirmation_inscription.html` — « Votre dossier est soumis »,
- ` validation_paiement.html` — reçu numéroté.

Et les utiliser avec `django.template.loader.render_to_string` dans `apps/accounts/services.py`.
Traduction via les fichiers `i18n/*.json` (FR/EN/RN) — à faire quand tu auras le domaine.

---

## 3. ADMIN — se connecter et droits

### 3.1 Connexion

Même parcours que les pharmaciens :
1. https://SaaSPharmacie.pythonanywhere.com/espace-pharmacie/ → **Continuer avec Google**.
2. Puis promotion via le shell (une seule fois) :
```bash
cd ~/Pharmacie_SaaS/backend
source .venv/bin/activate
source ~/prod_env.sh
python manage.py shell -c "from apps.accounts.models import User; u=User.objects.get(email='charleslebon4707@gmail.com'); u.is_staff=True; u.is_superuser=True; u.save(); print('Admin OK')"
```
3. **Reload** puis F5 sur la page.

### 3.2 Email admin

L'email admin = ton email Google (`charleslebon4707@gmail.com`). Il vient de Google, pas du code.
Pour recevoir les **notifications** (nouvelle inscription, paiement), utiliser Resend avec `recipient_list=['charleslebon4707@gmail.com']` dans les services — à brancher quand on ajoutera les templates.

---

## 4. CHECKLIST FINALE AVANT PILOTE

- [ ] Acheter un nom de domaine + le configurer sur PythonAnywhere.
- [ ] **Upgrade PythonAnywhere** pour le SMTP sortant, puis passer de Resend au SMTP avec `no-reply@ton-domaine.bi` (voir §2.2). Resend reste utilisé pour les tests jusque-là.
- [ ] Configurer une adresse de réception (`contact@…`) pour les réponses.
- [ ] Créer les templates d'emails personnalisés (avec le nom du pharmacien).
- [ ] Promouvoir le compte admin (ci-dessus).
- [ ] Vider la base de démo locale et importer les vraies pharmacies (catalogue, stocks).
- [ ] Faire valider les pages légales par un juriste (crochets `[nom de l'exploitant]`…).
- [ ] Renseigner les prix des formules dans la table `Plan` (actuellement pilote 0 FBu).
- [ ] Sauvegarde hebdomadaire de `/home/SaaSPharmacie/db.sqlite3`.
- [ ] Avant l'ouverture commerciale : migrer vers PostgreSQL (Supabase/Neon gratuit) en définissant `DATABASE_URL` — `prod.py` repassera automatiquement en Postgres.
- [ ] Installer `google-auth` + `requests` + `ruff` et lancer `ruff check backend/`.

---

## 5. COMMANDES UTILES

```bash
# Sur PythonAnywhere
cd ~/Pharmacie_SaaS/backend
source .venv/bin/activate
source ~/prod_env.sh
python manage.py check --deploy
python manage.py migrate
python manage.py collectstatic --noinput --clear
python manage.py shell
```

```bash
# Sur ton poste (avant de pousser)
cd /home/charles/Projets_Python/Pharmacie_SaaS
git add -A && git commit -m "..." && git push origin backend/fondations
```

Voir aussi : `docs/a_faire_avant_la_prod.md`, `docs/DEPLOIEMENT.md`, `docs/CLONER_ET_DEPLOYER.md`, `docs/GOOGLE_LOGIN.md`.
