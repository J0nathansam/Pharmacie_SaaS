# Backend — Pharmacie SaaS

Django 5.2 + Django REST Framework. PostgreSQL en production, SQLite en mémoire pour les tests.
**Authentification : Google OIDC exclusivement — aucun mot de passe utilisateur n'est stocké.**

Le frontend (`../templates/`) est câblé sur cette API et servi par l'app `apps.frontend`.

## Démarrage local

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements/minimal.txt   # ou dev.txt si le réseau le permet
cp .env.example .env
.venv/bin/python manage.py migrate
.venv/bin/python manage.py runserver 0.0.0.0:8000
```

Pages : `/` (recherche), `/espace-pharmacie/`, `/pages-legales/`.
API : `/api/v1/` · OpenAPI : `/api/schema/` · Swagger : `/api/docs/`.

## Tests (TDD, couverture ≥ 80 %)

```bash
.venv/bin/pytest -q --no-cov
.venv/bin/pytest --cov=apps --cov-report=term-missing -q
.venv/bin/python manage.py check
.venv/bin/python manage.py makemigrations --check --dry-run
```

211 tests verts, couverture ~90 %. Rapports de preuve : `../.claude/tdd/`.

## Applications

| App | Rôle |
|---|---|
| `accounts` | User sans mot de passe, `GoogleOIDCBackend`, validation email, récupération |
| `pharmacies` | Pharmacy, Membership, statuts, pharmacie active, URLs publiques/admin |
| `catalog` | Medicine, MedicineSynonym, résolution des termes (fautes sécurisées) |
| `stocks` | StockItem, confirmation globale, import CSV sécurisé |
| `search` | recherche multi-médicaments, tri serveur, distance, SearchLog anonymisé |
| `subscriptions` | Plan (BIF), Subscription, période de grâce |
| `payments` | Payment, Receipt, validation admin |
| `audit` | AuditLog append-only (table `pharmacies_auditlog` conservée) |
| `frontend` | rendu des pages `templates/` |

## Variables d'environnement

Voir `.env.example` (valeurs factices). Aucun secret réel ne doit être commité.
En production : `DEBUG=false`, `SECRET_KEY`, `DATABASE_URL` (PostgreSQL), `GOOGLE_CLIENT_ID`,
`GOOGLE_CLIENT_SECRET`, `DJANGO_ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`.

`SEARCH_DISTANCE_ORIGIN_LAT/LON` : centre de référence pour la distance (Bujumbura).
`FRESHNESS_RECENT_DAYS` / `FRESHNESS_STALE_DAYS` / `SUBSCRIPTION_GRACE_DAYS` : seuils métier.

## Avant la production

Voir [`../docs/a_faire_avant_la_prod.md`](../docs/a_faire_avant_la_prod.md) : configuration Google,
décisions métier, sécurité, base, juridique, pilote. Test local sans Google y est expliqué.

## État d'avancement

- [x] Lot 0 — fondations (settings, API versionnée, OpenAPI, `.env.example`, docker-compose)
- [x] Lot 1 — accounts, validation email, auth Google, récupération
- [x] Lot 2 — pharmacies, memberships, isolation multi-pharmacie
- [x] Lot 3 — catalogue, recherche, fraîcheur, distance
- [x] D3/D4 — distance Haversine, tolérance fautes sécurisée
- [x] Lot 4 — stock, confirmation, import CSV, rôles (D12)
- [x] Lot 5 — abonnements, paiements, reçus, audit, visibilité publique
- [x] Lot 6 — câblage frontend, PWA, traductions
