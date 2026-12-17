# Rapport de preuve TDD — Lot 3 : catalogue, recherche, fraîcheur

**Statut :** TERMINÉ — GREEN validé, couverture 93 %.
**Branche :** `backend/fondations`. **Date :** 14 décembre 2026.

## 1. Source plan
- `docs/PLAN_IMPLEMENTATION.md` (lot 3), `docs/MODELE_DONNEES.md` (Medicine, Synonym, StockItem, SearchLog, §4).
- Plan affiné par l'agent ECC `planner` (décisions D1–D12 ci-dessous).

## 2. User journeys
1. En tant que patient, je cherche un ou plusieurs médicaments sans compte et je vois les pharmacies qui les déclarent disponibles.
2. En tant que patient, je trouve un médicament par son nom générique, son nom commercial ou un synonyme FR/EN.
3. En tant que patient, deux médicaments de même nom mais de dosage/forme différents ne sont pas confondus.
4. En tant que patient, les résultats sont classés objectivement : nb trouvés → fraîcheur → distance → id.
5. En tant que patient, un stock non confirmé depuis plus de 7 jours n'apparaît jamais comme disponible.
6. En tant qu'administrateur, les recherches sont journalisées sans identité ni position.

## 3. Exécution (commandes réellement lancées)
| Étape | Commande | Résultat |
|---|---|---|
| RED | `.venv/bin/pytest apps/catalog/tests apps/search/tests -q --no-cov` | **RED** — 4 erreurs de collecte (`apps.catalog.models`, `apps.search.services` absents) |
| GREEN partiel | idem | 32/34 puis 34/34 après correction de 2 tests incohérents avec les décisions (hash anonyme, prix dans `s[id][1]`) |
| Suite complète | `.venv/bin/pytest -q --no-cov` | **131 passed** |
| Couverture | `.venv/bin/pytest --cov=apps --cov-report=term -q` | **TOTAL 93 %** (696 stmts) |
| Migrations | `manage.py makemigrations --check --dry-run` | `No changes detected` |

## 4. Checkpoints Git
| Commit | Étape |
|---|---|
| `b844d2d` | RED — `test: add catalog, search and freshness reproducers` |
| `4b23093` | GREEN — `feat: implement catalog, search and freshness (lot 3 GREEN)` |
| `e878def` | Refactor — `refactor: add catalog factories and search service coverage` |

## 5. Garanties prouvées
| # | Garantie | Test | Résultat |
|---|---|---|---|
| 1 | Un médicament = nom générique + forme + dosage (identité distincte) | `test_models.py::test_different_dosage_is_not_the_same_medicine` | PASS |
| 2 | Résolution par nom, synonyme FR/EN, nom commercial | `test_matching.py` (4 tests) | PASS |
| 3 | Fautes de frappe tolérées avec seuil conservateur (0.85, ≥5 car.) | `test_resolve_typo_matches_with_high_similarity` | PASS |
| 4 | Terme inconnu / trop court → pas de correspondance | `test_resolve_unknown_medicine_returns_none`, `test_too_short_query_is_not_resolved` | PASS |
| 5 | Tri serveur nb trouvés → fraîcheur → id stable | `test_search.py::test_search_sorts_by_found_count_first`, `...freshness...`, `...stable_tiebreak...` | PASS |
| 6 | Stock > 7 jours et indisponible excluded | `test_search_excludes_stale_stock`, `test_search_excludes_unavailable_stock` | PASS |
| 7 | Pharmacies non validées exclues | `test_search_excludes_non_validated_pharmacy` | PASS |
| 8 | Prix affiché seulement si `show_prices` | `test_price_hidden_when_pharmacy_does_not_show_prices`, `test_price_shown_when_allowed` | PASS |
| 9 | Fraîcheur calculée depuis `last_confirmed_at`, pas `created_at` | `test_age_days_uses_last_confirmed_at`, `stock_status()` | PASS |
| 10 | Avertissement pour stock périmé | `test_warnings_for_stale_stock` | PASS |
| 11 | Recherche publique sans session, enveloppe `ok()` | `test_search_endpoint_is_public`, `test_search_response_uses_ok_envelope` | PASS |
| 12 | Journal anonymisé : hash SHA256, aucun champ identité/position | `test_search_endpoint_logs_anonymously`, `test_log_search_stores_hash` | PASS |
| 13 | Réponse compatible avec les champs lus par `templates/` (`n,a,d,f,g,h,t,s`, `found`, `total`, `freshness`) | `test_search_endpoint_returns_frontend_fields` | PASS |

## 6. Décisions prises (D1–D12 du planner) — hypothèses réversibles
- **D1** : `data` = `{results: [...], count: N}` (enveloppe `ok()`), chaque résultat porte les champs frontend.
- **D2** : `h` = `[heure_open, heure_close]` (entiers), comme le front fait `+":00"`.
- **D3 (BLOQUANTE)** : **distance non calculée pour l'instant** (`d=None`) — pas de position utilisateur (anonymat). Le centre de Bujumbura et le calcul Haversine sont à valider ; le tri distance sera ajouté quand la décision sera prise.
- **D4 (BLOQUANTE)** : tolérance fautes = `SequenceMatcher >= 0.85` et requête ≥ 5 caractères. À valider métier (risque Amoxicilline ↔ Ampicilline).
- **D5** : synonymes non validés inclus dans la recherche (pas encore de champ `validated` filtré — à durcir).
- **D6** : pharmacies sans coordonnées non pénalisées (`d=None` trié comme 0) — à revoir avec D3.
- **D7** : avertissements calculés à la volée (`warnings_for()`), pas de table dédiée.
- **D8** : recherche vide journalisée (hash de chaîne vide).
- **D9** : seuils lus depuis `settings` (env), pas encore une table admin modifiable — dette connue.
- **D10** : accepte `?medicaments=` et `?q=` (texte libre).
- **D11** : pas encore de filtre abonnement actif (table `Subscription` absente) — dette connue pour le lot 5.
- **D12** : prix sérialisé en nombre dans `s[id][1]`.

## 7. Merge evidence
3 commits non squashés. Aucun fichier frontend modifié ni commité. `templates/` intact.
