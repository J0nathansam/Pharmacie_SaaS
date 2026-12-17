# Pharmacie_SaaS

SaaS multi-pharmacies pour le Burundi : les patients recherchent un ou plusieurs médicaments et voient quelles pharmacies déclarent les avoir en stock ; les pharmacies gèrent leur profil et leur disponibilité ; les administrateurs vérifient les établissements et les paiements.

**Principe directeur :** la fiabilité de l'information. Aucune disponibilité inventée, aucun stock ancien présenté comme actuel, aucune donnée privée d'une pharmacie visible par une autre.

---

## État du projet

Tous les lots de développement (0 → 6) sont livrés sur la branche `backend/fondations` :

- ✅ Backend Django 5.2 / DRF / PostgreSQL (SQLite en dev)
- ✅ API versionnée `/api/v1/`, schéma OpenAPI `/api/schema/`, Swagger `/api/docs/`
- ✅ Authentification **Google OIDC exclusivement** — aucun mot de passe utilisateur stocké
- ✅ Validation/normalisation de l'email (récupération de compte silencieuse)
- ✅ Isolation multi-pharmacie, catalogue, synonymes, recherche, fraîcheur 2/7 j, distance
- ✅ Stock, confirmation globale, import CSV sécurisé
- ✅ Abonnements, paiements, reçu numéroté, journal d'audit
- ✅ Frontend existant câblé sur l'API (recherche + espace pharmacie)
- ✅ PWA prudente (jamais de cache de données API), traductions FR/EN/RN
- ✅ **211 tests verts**, couverture ~90 %

📄 Avant la mise en production : [`docs/a_faire_avant_la_prod.md`](docs/a_faire_avant_la_prod.md)

---

## Lancer le site en local

```bash
cd backend
.venv/bin/python manage.py runserver 0.0.0.0:8000
```

| Page | URL |
|---|---|
| Recherche publique | http://localhost:8000/ |
| Espace pharmacie | http://localhost:8000/espace-pharmacie/ |
| Pages légales | http://localhost:8000/pages-legales/ |
| Documentation API | http://localhost:8000/api/docs/ |
| Exemple de recherche | http://localhost:8000/api/v1/search/?medicaments=Paracétamol |

Si la base est vide :

```bash
cd backend
.venv/bin/python manage.py migrate
```

Des données de démonstration sont déjà présentes dans `backend/db.sqlite3` sur cette machine (2 médicaments, 1 pharmacie validée avec stock et abonnement actif).

> La connexion Google nécessite un vrai `GOOGLE_CLIENT_ID`. Le reste de l'application (recherche, API, pages, PWA) se teste **sans Google** : voir la procédure détaillée dans [`docs/a_faire_avant_la_prod.md §1`](docs/a_faire_avant_la_prod.md).

### Installation depuis zéro

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements/minimal.txt
cp .env.example .env
.venv/bin/python manage.py migrate
.venv/bin/python manage.py runserver
```

### Tests

```bash
cd backend
.venv/bin/pytest -q --no-cov
.venv/bin/pytest --cov=apps --cov-report=term-missing -q
.venv/bin/python manage.py check
```

---

## Structure du dépôt

```
Pharmacie_SaaS/
├── README.md                      # ce fichier
├── docs/                          # cahier des charges, audits, architecture, plan, contrat API, checklist prod
│   ├── AUDIT_EXISTANT.md
│   ├── MAPPING_FONCTIONNALITES.md
│   ├── ARCHITECTURE_TECHNIQUE.md
│   ├── MODELE_DONNEES.md
│   ├── PLAN_IMPLEMENTATION.md
│   ├── QUESTIONS_A_VALIDER.md
│   ├── CONTRAT_API_FRONTEND.md
│   └── a_faire_avant_la_prod.md   # ⬅ checklist avant production
├── cahier_pharmacies/             # cahier des charges (MD), plan de création (PDF + TXT)
├── templates/                     # templates Django (héritage de base.html)
│   ├── base.html                  # layout, {% load static %}, manifest, SW, GOOGLE_CLIENT_ID
│   ├── recherche.html             # recherche publique
│   ├── espace_pharmacie.html      # espace pharmacie
│   ├── pages_legales.html         # pages légales
│   └── mentions_legales.html      # variante autonome des pages légales
├── static/                        # fichiers statiques (collectstatic)
│   ├── css/{interface,espace,legales}.css
│   ├── js/{interface,espace,legales}.js
│   └── images/                    # icônes SVG supplémentaires éventuelles
├── pwa/                           # manifest, service worker, icônes, traductions FR/EN/RN
│   ├── manifest.json
│   ├── sw.js
│   ├── icon.svg / icon-maskable.svg
│   └── i18n/{fr,en,rn}.json
├── backend/                       # application Django
│   ├── manage.py
│   ├── config/                    # settings (base/dev/test/prod), urls, WSGI/ASGI
│   ├── api/v1/urls.py             # toutes les routes /api/v1/
│   ├── apps/
│   │   ├── accounts/              # User sans mot de passe, auth Google, récupération
│   │   ├── pharmacies/            # Pharmacy, Membership, AuditLog (réexport)
│   │   ├── catalog/               # Medicine, MedicineSynonym, endpoint catalogue
│   │   ├── stocks/                # StockItem, confirmation, import sécurisé
│   │   ├── search/                # recherche publique, tri, distance, SearchLog
│   │   ├── subscriptions/         # Plan, Subscription, grâce
│   │   ├── payments/              # Payment, Receipt, validation admin
│   │   ├── audit/                 # journal append-only
│   │   └── frontend/              # rendu des pages templates/
│   ├── requirements/              # base/dev/test/prod/minimal
│   ├── .env.example               # valeurs factices, aucun secret
│   ├── docker-compose.yml         # PostgreSQL de développement
│   ├── pytest.ini / .coveragerc
│   └── README.md                  # documentation backend
├── .claude/tdd/                   # rapports de preuve TDD (un par lot)
└── opencode.md                    # mémoire locale (non suivie par Git)
```

---

## Décisions structurantes

| Sujet | Choix |
|---|---|
| Stack backend | Django + DRF + PostgreSQL (le React/Supabase du plan de création a été écarté : le cahier détaillé est postérieur et impératif) |
| Authentification | Google OIDC uniquement — Google vérifie l'identité, le backend gère les droits |
| Mot de passe | **Aucun mot de passe utilisateur stocké** |
| Email | Validé et normalisé côté serveur (unicité non imposée : deux `sub` Google avec le même email restent deux comptes) |
| Frontend | Prototype HTML/CSS/JS conservé et câblé sur l'API, pas de migration framework |
| Isolation | Toutes les données privées filtrées par la pharmacie active issue de la session serveur |

---

## Documentation

- **Avant la prod** : [`docs/a_faire_avant_la_prod.md`](docs/a_faire_avant_la_prod.md) — checklist complète propriétaire + pote
- **Contrat API ↔ frontend** : [`docs/CONTRAT_API_FRONTEND.md`](docs/CONTRAT_API_FRONTEND.md)
- **Architecture / modèle de données / plan** : voir `docs/`
- **Preuves TDD** : `.claude/tdd/`
- **Backend détaillé** : [`backend/README.md`](backend/README.md)

Licence / contact : à définir par les porteurs du projet.
