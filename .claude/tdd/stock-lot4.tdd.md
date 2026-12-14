# Rapport de preuve TDD — Lot 4 : stock pharmacie & import sécurisé

**Statut :** TERMINÉ — GREEN validé, couverture 92 %.
**Branche :** `backend/fondations`. **Date :** 14 décembre 2026.

## 1. Source plan
- `docs/PLAN_IMPLEMENTATION.md` (lot 4), cahier §3.5 et §13 (import CSV/Excel, confirmation globale).
- Plan affiné par l'agent ECC `planner` (décisions D1–D12 ci-dessous).

## 2. User journeys
1. En tant que pharmacien, je vois et modifie le stock de **ma** pharmacie uniquement.
2. En tant que pharmacien, je confirme d'un geste que mon stock est toujours exact.
3. En tant que pharmacien, j'importe un CSV avec aperçu avant application et rapport d'import.
4. En tant qu'administrateur, chaque confirmation/import est tracé dans le journal.
5. En tant qu'attaquant, je ne peux pas modifier le stock de B, falsifier un aperçu ou exécuter une formule.

## 3. Exécution (commandes réellement lancées)
| Étape | Commande | Résultat |
|---|---|---|
| RED | `cd backend && .venv/bin/pytest apps/stocks/tests -q --no-cov` | **RED** — `NoReverseMatch` sur 5 routes stock absentes |
| GREEN | idem | **14 passed**, puis **173 passed** après renforcement |
| Couverture | `.venv/bin/pytest --cov=apps --cov-report=term -q` | **TOTAL 92 %** (926 stmts) |
| Migrations | `manage.py makemigrations --check --dry-run` | `No changes detected` |
| Sécurité | `grep -rnE "\beval\(|\bexec\(" apps/stocks/ --include='*.py'` | aucun |

## 4. Checkpoints Git
| Commit | Étape |
|---|---|
| `c72e488` | RED — `test: add stock management and secure import reproducers` |
| `c8a7db2` | GREEN — `feat: implement pharmacy stock API, confirm-all and safe CSV import` |

## 5. Garanties prouvées
| # | Garantie | Test | Résultat |
|---|---|---|---|
| 1 | Sans session → 401/403 | `test_unauthenticated_cannot_access_stock` | PASS |
| 2 | Membre ne voit que son stock | `test_member_lists_only_his_pharmacy_stock` | PASS |
| 3 | `pharmacy_id` du payload ignoré à la création | `test_member_cannot_create_stock_for_other_pharmacy_by_payload` | PASS |
| 4 | PATCH sur le stock de B → 404, B inchangé | `test_member_cannot_patch_other_pharmacy_stock` | PASS |
| 5 | Confirmation globale : horodatage + acteur + audit | `test_confirm_all_updates_timestamp_and_actor`, `test_confirm_all_writes_audit_log` | PASS |
| 6 | Confirm-all ne touche que la pharmacie active | `test_confirm_all_only_touches_active_pharmacy` | PASS |
| 7 | PATCH met à jour la fraîcheur | `test_patch_changes_freshness_when_availability_changes` | PASS |
| 8 | Aperçu sans écriture DB | `test_preview_does_not_modify_stock` | PASS |
| 9 | Lignes invalides signalées | `test_preview_reports_invalid_rows` | PASS |
| 10 | Application crée le stock + audit | `test_apply_creates_stock_and_audit` | PASS |
| 11 | Aperçu falsifié rejeté | `test_apply_rejects_tampered_preview` | PASS |
| 12 | Extension/taille rejetées | `test_rejects_non_csv_extension`, `test_rejects_oversized_file` | PASS |
| 13 | Contenu formule neutralisé, jamais exécuté ni stocké | `test_formula_content_is_never_executed_or_stored` + grep eval/exec | PASS |

## 6. Décisions prises (D1–D12 du planner)
- **D1** : CSV/TEXTE seulement (`.csv`, `.txt`) ; Excel différé (le prototype dit « viendra plus tard »).
- **D2** : taille max 1 Mo ; `MAX_IMPORT_BYTES` vérifié avant lecture.
- **D3** : séparateur `;` (la virgule est le séparateur décimal en BIF) ; BOM UTF-8 géré.
- **D4** : prix BIF entiers >= 0, pas de `1e9`/`+5`/`=SUM()`.
- **D5** : doublons dans le fichier → signalés (dernière ligne retenue).
- **D6** : POST manuel crée/échoue sur contrainte d'unicité ; upsert uniquement via import/apply.
- **D7** : résolution médicament par nom exact (`iexact`), aucune tolérance aux fautes en import.
- **D8** : préfixes `= + - @` neutralisés (cellule vidée), aucun `eval`/`exec`/`pandas.eval`.
- **D9** : aperçu non tokenisé mais revalidé via checksum SHA-256 + revalidation des ids à l'apply.
- **D10** : `AuditLog` append-only, importé de `apps.pharmacies.models` (pas de duplication).
- **D11** : `templates/` intouchable ; câblage au lot 6 sous accord.
- **D12** : tout membre accepté peut confirmer/importer (restriction par rôle à trancher avant lot 5).

## 7. D3/D4 (résolus juste avant ce lot)
- **D3 distance** : Haversine depuis centre Bujumbura configurable, `?lat=&lon=` prioritaire et jamais journalisé, sentinelle `999.0`, plancher `0.05 km` (commit `6b6a840`).
- **D4 fautes** : seuil 0.90, longueur min 6, rejet par compétiteur (marge 0.15), suffixe forme/dosage en égalité stricte, synonymes validés seulement, clé `ambiguous` rétro-compatible (même commit).

## 8. D12 — restriction par rôle (résolu après ce lot)
- RED `05b237e`, GREEN `6a048a2`.
- `lecture_seule` → **403** sur create/patch/confirm-all/import preview+apply ; lecture toujours autorisée.
- Seuls `titulaire` et `gestionnaire_stock` peuvent modifier le stock.
- **178 tests verts, couverture 91 %.**

## 9. Merge evidence
Commits non squashés. Aucun fichier frontend modifié ni commité.
