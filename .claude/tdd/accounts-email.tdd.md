# Rapport de preuve TDD — accounts / email / auth Google

**Statut :** EN COURS — **RED validé**, phase GREEN en cours.
**Branche :** `backend/fondations` (départ `main` @ `9ac5c51`).

## 1. Source plan
- `docs/PLAN_IMPLEMENTATION.md` (lots 0 et 1).
- `docs/MODELE_DONNEES.md`, `docs/ARCHITECTURE_TECHNIQUE.md`.
- Décision propriétaire : **Google exclusivement, aucun mot de passe stocké**.

## 2. User journeys
1. En tant que pharmacien, je me connecte avec Google et mon identité est vérifiée par Google, pas par la plateforme.
2. En tant que pharmacien, mon email est validé et normalisé lors de la liaison de compte.
3. En tant que pharmacien, je peux récupérer mon compte via un lien envoyé à mon email validé (sans mot de passe).
4. En tant qu'administrateur, je suis sûr qu'aucun mot de passe utilisateur n'est stocké.
5. En tant que pharmacie, je suis sûr qu'une autre pharmacie ne peut pas accéder à mes données (lot 2, à venir).

## 3. Exécution (à compléter après validation RED/GREEN)

| Étape | Commande | Résultat | Preuve |
|---|---|---|---|
| RED suite complète | `cd backend && .venv/bin/pytest -q --no-cov` | **RED** — `Interrupted: 4 errors during collection`, `ModuleNotFoundError: apps.accounts.models` / `apps.accounts.validators` | 4 erreurs de collecte pour absence d'implémentation, aucune erreur de syntaxe ni de setup |
| RED validateur | (inclus dans la suite) | RED par import manquant | `test_validators.py:4` |
| RED modèles | (inclus dans la suite) | RED par import manquant | `test_models.py:8`, `test_recovery.py:10`, `test_google_auth.py:8` |
| GREEN complet | `cd backend && .venv/bin/pytest -q` | À exécuter | À remplir |
| Couverture | `cd backend && .venv/bin/pytest --cov=apps/accounts --cov-report=term-missing` | À exécuter | À remplir |

## 4. Checkpoints Git
- RED : commit `d8f52ce` — `test: add email validation and Google auth reproducers` (66 fichiers, **aucun frontend**, aucun `.pyc`).
- GREEN : commit `fix: validate and normalize pharmacist email, add Google-only auth` — **à créer**.
- Refactor : commit `refactor: extract email normalization, token verification and sender` — **à créer**.

## 5. Hypothèses par défaut (Q15–Q18/Q21 sans réponse)
- Domaine normalisé en minuscules ; local part conservé tel quel ; unicité sur `Lower(email)`.
- Token de récupération 30 min, 3 envois max par heure.
- MX/DNS désactivé en dev/test, activable en prod.
- `EmailSender` : console en dev, locmem en test, SMTP à brancher en prod.

## 6. Garanties visées (tableau à confirmer après GREEN)
| # | Garantie | Test | Type | Résultat |
|---|---|---|---|---|
| 1 | Email invalide rejeté | `test_validators.py::test_rejects_invalid_email` | unitaire | RED en cours |
| 2 | Email normalisé de façon idempotente | `test_validators.py::test_normalization_is_idempotent` | unitaire | RED en cours |
| 3 | Aucun champ `password` dans le modèle | `test_models.py::test_user_has_no_password_field` | unitaire | RED en cours |
| 4 | Email unique sans tenir compte de la casse | `test_models.py::test_email_unique_case_insensitive` | intégration DB | RED en cours |
| 5 | Connexion Google crée l'utilisateur sans mot de passe | `test_google_auth.py::test_valid_id_token_creates_user_without_password` | intégration API | RED en cours |
| 6 | Deux `sub` différents avec le même email ne fusionnent pas | `test_google_auth.py::test_same_email_different_sub_does_not_merge_accounts` | intégration API | RED en cours |
| 7 | Réponse de récupération identique dans tous les cas | `test_recovery.py::test_recover_responses_are_identical_for_all_cases` | intégration API | RED en cours |
| 8 | Token de récupération à usage unique | `test_recovery.py::test_confirm_reused_token_returns_400` | intégration API | RED en cours |
