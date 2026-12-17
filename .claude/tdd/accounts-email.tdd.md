# Rapport de preuve TDD — accounts / email / auth Google

**Statut :** TERMINÉ — GREEN validé, couverture 89 %.
**Branche :** `backend/fondations` (départ `main` @ `9ac5c51`).
**Date :** 14 décembre 2026.

## 1. Source plan
- `docs/PLAN_IMPLEMENTATION.md` (lots 0 et 1).
- `docs/MODELE_DONNEES.md`, `docs/ARCHITECTURE_TECHNIQUE.md`.
- Décision propriétaire : **Google exclusivement, aucun mot de passe stocké** (Q11 tranchée).

## 2. User journeys
1. En tant que pharmacien, je me connecte avec Google ; Google vérifie mon identité, la plateforme gère mes droits.
2. En tant que pharmacien, mon email est validé et normalisé lors de la liaison de compte.
3. En tant que pharmacien, je récupère mon compte via un lien envoyé à mon email validé (sans mot de passe).
4. En tant qu'administrateur, je suis sûr qu'aucun mot de passe utilisateur n'est stocké.
5. En tant que pharmacie, deux comptes Google avec le même email ne fusionnent pas automatiquement (§6.1).

## 3. Exécution (commandes réellement lancées)

| Étape | Commande | Résultat réel | Preuve |
|---|---|---|---|
| RED suite | `cd backend && .venv/bin/pytest -q --no-cov` | **RED** — `Interrupted: 4 errors during collection`, `ModuleNotFoundError: apps.accounts.models` / `apps.accounts.validators` | Absence d'implémentation, pas erreur de syntaxe/setup |
| GREEN suite | `cd backend && .venv/bin/pytest -q --no-cov` | **44 passed** (puis 53 après ajout des tests service) | `53 passed in 1.00s` |
| Couverture | `cd backend && .venv/bin/pytest --cov=apps/accounts --cov-report=term-missing -q` | **89 %** (278 stmts, 26 miss, 48 branches, 8 part) | `TOTAL 278 26 48 8 89%` |
| Check Django | `cd backend && .venv/bin/python manage.py check` | 0 erreur, 1 avertissement `auth.W004` attendu (email non unique par conception §6.1) | — |
| Migrations | `manage.py makemigrations accounts --noinput` | `0001_initial.py` créé (User, AccountRecoveryToken, index Lower(email)) | — |

## 4. Checkpoints Git (tous reachables depuis HEAD sur `backend/fondations`)
| Commit | Message | Étape |
|---|---|---|
| `f9dcf2c` | `test: add email validation and Google auth reproducers` | RED (66 fichiers, aucun frontend, aucun `.pyc`) |
| `299eff0` | `fix: validate and normalize pharmacist email, add Google-only auth` | GREEN (44 tests) |
| `f342a23` | `refactor: extract auth helpers and add service coverage` | Refactor (53 tests, 89 %) |

## 5. Hypothèses par défaut appliquées (Q15–Q18/Q21 sans réponse)
- Domaine normalisé en minuscules ; local part conservé tel quel ; **pas d'unicité DB sur email** (§6.1 prime).
- Token de récupération 30 min, 3 envois max par heure (cache).
- `EmailSender` injectable via `get_email_sender()` ; console en dev, locmem en test, SMTP à brancher en prod.
- `google-auth` requis en prod (import paresseux, non installé dans le venv de test).

## 6. Garanties prouvées par les tests
| # | Garantie | Test | Type | Résultat |
|---|---|---|---|---|
| 1 | Email invalide rejeté (vide, sans @, sans point, `..`, contrôles, >254) | `test_validators.py::test_rejects_invalid_email` | unitaire | PASS |
| 2 | Email normalisé de façon idempotente (strip + domaine minuscule) | `test_validators.py::test_normalization_is_idempotent` | unitaire | PASS |
| 3 | Aucun champ `password` dans le modèle ni hash utilisable | `test_models.py::test_user_has_no_password_field`, `test_user_create_has_no_usable_password` | unitaire | PASS |
| 4 | Deux `sub` avec le même email restent deux comptes | `test_models.py::test_same_email_different_sub_remains_two_accounts` | intégration DB | PASS |
| 5 | Connexion Google crée l'utilisateur sans mot de passe | `test_google_auth.py::test_valid_id_token_creates_user_without_password` | intégration API | PASS |
| 6 | Jeton invalide/expiré/mauvais issuer → 401, champ manquant → 400 | `test_google_auth.py::test_token_validation_errors_return_401` | intégration API | PASS |
| 7 | Réponse de récupération identique dans tous les cas (pas d'énumération) | `test_recovery.py::test_recover_responses_are_identical_for_all_cases` | intégration API | PASS |
| 8 | Token de récupération à usage unique, hashé, 30 min | `test_recovery.py::test_confirm_reused_token_returns_400`, `test_models.py::test_recovery_token_stores_hash_not_raw` | intégration API | PASS |
| 9 | Rate limit 429 après 3 envois sur 1 h | `test_recovery.py::test_recover_rate_limit_returns_429` | intégration API | PASS |
| 10 | Vérification Google côté serveur (iss, email_verified, client_id, nonce) | `test_services.py::test_verify_google_token_*` | unitaire | PASS |
| 11 | Session HttpOnly créée au login, détruite au logout | `test_google_auth.py::test_login_sets_httponly_session_cookie`, `test_logout_requires_auth_and_clears_session` | intégration API | PASS |

## 7. Merge evidence
Les 3 commits ci-dessus ne sont pas squashés. Si squash ultérieur, copier ce rapport dans le corps du PR/squash. Aucun fichier frontend n'a été modifié à aucun moment (`git diff` sur `templates/` vide).
