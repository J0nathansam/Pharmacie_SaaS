# Backend — Pharmacie SaaS

Backend Django/DRF (PostgreSQL en production, SQLite en mémoire pour les tests).
**Authentification : Google OIDC exclusivement — aucun mot de passe utilisateur n'est stocké.**
Le frontend (`../templates/`) n'est pas modifié ici.

## Démarrage

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements/dev.txt
cp .env.example .env          # valeurs factices, à remplacer en prod
.venv/bin/python manage.py migrate
.venv/bin/python manage.py runserver
```

Tests (TDD, couverture ≥ 80 %) :

```bash
.venv/bin/pytest                       # suite complète
.venv/bin/pytest --cov=apps/accounts --cov-report=term-missing
.venv/bin/ruff check .
```

API : `/api/v1/` · schéma OpenAPI : `/api/schema/` · documentation : `/api/docs/`.

## Variables d'environnement

Voir `.env.example`. Aucun secret réel ne doit être commité. En production,
`DJANGO_SECRET_KEY`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` et `DATABASE_URL`
sont obligatoires et `DEBUG=false`.

## État d'avancement

- [x] Lot 0 — fondations (settings, API versionnée, OpenAPI, `.env.example`, docker-compose)
- [ ] Lot 1 — accounts, validation email, auth Google, récupération (TDD en cours)
- [ ] Lots 2+ — pharmacies, catalogue, stock, recherche, abonnements, admin

Le rapport de preuve TDD est dans `../.claude/tdd/accounts-email.tdd.md`.
