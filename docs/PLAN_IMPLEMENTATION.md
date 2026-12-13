# PLAN_IMPLEMENTATION.md — Plan de réalisation (lot 1 : backend)

**Date :** 13 décembre 2026
**Statut :** EN ATTENTE DU FEU VERT DU PROPRIÉTAIRE. Aucune implémentation démarrée.

## 0. Contraintes rappelées

- **Frontend intouchable sans accord** (ton pote le gère). Les fichiers à préserver sont désormais dans **`templates/`** (déplacés par le propriétaire, contenu identique à l'original). Ce plan ne modifie aucun `.html`, `.css`, `.js` existant — y compris `templates/script.js` et `templates/style.css`.
- Brancher les pages existantes sur l'API = lot ultérieur, après accord explicite des deux côtés (Q14).
- TDD obligatoire : test RED → implémentation minimale → GREEN → refactor → couverture ≥ 80 %.
- Pas de secret commité ; `.env.example` avec valeurs factices uniquement.
- Vérifier l'état Git et créer une branche dédiée avant le premier commit de code.

## 1. Lots ordonnés

### Lot 0 — Fondations (à exécuter en premier après feu vert)
1. Vérifier `git status`, créer la branche `backend/fondations` depuis `main`.
2. Créer `backend/` (structure décrite dans `ARCHITECTURE_TECHNIQUE.md`).
3. `requirements/`, `settings/{base,dev,test,prod}.py`, `.env.example`, `docker-compose.yml` (dev).
4. `pytest.ini` + configuration couverture (seuil 80 %).
5. **Critère :** `pytest` vert (suite vide ou smoke test), `python manage.py check` vert, `python manage.py migrate` sur une base de test.

### Lot 1 — Comptes, auth Google et validation email (PRIORITÉ — ton besoin explicite)
**Décision propriétaire :** aucun mot de passe utilisateur stocké. **Google vérifie l'identité** ; le backend ne conserve que `google_sub`, l'email validé et les droits (§6.1).

**User story :** « En tant que pharmacien, je me connecte avec Google, et mon email — validé et normalisé — identifie correctement mon compte pour les communications et la récupération. »

Critères acceptation :
- [ ] `validate_pharmacist_email()` rejette : vide, `abc`, `a@b`, `jean@pharmacie..bi`, espaces, caractères de contrôle, > 254 caractères.
- [ ] Accepte : `jean@pharmacie.bi`, `jean.dupont+recup@pharmacie.bi`, `JEAN@PHARMACIE.BI`.
- [ ] Normalisation : `strip()`, domaine en minuscules ; unicité DB case-insensitive (Q15/Q16 à confirmer avant codage du local part).
- [ ] **Aucun champ `password`** dans le modèle `User`, les sérialiseurs ni les réponses API — prouvé par un test.
- [ ] `POST /api/v1/auth/google/` : `id_token` vérifié côté serveur (signature, `iss`, `aud`, `exp`, `nonce`) ; `sub` utilisé comme clé externe ; **jamais fusion de deux comptes sur le seul email** (§6.1) ; 401 sur jeton invalide, 429 après N tentatives.
- [ ] `POST /api/v1/auth/recover/` : **202 uniforme** pour email inconnu, invalide ou valide ; aucun token fuite ; rate limit.
- [ ] `POST /api/v1/auth/recover/confirm/` : token à usage unique, expiré → 400, réutilisé → 400.
- [ ] Couverture ≥ 80 % sur `apps/accounts/`.

Séquence TDD (preuve RED/GREEN conservée dans un rapport `.claude/tdd/accounts-email.tdd.md`) :
1. Écrire les tests du validateur + endpoints Google/récupération (dont « aucun champ password ») → exécuter → **RED** (fonctions absentes). Commit checkpoint `test: add email validation and Google auth reproducers`.
2. Implémenter validateur + vérification `id_token` + sérialiseurs + vues minimales → exécuter → **GREEN**. Commit checkpoint `fix: validate and normalize pharmacist email, add Google-only auth`.
3. Refactor (extraire `normalize_email`, `verify_google_token`, `EmailSender`) → tests verts. Commit `refactor: extract email normalization, token verification and sender`.

### Lot 2 — Pharmacies, memberships, isolation
- Modèles `Pharmacy`, `Membership`, statuts + transitions tracées.
- `GET /api/v1/auth/me/` (user + pharmacie active), endpoints `/pharmacies/me/...`.
- Tests multi-tenant : A ne lit/modifie/supprime jamais B (§7.5).
- **Critère :** `pytest tests/test_isolation.py` vert, couverture ≥ 80 %.

### Lot 3 — Recherche publique minimale
- `Medicine`, `MedicineSynonym` (quelques entrées de démo), `GET /api/v1/search/`.
- Tri serveur : nb trouvés → fraîcheur → distance → id (départage stable).
- Fraîcheur calculée depuis `last_confirmed_at` avec paramètres DB.
- `SearchLog` anonymisé.
- **Critère :** réponse conforme au format attendu par le prototype (champs déjà lus par `list()`/`card()`), tests de tri et de retrait > 7 jours verts.

### Lot 4 — Stock et import (différé)
- `StockItem`, confirm-all, import CSV avec aperçu/rapport, audit.
- **Critère :** import malveillant (formule `=`, script, surtaille) rejeté sans exécution.

### Lot 5 — Abonnements, paiements, admin (différé)
- `Plan`, `Subscription`, `Payment`, `Receipt`, `AuditLog`, rôles admin.

### Lot 6 — Câblage frontend (BLOQUÉ — accord requis)
- Brancher `pharmacies-interface-v0-1.html` et `pharmacies-espace-pharmacie-v0-1.html` sur l'API.
- PWA / manifest / service worker.
- **Ne pas démarrer sans ton feu vert ET celui de ton pote.**

## 2. Checkpoints Git (TDD)

Un commit par étape RED / GREEN / refactor pour le lot 1, chacun vérifié comme reachable depuis `HEAD` sur la branche courante. Pas de squash avant d'avoir écrit le rapport de preuve (étape 8 du skill TDD).

## 3. Vérification après chaque lot (`verification-loop`)

```
Build:      python manage.py check  (PASS attendu)
Types:      n/a (Python) — ruff/mypy si configuré
Lint:       ruff check backend/
Tests:      pytest --cov=apps --cov-report=term-missing (≥ 80 %)
Security:   grep secrets + bandit basique + revue du diff
Diff:       git diff --stat
Target:     NOT PERFORMED (pas d'accès staging) — à valider plus tard
```

## 4. Ce qui est attendu du propriétaire avant de commencer

1. **Feu vert global** pour démarrer le backend (lot 0 + lot 1) — j'attends ta confirmation finale maintenant que le plan de création est lu.
2. Réponses à **Q15, Q16, Q17, Q18, Q21** (règles email) — sinon j'applique les recommandations par défaut et je le documente comme hypothèse réversible.
3. Confirmation que le lot 1 reste **backend-only** (Q14) et que **`templates/`** est bien réservé à ton pote (Q23 : retrait du champ `#pw` plus tard).
4. ~~Conversion du PDF~~ **FAITE** : `cahier_pharmacies/SaaS_Pharmcie_Burundi.txt` (9 pages) lu et intégré.
5. **Q24 — Arbitrage stack :** je pars sur **Django/DRF/PostgreSQL** (cahier détaillé, §7.2, postérieur et impératif). Le React/Vite/Supabase du plan de création est écarté. Dis-moi tout de suite si tu veux l'inverse — sinon je considère l'arbitrage accepté.

## 5. Résultat attendu du lot 1 (définition de terminé)

Un projet Django exécutable, une API versionnée documentée, un validateur email unique testé (RED/GREEN tracés), une authentification **Google-only sans aucun mot de passe stocké**, et **zéro fichier frontend modifié**. La récupération de compte est prête à accueillir un `EmailSender` réel une fois les credentials fournis (Q21).
