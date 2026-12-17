# Rapport de preuve TDD — Lot 2 : pharmacies, memberships, isolation

**Statut :** TERMINÉ — GREEN validé, couverture 90 %.
**Branche :** `backend/fondations`. **Date :** 14 décembre 2026.

## 1. Source plan
- `docs/PLAN_IMPLEMENTATION.md` (lot 2), `docs/MODELE_DONNEES.md` (§3 isolation), `docs/ARCHITECTURE_TECHNIQUE.md` (§4).
- Plan d'exécution affiné par l'agent ECC `planner` (décisions D1–D10 consignées ci-dessous).

## 2. User journeys
1. En tant que pharmacien membre, je vois et modifie les informations de **ma** pharmacie.
2. En tant que visiteur, je vois le profil public uniquement des pharmacies validées, sans justificatif.
3. En tant qu'attaquant, je ne peux ni lire, ni modifier, ni supprimer la pharmacie B même en changeant l'URL ou un identifiant.
4. En tant qu'administrateur, je change le statut d'une pharmacie avec un motif et une trace au journal.
5. En tant que membre de deux pharmacies, je travaille sur la pharmacie active choisie dans ma session — jamais sur une autre.

## 3. Exécution (commandes réellement lancées)
| Étape | Commande | Résultat |
|---|---|---|
| RED | `cd backend && .venv/bin/pytest apps/pharmacies/tests -q --no-cov` | **RED** — `ModuleNotFoundError: apps.pharmacies.models` (3 erreurs de collecte) |
| GREEN lot 2 | `cd backend && .venv/bin/pytest apps/pharmacies/tests -q --no-cov` | **27 passed** |
| Suite complète | `cd backend && .venv/bin/pytest -q --no-cov` | **93 passed** |
| Couverture | `cd backend && .venv/bin/pytest --cov=apps --cov-report=term-missing -q` | **TOTAL 90 %** (488 stmts, 39 miss) |
| Migrations | `manage.py makemigrations --check --dry-run` | `No changes detected` |
| Check | `manage.py check` | 0 erreur (warning `auth.W004` attendu) |

## 4. Checkpoints Git
| Commit | Étape |
|---|---|
| `d7ddedf` | RED — `test: add multi-pharmacy isolation reproducers` |
| `81113ec` | GREEN — `fix: implement pharmacies, memberships and multi-pharmacy isolation` |
| `9d4f8a5` | Refactor — `refactor: add pharmacy factories and service coverage` |

## 5. Garanties prouvées
| # | Garantie | Test | Résultat |
|---|---|---|---|
| 1 | Sans session → 401 sur endpoint privé | `test_unauthenticated_cannot_access_private_pharmacy` | PASS |
| 2 | Sans membership accepté → 403 | `test_user_without_membership_gets_403`, `test_invited_member_has_no_access_until_accepted` | PASS |
| 3 | Membre lit sa pharmacie uniquement | `test_member_reads_only_his_pharmacy` | PASS |
| 4 | GET/PATCH/DELETE sur B par A → **404** (pas de fuite d'existence) | `test_cannot_read_other_pharmacy_by_id_in_query`, `test_cannot_patch_other_pharmacy`, `test_cannot_delete_other_pharmacy` | PASS |
| 5 | `pharmacy_id` dans le payload ignoré | `test_pharmacy_id_in_payload_is_ignored` | PASS |
| 6 | Session manipulée vers B retombe sur A | `test_session_cannot_point_to_other_pharmacy` | PASS |
| 7 | Membership révoqué perd l'accès | `test_revoked_member_loses_access` | PASS |
| 8 | User ordinaire ne peut pas changer un statut | `test_admin_status_change_requires_staff` | PASS |
| 9 | Profil public = whitelist, 404 si non validée | `test_public_profile_*` (9 cas) | PASS |
| 10 | Changement de statut tracé avec motif | `test_status_change_is_audited`, `test_change_status_requires_reason_for_suspension` | PASS |
| 11 | Départage déterministe de la pharmacie active | `test_active_pharmacy_is_deterministic` | PASS |

## 6. Décisions prises (D1–D10 du planner)
- **D1** : `DELETE /pharmacies/{id}/` = **clôture logique** (`status=cloturee`), pas suppression physique.
- **D2** : aucun contrôle fin par rôle dans ce lot (à trancher avant lot 5) ; `lecture_seule` n'est pas writable via les champs sensibles (tous `read_only`).
- **D3** : membership `invite` → 403.
- **D4** : pas d'endpoint d'activation explicite ; pharmacie active = plus petit `pk` de membership accepté, ou clé de session validée.
- **D5** : pas de filtre sur `Pharmacy.status` pour l'accès privé au lot 2.
- **D6** : motif obligatoire en applicatif pour refus/suspension, pas de `CheckConstraint`.
- **D7** : endpoint admin de statut inclus au lot 2 (`PATCH /admin/pharmacies/{id}/status/`).
- **D8** : `AuditLog` reste dans `apps.pharmacies` pour l'instant (migration au lot 5).
- **D9** : pas de `CheckConstraint` lat/lon (ajout possible au lot 3 avec la carte).
- **D10** : messages d'erreur FR.

## 7. Merge evidence
3 commits non squashés. Aucun fichier frontend (`templates/`, fichiers racine, `01:`/`02:`) modifié ni commité.
