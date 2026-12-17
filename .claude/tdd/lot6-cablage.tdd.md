# Rapport de preuve TDD — Lot 6 : câblage frontend & PWA

**Statut :** TERMINÉ — 211 tests verts.
**Branche :** `backend/fondations`. **Date :** 15 décembre 2026.
**Accord :** propriétaire + son pote (frontend modifiable).

## 1. Contrat API ↔ frontend
- `docs/CONTRAT_API_FRONTEND.md` à remettre au pote (routes, enveloppe `ok()/fail()`, formes d'`error`, champs `n/a`, sentinelle `999`, clé `ambiguous`, CORS/CSRF/session HttpOnly).
- Endpoint ajouté pour l'auto-complétion : `GET /api/v1/catalog/medicines/`.
- Pages servies par Django : `/`, `/espace-pharmacie/`, `/pages-legales/`, `/mentions-legales/`.

## 2. Checkpoints Git
| Commit | Étape |
|---|---|
| `549a87a` | RED — `test: add frontend API contract and PWA asset reproducers` |
| `caecb4b` | GREEN préparation — assets PWA, i18n, tests de contrat |
| (suivant) | `feat: wire existing frontend to the API and add PWA (lot 6)` |

## 3. Câblage réalisé (templates/)
- **Recherche** : suppression des tableaux `M`/`P` fictifs ; `add()` garde les termes saisis, `runSearch()` appelle `GET /search/?medicaments=` ou `?pharmacie=` ; tri serveur conservé (plus de `.sort` local) ; `d=999` affiché « — » ; `data.ambiguous` affiché via `t("unk")` ; `card()` lit `s[id]` (clés = medicine_id).
- **Espace pharmacie** : suppression de `it[]`, `pays[]`, `days`, `#sim`, `#pw` ; `loadAll()` charge `/auth/me/`, `/pharmacies/me/stocks/`, `/catalog/medicines/`, `/subscriptions/me/`, `/payments/` ; connexion via Google Identity Services (`POST /auth/google/` avec `id_token`, aucun mot de passe) ; `touch()` → `confirm-all/` ; PATCH stock ; import 2 temps (preview → apply avec checksum) ; profil → `PATCH /pharmacies/me/` ; paiement → `POST /payments/`.
- **Pages légales / index** : ajout `<link rel="manifest">` + `navigator.serviceWorker.register()`.
- **PWA** : `pwa/manifest.json`, `pwa/sw.js` (réseau uniquement sur `/api/`, cache statique seul), `pwa/icon.svg`, `pwa/icon-maskable.svg`, `pwa/i18n/{fr,en,rn}.json` (93 clés extraites mécaniquement).

## 4. Garanties prouvées (tests de contrat)
| # | Garantie | Test | Résultat |
|---|---|---|---|
| 1 | `search/` renvoie les champsfrontend `id,name,address,found,total,freshness,f,d,g,h,t,s` | `test_search_shape_matches_frontend` | PASS |
| 2 | `d` sentinelle `999.0` numérique | `test_search_unknown_distance_sentinel_is_numeric` | PASS |
| 3 | `/auth/recover/` 202 uniforme | `test_recover_response_is_uniform` | PASS |
| 4 | Schéma OpenAPI contient toutes les routes | `test_openapi_lists_all_routes` | PASS |
| 5 | Manifest JSON valide + icônes | `test_manifest_is_valid_json` | PASS |
| 6 | Service worker ne met pas l'API en cache | `test_service_worker_never_caches_api` | PASS |
| 7 | Parité des clés i18n FR/EN/RN | `test_i18n_keys_parity` | PASS |

## 5. Règles PWA prudentes respectées
- Aucune réponse API en cache ; échec réseau → message clair, jamais de stock périmé silencieux.
- Aucune donnée sensible (session, email, google_sub, paiements) en Cache Storage/localStorage.
- Cookie de session HttpOnly ; CSRF à envoyer par le JS sur les écritures.
- `GOOGLE_CLIENT_ID` à fournir via `window.GOOGLE_CLIENT_ID` (à brancher côté configuration du pote).

## 6. Vérification
- `manage.py check` : 0 erreur (warning `auth.W004` attendu).
- `pytest -q --no-cov` : **211 passed**.
- `finders.find()` confirme que manifest, sw, icônes, CSS et JS sont servis par `staticfiles`.
- Serveur : `/`, `/espace-pharmacie/`, `/pages-legales/` → 200.

## 7. Dette / actions du pote
- Définir `window.GOOGLE_CLIENT_ID` (Google Identity Services) avant le chargement du script.
- Vérifier le rendu visuel sur téléphone (responsive) et le parcours Google réel avec un compte de test.
- `python manage.py collectstatic` avant déploiement.
