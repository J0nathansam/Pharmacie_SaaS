# Rapport de preuve TDD — Échéance, réabonnement et tarifs BIF

## Source
Aucun plan fourni ; journeys dérivés de l'analyse du parcours (cahier §4.3, §5.1, §5.4).

## User journeys
1. En tant que pharmacien, je vois clairement si mon abonnement est actif, en période de grâce ou expiré/masqué, et combien de jours il me reste.
2. En tant que pharmacien, je renouvelle en choisissant mensuel ou annuel ; le montant BIF fixé par l'administration est pré-rempli, je ne le tape pas.
3. En tant qu'administrateur, je modifie les tarifs mensuel et annuel en BIF depuis mon espace ; le changement est immédiatement visible par les pharmaciens.
4. En tant qu'administrateur, une revalidation du même paiement n'émet pas deux reçus ni un double prolongement.
5. En tant que pharmacien, je reçois un rappel à l'approche de l'échéance.

## Preuves RED / GREEN

| Étape | Commande | Résultat | Commit |
|-------|----------|----------|--------|
| RED (11 signaux) | `pytest apps/subscriptions/tests/test_effective_status.py apps/subscriptions/tests/test_admin_plans.py apps/accounts/tests/test_expiry_notification.py -q --no-cov` | **10 failed + 1 ImportError** (`effective_status` absent, `admin-plan-detail` absent, `notify_pharmacist_expiry` absent, non-idempotence) | `b5...` (test) |
| GREEN | idem | **11 passed** | `c6...` (feat) |
| GREEN suite | `pytest -q --no-cov` | **268 passed** | `c6...` |
| GREEN commande | `python manage.py notify_expiry` | `0 rappel(s) envoyé(s)` (aucune échéance proche aujourd'hui) | `c6...` |
| GREEN intégration | Client Django : PATCH mensuel 25000→27000 puis GET /plans/ | `27000.00` visible côté pharmacien ; page /administration/ contient le formulaire | `c6...` |
| GREEN JS | `node --check static/js/espace.js && node --check static/js/admin.js` | OK | `c6...` |

## Garanties

| # | Garantie | Test / preuve | Résultat |
|---|----------|---------------|----------|
| 1 | Statut effectif `active` / `grace` / `expired` / `suspended` calculé sans cron | `test_me_reports_*` (4 tests) | PASS |
| 2 | `days_left` et `publicly_visible` exposés au pharmacien | idem | PASS |
| 3 | Re-valider un paiement validé est sans effet (1 reçu, 1 seul prolongement) | `test_revalidating_same_payment_is_idempotent` | PASS |
| 4 | Admin modifie le prix mensuel/annuel en BIF (strictement positif) | `test_admin_can_update_*`, `test_admin_cannot_set_negative_or_zero_price` | PASS |
| 5 | Non-staff ne peut pas modifier les tarifs | `test_non_staff_cannot_update_price` | PASS |
| 6 | Le prix modifié est celui que voit le pharmacien | `test_plans_endpoint_reflects_admin_price_change` + test intégration | PASS |
| 7 | Rappel d'échéance au titulaire avec jours restants et prix BIF | `test_expiry_notification_reaches_pharmacist_with_days_and_price` | PASS |

## Comportement confirmé par expérimentation en base
- **Avant échéance** : `base = max(ends_at, now)` → les jours restants sont conservés (ex. 10 j + 30 j = 40 j).
- **Après échéance, dans la grâce (J-3)** : profil encore visible ; validation d'un paiement → `active`, nouvelle échéance à +30 j.
- **Après grâce (J-10)** : profil masqué sur une pharmacie neuve ; validation → réactivation immédiate et visible à nouveau.
- `is_publicly_visible()` = vrai si **au moins un** abonnement de la pharmacie est valide (important pour les tests : la fixture globale crée un abonnement actif).

## Gaps connus
- Le rappel est envoyé par `manage.py notify_expiry` à J-7/J-3/J-1 : il doit être branché sur un cron quotidien (`0 8 * * *`) lors du déploiement. Aucun envoi doublon n'est garanti si la commande tourne deux fois le même jour (à durcir par journal si besoin).
- Le montant déclaré par le pharmacien est pré-rempli en lecture seule, mais un client API peut encore envoyer un montant arbitraire : la validation humaine de l'admin reste le garde-fou (cahier §5.3, parcours manuel).
- Le select de formule n'est pas encore relié à l'objet `Plan` de l'abonnement créé : le prix pré-rempli vient bien de `/plans/`, mais le plan enregistré sur l'abonnement reste celui de la souscription initiale.
