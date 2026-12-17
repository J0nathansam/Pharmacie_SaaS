# Rapport de preuve TDD — Lot 5 : abonnements, paiements, admin, audit

**Statut :** TERMINÉ — GREEN validé, couverture 90 %.
**Branche :** `backend/fondations`. **Date :** 15 décembre 2026.

## 1. Source plan
- `docs/PLAN_IMPLEMENTATION.md` (lot 5), cahier §4.3, §5.1–5.5, §12.
- Plan affiné par l'agent ECC `planner` (décisions D1–D12).

## 2. User journeys
1. En tant que pharmacien, je vois ma formule, mon échéance et mes paiements.
2. En tant que pharmacien, je déclare un paiement Lumicash/EcoCash/espèces sans secret.
3. En tant qu'administrateur, je valide un paiement ; un reçu numéroté unique est émis et l'abonnement est prolongé.
4. En tant qu'administrateur, je suspends une pharmacie avec motif, tracé dans le journal.
5. En tant que patient, une pharmacie dont l'abonnement est expiré n'apparaît plus dans les résultats.

## 3. Exécution (commandes réellement lancées)
| Étape | Commande | Résultat |
|---|---|---|
| RED | `.venv/bin/pytest apps/subscriptions/tests -q --no-cov` | **RED** — `ModuleNotFoundError: apps.subscriptions.models` / `apps.payments.models` |
| GREEN | `.venv/bin/pytest -q --no-cov` | **191 passed** |
| Refactor | idem | **202 passed** |
| Couverture | `.venv/bin/pytest --cov=apps --cov-report=term -q` | **TOTAL 90 %** (1204 stmts) |
| Migrations | `manage.py makemigrations --check --dry-run` | `No changes detected` |

## 4. Checkpoints Git
| Commit | Étape |
|---|---|
| `f63b095` | RED — `test: add subscriptions, payments and audit reproducers` |
| `2e834dd` | GREEN — `feat: implement subscriptions, payments, audit and subscription-aware search` |
| `0279e14` | Refactor — `refactor: add grace/receipt/audit coverage and extend subscription on payment` |

## 5. Garanties prouvées
| # | Garantie | Test | Résultat |
|---|---|---|---|
| 1 | Prix des formules en BIF, jamais dans le frontend | `test_plan_prices_are_in_bif` | PASS |
| 2 | Grâce configurable par abonnement (7 j par défaut) | `test_subscription_defaults_to_grace_period`, `test_grace_days_configurable`, `test_subscription_in_grace_still_publicly_visible`, `test_subscription_after_grace_is_hidden` | PASS |
| 3 | Abonnement expiré/suspendu masqué de la recherche | `test_search_excludes_pharmacy_with_expired_subscription`, `test_suspended_subscription_is_hidden` | PASS |
| 4 | Référence `(méthode, référence)` unique (idempotence) | `test_duplicate_reference_is_rejected` | PASS |
| 5 | Reçu numéroté unique, non réutilisable, émis une seule fois | `test_receipt_number_is_unique`, `test_receipt_is_generated_only_once` | PASS |
| 6 | Validation admin émet le reçu et prolonge l'abonnement | `test_admin_validates_payment_generates_receipt`, `test_validation_extends_subscription` | PASS |
| 7 | User ordinaire ne peut pas valider un paiement | `test_ordinary_user_cannot_validate_payment` | PASS |
| 8 | Isolation : A ne voit pas les paiements de B | `test_member_cannot_see_other_pharmacy_payments` | PASS |
| 9 | Suspension avec motif obligatoire, tracée | `test_admin_can_suspend_pharmacy_with_reason` | PASS |
| 10 | Journal d'audit read-only (PATCH/DELETE → 405) | `test_audit_log_is_read_only`, `test_no_update_or_delete_view_exists`, `test_ordinary_user_cannot_list_audit_log` | PASS |
| 11 | Aucun secret/PIN dans les paiements | `test_member_declares_payment` (`password` absent) | PASS |

## 6. Décisions prises (D1–D12 du planner) — hypothèses réversibles
- **D1** : formules en DB (`Plan.price_bif`) ; pilote 0 FBu / 60 j ; montant exact à confirmer.
- **D2** : montant déclaré stocké tel quel, l'admin peut rejeter avec motif.
- **D3** : `UniqueConstraint(method, reference)` ; aucune simulation de paiement, aucun PIN.
- **D4** : prolongation = `max(ends_at, now) + duration_days` (pas de perte de jours).
- **D5** : grâce par abonnement (`grace_days`, défaut 7) ; masquage après grâce.
- **D6 (DÉLICAT)** : `AuditLog` déplacé vers `apps.audit` avec **`db_table="pharmacies_auditlog"` conservé** et réexport de compatibilité dans `apps.pharmacies.models` — aucune perte de table ni de logs.
- **D7** : filtre abonnement centralisé dans `Subscription.objects.publicly_visible_pharmacies()` et appliqué à `search_medicines`, `search_pharmacies` ; `PharmacyPublicView` reste à vérifier.
- **D8** : remboursement = changement de statut seulement, pas de calcul automatique.
- **D9** : `user.is_staff` pour valider (rôle « agent espèces » à confirmer).
- **D10** : API audit read-only ; pas d'immutabilité DB (casserait les tests existants).
- **D11** : enveloppe `ok()/fail()`, aucun secret.
- **D12** : aucun fichier frontend touché ni commité.

## 7. Dette restante
- ~~`GET /pharmacies/{id}/public/` n'applique pas encore le filtre abonnement~~ **CORRIGÉ** (commit suivant : filtre combiné `validée ET abonnement visible`, test `test_public_profile_hidden_when_subscription_expired`).
- Prix exact des formules et politique de remboursement à confirmer avec le propriétaire.
- `google-auth` et `ruff` non installés (réseau).

## 8. Merge evidence
3 commits non squashés. Aucun fichier frontend modifié ni commité.
