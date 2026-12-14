# À FAIRE AVANT LA PRODUCTION — Pharmacie_SaaS

**Date :** 15 décembre 2026
**Destinataires :** le propriétaire (backend/API, décisions métier) **et** son pote (frontend, rendu visuel).
**État actuel :** tous les lots 0 → 6 sont livrés sur la branche `backend/fondations` ; 211 tests verts, couverture ~90 %. Rien n'est encore déployé.

> Ce document est la checklist de sortie. Cochez chaque case au fur et à mesure. Ne pas passer à l'étape suivante si l'étape courante n'est pas validée.

---

## 0. Rappel : ce qui existe déjà

### Backend (Django 5.2 / DRF / PostgreSQL en prod, SQLite en dev)
- Auth **Google OIDC exclusivement** — aucun mot de passe utilisateur stocké.
- Validation et normalisation de l'email du pharmacien (récupération de compte silencieuse).
- Pharmacies, memberships, **isolation stricte** (une pharmacie ne peut pas voir les données d'une autre).
- Catalogue, synonymes FR/EN, recherche multi-médicaments, tri serveur, fraîcheur 2/7 j, distance.
- Stock, confirmation globale, import CSV sécurisé, rôles d'écriture.
- Abonnements, période de grâce, paiements sans secret, reçu numéroté, journal d'audit.
- API versionnée documentée : `/api/v1/`, schéma `/api/schema/`, Swagger `/api/docs/`.

### Frontend (`templates/` — câblé sur l'API, avec l'accord des deux)
- Recherche et espace pharmacie sans données fictives.
- PWA : manifest, service worker prudent (jamais de cache de données API), icônes.
- Traductions FR/EN/RN extraites dans `pwa/i18n/` (93 clés).
- Pages légales servies par Django.

### Preuves
- Rapports TDD : `.claude/tdd/` (un par lot).
- Contrat frontend : `docs/CONTRAT_API_FRONTEND.md`.
- Mémoire locale (non suivie par Git) : `opencode.md`.

---

## 1. TESTER EN LOCAL (à faire en premier, par vous deux)

### 1.1 Lancer le site

```bash
cd /home/charles/Projets_Python/Pharmacie_SaaS/backend
.venv/bin/python manage.py runserver 0.0.0.0:8000
```

Ouvrir :

| Page | URL |
|---|---|
| Recherche publique | http://localhost:8000/ |
| Espace pharmacie | http://localhost:8000/espace-pharmacie/ |
| Pages légales | http://localhost:8000/pages-legales/ |
| Documentation API | http://localhost:8000/api/docs/ |
| Test recherche | http://localhost:8000/api/v1/search/?medicaments=Paracétamol |

Si la base est vide :

```bash
.venv/bin/python manage.py migrate
```

Des données de démo (2 médicaments, 1 pharmacie valide avec stock et abonnement actif) sont déjà présentes dans `db.sqlite3` sur cette machine. Sur une machine neuve, il faudra les recréer ou prévoir une commande `seed` (à ajouter si souhaité).

### 1.2 Vérifier SANS Google (important — demandé explicitement)

Le vrai parcours Google nécessite un `GOOGLE_CLIENT_ID`. Pour valider le **reste** de l'application sans attendre Google, utilisez l'API directement avec la session Django :

**Vérification rapide via le shell Django :**

```bash
cd backend
.venv/bin/python - <<'PY'
import os, django, json
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
django.setup()
from django.test import Client
c = Client()

# 1. Catalogue public
r = c.get('/api/v1/catalog/medicines/')
print('catalogue :', r.status_code, [m['name'] for m in r.json()['data']])

# 2. Recherche publique (aucune session nécessaire)
r = c.get('/api/v1/search/', {'medicaments': 'Paracétamol'})
print('recherche :', r.status_code, json.dumps(r.json()['data'], ensure_ascii=False))

# 3. Récupération de compte : toujours 202, même email inconnu
r = c.post('/api/v1/auth/recover/', {'email': 'inconnu@example.bi'}, content_type='application/json')
print('récupération :', r.status_code)

# 4. Documentation OpenAPI
print('schéma :', c.get('/api/schema/').status_code)
PY
```

Résultat attendu : catalogue 200 avec des noms, recherche 200 avec au moins un résultat, récupération **202**, schéma 200.

**Vérification navigateur sans Google :**
- La page de recherche (`/`) doit afficher les médicaments du catalogue et un résultat après « Chercher ».
- Les pages légales et le manifest PWA doivent charger (F12 → onglet Application → Manifest).
- L'espace pharmacie affichera « erreur » à la connexion : c'est **normal sans `GOOGLE_CLIENT_ID`**. Le tester avec un vrai client Google à l'étape 3.

**Astuce pour tester les endpoints privés sans Google :** connectez un utilisateur de test via le backend Google simulé :

```bash
cd backend
.venv/bin/python - <<'PY'
import os, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.dev')
django.setup()
from apps.accounts.models import User
from apps.pharmacies.models import Pharmacy, Membership
u, _ = User.objects.get_or_create(email='test@pharmacie.bi', google_sub='test-local',
                                  defaults={'full_name':'Pharmacien test'})
p, _ = Pharmacy.objects.get_or_create(name='Pharmacie test', defaults={'status':'validee'})
Membership.objects.get_or_create(user=u, pharmacy=p, defaults={
    'role':'titulaire', 'status':'accepte'})
print('Utilisateur de test :', u.email, '| pharmacie :', p.name)
PY
```

⚠️ **Ce test est purement local.** Aucun mot de passe n'est créé ni stocké. Ne jamais reproduire cette manipulation en production.

### 1.3 Checklist des tests locaux

- [ ] `manage.py runserver` démarre sans erreur.
- [ ] `/` affiche la recherche et renvoie un résultat.
- [ ] `/api/docs/` s'ouvre et liste les endpoints.
- [ ] `/api/v1/auth/recover/` renvoie 202 pour un email inconnu.
- [ ] Le service worker est enregistré (F12 → Application → Service Workers).
- [ ] `pytest -q --no-cov` → 211 passed.

---

## 2. CE QUE LE POTE DOIT VÉRIFIER (frontend)

- [ ] Ouvrir `/` sur **téléphone Android (Chrome)** et **iPhone (Safari)** : contraste au soleil, boutons ≥ 44 px, pas de débordement.
- [ ] Sélecteur de langue FR/EN/RN : tous les textes changent, y compris les messages d'erreur.
- [ ] Tester « Ajouter un médicament » puis « Chercher » : les résultats correspondent au catalogue.
- [ ] Vérifier l'affichage de `d = 999` : doit montrer « — », **jamais** « 999 km ».
- [ ] Vérifier le message sur les termes ambigus (`data.ambiguous`) : « médicament non reconnu ».
- [ ] PWA : « Installer l'application » dans Chrome Android ; sur iPhone, Safari → Partager → « Sur l'écran d'accueil ».
- [ ] Couper le réseau après chargement : aucun stock ancien ne doit être présenté comme actuel ; message clair « données indisponibles ».
- [ ] **Aucune donnée sensible** ne doit apparaître dans le cache navigateur (F12 → Application → Local Storage / Cache Storage) : ni email, ni `google_sub`, ni référence de paiement.
- [ ] Définir `window.GOOGLE_CLIENT_ID` avant le chargement du script Google (à toi de fournir la valeur réelle, voir §3).

---

## 3. CE QUE LE PROPRIÉTAIRE DOIT FAIRE (backend / décisions)

### 3.1 Config Google (bloquant pour la connexion)

- [ ] Créer un projet Google Cloud, activer **Google Identity Services / OpenID Connect**.
- [ ] Récupérer le `CLIENT_ID` (et le secret côté serveur).
- [ ] Renseigner `GOOGLE_CLIENT_ID` et `GOOGLE_CLIENT_SECRET` dans les variables d'environnement de prod.
- [ ] Transmettre le `CLIENT_ID` au pote pour `window.GOOGLE_CLIENT_ID`.
- [ ] Vérifier côté serveur : signature, `iss`, `aud`, `exp`, `nonce` — déjà implémenté dans `apps/accounts/services.py`.
- [ ] Ne jamais mettre le secret dans le frontend ni dans Git.

### 3.2 Décisions métier à confirmer

| # | Décision | État actuel (hypothèse) |
|---|---|---|
| D1 | Prix exact des formules | Pilote 0 FBu / 60 j ; mensuel/annuel à définir dans `Plan` |
| D5 | Remboursement | Changement de statut `valide → rembourse` seulement, sans calcul automatique |
| D9 | Rôle « agent espèces » | Validation par `is_staff` ; à affiner si un agent non-staff doit encaisser |
| D12bis | kirundi / swahili | RN déjà présent côté frontend ; backend FR/EN seulement |
| Q8 | Seuils fraîcheur 2/7 j et grâce 7 j | Confirmés par défaut, configurables via `.env` |

### 3.3 Sécurité avant prod

- [ ] `DEBUG = False`, `SECRET_KEY` fort (variable d'environnement, jamais commitée).
- [ ] `ALLOWED_HOSTS` avec le vrai domaine.
- [ ] `CORS_ALLOWED_ORIGINS` avec l'origine exacte du frontend (jamais `*`).
- [ ] HTTPS forcé, HSTS, cookies `Secure`/`HttpOnly`/`SameSite` (déjà en `settings/prod.py`).
- [ ] Vérifier qu'aucun secret n'est commité : `grep -r "sk-\|SECRET_KEY *=" backend --include='*.py'`.
- [ ] Limitation des tentatives (axes) active en prod.
- [ ] Aucun `eval`/`exec` dans l'import CSV (déjà vérifié : 0 occurrence).

### 3.4 Données & base

- [ ] Choisir l'hébergeur et PostgreSQL géré (le plan de création parle de ~25 $/mois — à vérifier).
- [ ] `DATABASE_URL` pointant vers PostgreSQL (plus SQLite).
- [ ] `python manage.py migrate` sur la base de prod (jamais de migration destructive sans sauvegarde).
- [ ] `python manage.py collectstatic` pour servir CSS/JS/manifest/icônes.
- [ ] Sauvegarde automatique hebdomadaire + **procédure de restauration testée**.
- [ ] Renseigner les médicaments réels du catalogue (synonymes, formes, dosages) — actuellement 2 entrées de démo.
- [ ] Renseigner les vraies pharmacies (statut `validee`, abonnement actif) après vérification de leur autorisation d'exercer.

### 3.5 Dépendances manquantes

- [ ] Installer `google-auth` (vérification réelle des jetons en prod ; import paresseux en dev/test).
- [ ] Installer `ruff` et lancer `ruff check backend/` (lint non exécuté jusqu'ici).
- [ ] Vérifier `requirements/base.txt` complet (psycopg[binary], Pillow exclus du minimal).

### 3.6 Juridique / conformité (à faire valider par une personne compétente)

- [ ] ABREMA : autorisation de publier stocks et prix ?
- [ ] OBR : obligations fiscales et enregistrement de l'activité.
- [ ] Juriste : loi burundaise sur les données personnelles.
- [ ] Remplacer les `[crochets]` dans les pages légales (nom de l'exploitant, adresse, email, délais...).
- [ ] Politique de remboursement définie avant le lancement payant.

### 3.7 Pilote puis lancement

- [ ] Visiter 10 pharmacies ; objectifs : ≥ 6 acceptent la mise à jour quotidienne, ≥ 3 prêtes à payer.
- [ ] Pilote gratuit : 10 pharmacies sur une zone.
- [ ] Passage au payant : 8/10 actives par semaine, 6/10 recherches avec résultat, ≥ 3 abonnements promis.

---

## 4. ORDRE RECOMMANDÉ (résumé)

1. **§1** — tester en local (vous deux, sans Google).
2. **§2** — le pote valide mobile / accessibilité / PWA et reçoit le `CLIENT_ID`.
3. **§3.1** — configurer Google.
4. **§3.3 + §3.4 + §3.5** — durcir la prod (secrets, HTTPS, Postgres, dépendances).
5. **§3.2** — trancher les décisions métier.
6. **§3.6** — faire valider le juridique.
7. **§3.7** — pilote puis lancement payant.

---

## 5. Commandes utiles

```bash
# Tests
cd backend && .venv/bin/pytest -q --no-cov
cd backend && .venv/bin/pytest --cov=apps --cov-report=term-missing -q

# Vérification Django
cd backend && .venv/bin/python manage.py check
cd backend && .venv/bin/python manage.py makemigrations --check --dry-run

# Prod
cd backend && .venv/bin/python manage.py collectstatic --noinput
cd backend && .venv/bin/python manage.py migrate
```

## 6. Définition de « prêt pour la prod »

- [ ] Tous les tests verts (211) et couverture ≥ 80 %.
- [ ] `manage.py check` sans erreur.
- [ ] Aucun secret dans Git.
- [ ] Google configuré et testé avec un compte réel.
- [ ] PostgreSQL, HTTPS, sauvegardes en place.
- [ ] Pages légales relues par un juriste.
- [ ] Pilote validé selon les objectifs du §3.7.
