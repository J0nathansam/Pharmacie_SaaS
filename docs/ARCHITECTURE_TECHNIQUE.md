# ARCHITECTURE_TECHNIQUE.md — Architecture cible (backend)

**Date :** 13 décembre 2026
**Statut :** proposition à valider avant implémentation.

## 1. Choix de stack (conforme §7.2 du cahier)

| Couche | Choix | Justification |
|---|---|---|
| Backend | Python 3.12 + Django 5.x | Cahier §7.2 ; sécurité intégrée (CSRF, ORM paramétré, hachage) |
| API | Django REST Framework | Sérialiseurs = validation centralisée (point critique email) |
| Base | PostgreSQL 16 | `pg_trgm` pour recherche tolérante ; contraintes d'unicité sur email normalisé |
| Auth | **Google OIDC exclusif** (Google Identity Services) + session Django (cookies `HttpOnly`, `SameSite`) | **Décision propriétaire : aucun mot de passe stocké, Google vérifie l'identité** ; le backend gère les droits ; §6.1 |
| Frontend | **HTML/CSS/JS existant dans `templates/`, non modifié sans accord** | Contrainte du propriétaire + §0 du cahier — **la stack React/Vite du plan de création est écartée (voir Q24)** |
| Config | `django-environ`, secrets par variables d'environnement | §11.1 : aucun secret dans Git |
| Tests | `pytest` + `pytest-django` + `factory_boy` | TDD obligatoire, couverture ≥ 80 % |
| Docs API | `drf-spectacular` (OpenAPI) | §7.3 : API documentée |
| Déploiement | Docker Compose (dev/staging), à valider pour la prod | §14 : ne pas dépendre d'une offre gratuite |

> Postgres en production : si l'hébergeur retenu ne le fournit pas, prévoir un service géré. À valider (Q13).

## 2. Arborescence backend proposée (nouvelle, sans toucher au frontend)

```
backend/
├── manage.py
├── config/
│   ├── settings/{base,dev,test,prod}.py
│   ├── urls.py                       # inclusion /api/v1/
│   └── celery.py                     # différé si nécessaire (récupération de compte)
├── apps/
│   ├── accounts/                     # User, validation email, auth Google, liaison/récupération
│   │   ├── models.py                 # User SANS champ password
│   │   ├── validators.py             # validate_pharmacist_email ← point critique
│   │   ├── serializers.py            # aucun champ password
│   │   ├── views.py                  # /auth/google, /auth/me, /auth/recover/...
│   │   ├── services.py               # vérification id_token, normalisation email, envoi (à injecter)
│   │   └── tests/
│   ├── pharmacies/                   # Pharmacy, Membership, statuts, profil public
│   ├── catalog/                      # Medicine, Synonym
│   ├── stocks/                       # StockItem, confirmation, import
│   ├── search/                       # recherche multi-médicaments, search_logs
│   ├── subscriptions/                # Plan, Subscription
│   ├── payments/                     # Payment, Receipt
│   └── audit/                        # AuditLog (append-only)
├── api/v1/urls.py
├── requirements/ {base,dev,test,prod}.txt
├── .env.example                      # valeurs factices uniquement
├── Dockerfile / docker-compose.yml
└── pytest.ini / .coveragerc
```

Règle de taille : fichiers ciblés < 400 lignes, fonctions < 50 lignes, un `services.py` par domaine pour la logique métier (§ style ECC).

## 3. Contrat d'API (version 1)

| Méthode | Route | Auth | Rôle |
|---|---|---|---|
| POST | `/api/v1/auth/google/` | Non | **SEUL mode de connexion** : échange `id_token` vérifié serveur (signature, `iss`, `aud`, `exp`, `nonce`) |
| POST | `/api/v1/auth/logout/` | Oui | Fermeture de session |
| POST | `/api/v1/auth/recover/` | Non | **Toujours 202**, même email inconnu/invalide (récupération de compte) |
| POST | `/api/v1/auth/recover/confirm/` | Non | Token signé à usage unique, durée courte |
| GET | `/api/v1/auth/me/` | Oui | Utilisateur courant + pharmacie active |
| GET | `/api/v1/search/` | Non | `?medicaments=...&q_pharmacie=...&lat=&lon=` |
| GET | `/api/v1/pharmacies/{id}/` | Non | Profil public whitelisté |
| GET/POST | `/api/v1/pharmacies/me/stocks/` | Oui | Stock de la pharmacie active |
| POST | `/api/v1/pharmacies/me/stocks/confirm-all/` | Oui | Confirmation globale |
| POST | `/api/v1/pharmacies/me/stocks/import/` | Oui | Aperçu puis application |
| GET/PATCH | `/api/v1/pharmacies/me/profile/` | Oui | Profil privé |
| GET | `/api/v1/subscriptions/me/` | Oui | Abonnement + échéance |
| POST | `/api/v1/payments/` | Oui | Déclaration de paiement |
| * | `/api/v1/admin/...` | Oui | Rôles admin, journal d'audit |

Format de réponse uniforme : `{"success": bool, "data": ..., "error": ..., "meta": {...}}` (conformément au §「API Response Format」 des instructions ECC).

Codes d'erreur : 400 validation, 401 non authentifié, 403 permissions, 404 (évité sur les ressources privées — renvoyer 404 plutôt que 403 pour ne pas révéler l'existence), 409 conflit, 429 rate limit.

## 4. Règles transverses

1. **Isolation multi-pharmacie (§7.5)** : tout objet privé est récupéré via `request.user.pharmacy_active` ; tout `pharmacy_id` reçu du client est ignoré ou vérifié contre les memberships. Un test prouve que A ne lit pas B.
2. **Validation email (point critique)** : un seul `validate_pharmacist_email()` utilisé par liaison Google, invitation, changement d'email, récupération. Normalisation + unicité DB case-insensitive + réponse uniforme. **Aucun mot de passe n'est stocké ni transmis : Google vérifie l'identité, le backend ne fait que conserver `sub`, email et droits (§6.1).**
3. **Secrets** : `.env.example` seulement ; `SECRET_KEY`, `DATABASE_URL`, `GOOGLE_CLIENT_SECRET`, `EMAIL_*` en variables d'environnement. Aucun secret commité.
4. **CORS** : origines explicitement autorisées (le domaine du frontend), pas de `*`.
5. **Journal d'audit** : model append-only, aucun endpoint de modification/suppression pour les utilisateurs ordinaires.
6. **Pas de frontend touché** : l'API expose exactement les champs déjà consommés par les fichiers HTML/JS existants ; le câblage fera l'objet d'un lot séparé avec accord explicite.

## 5. Décisions à valider avant le premier commit backend

- Voir `QUESTIONS_A_VALIDER.md`, en particulier **Q11 (tranchée : Google exclusif)**, Q13 (hébergeur), Q15–Q18 (règles email), Q14/Q23 (accord frontend), **Q24 (arbitrage Django vs React/Supabase)**.
