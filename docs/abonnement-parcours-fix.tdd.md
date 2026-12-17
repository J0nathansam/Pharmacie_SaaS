# Rapport de preuve TDD — Parcours demande d'abonnement (pharmacien)

## Source
Aucun plan fourni ; user journeys dérivés pendant ce TDD, à partir du cahier des charges §5.1/5.2/5.3 et de la vérification du parcours existant.

## User journeys
1. En tant que pharmacien, je choisis une formule mensuelle ou annuelle et le montant correspondant est pré-rempli selon le tarif configurable en DB, afin de déclarer le bon paiement.
2. En tant que pharmacien, je vois si ma demande est en cours d'examen ou déjà validée.
3. En tant que pharmacien, je peux déclarer un paiement en espèces, Lumicash ou EcoCash.
4. En tant qu'administrateur, je valide ou rejette une déclaration avec motif, afin d'activer ou non l'abonnement.
5. En tant que pharmacien, mes écritures (déclaration, profil, stock) fonctionnent en production avec la protection CSRF.

## Preuves RED / GREEN

| Étape | Commande | Résultat | Commit |
|-------|----------|----------|--------|
| RED (tarifs + statut) | `pytest apps/subscriptions/tests/test_plans_api.py -q --no-cov` | **4 failed** — `NoReverseMatch: subscription-plans`, `KeyError: payment_status` | `2978f5d` |
| GREEN (backend) | idem | **4 passed** | `cc40f6b` |
| RED (rejet admin) | `pytest apps/payments/tests/test_reject_api.py -q --no-cov` | **2 failed** — `NoReverseMatch: payment-reject` | `0420c0f` |
| GREEN (rejet) | `pytest apps/payments/tests -q --no-cov` | **6 passed** | `a750b01` |
| GREEN (suite complète) | `pytest -q --no-cov` | **257 passed** | `a750b01` |
| GREEN (CSRF cookie) | `pytest tests/test_csrf_cookie.py -q --no-cov` | **2 passed** | `a750b01` |

## Garanties

| # | Garantie | Test / preuve | Type | Résultat |
|---|----------|---------------|------|----------|
| 1 | Les tarifs mensuel/annuel viennent de la DB, pas du frontend | `test_plans_endpoint_exposes_monthly_and_yearly_prices` + `curl /api/v1/subscriptions/plans/` → `{"mensuel":"25000.00","annuel":"250000.00"}` | API | PASS |
| 2 | Une déclaration en attente est signalée `pending_payment=True` | `test_subscription_me_exposes_pending_payment_status` | API | PASS |
| 3 | Un paiement validé est signalé `valide` | `test_subscription_me_reports_validated_payment` | API | PASS |
| 4 | Sans déclaration, aucun statut de demande | `test_subscription_me_without_payment_has_no_status` | API | PASS |
| 5 | Admin peut rejeter avec motif tracé ; user non-staff ne peut pas | `test_admin_can_reject_payment_with_reason`, `test_ordinary_user_cannot_reject_payment` | API | PASS |
| 6 | Cookie CSRF posé sur espace pharmacie et admin | `test_espace_pharmacie_sets_csrf_cookie`, `test_admin_page_sets_csrf_cookie` + `curl -D -` → `Set-Cookie: csrftoken=...` | Intégration | PASS |
| 7 | JS syntaxiquement valide | `node --check static/js/espace.js && node --check static/js/admin.js` | Outillage | PASS |

## Corrections apportées
- **CSRF** : `api()` envoie `X-CSRFToken` sur POST/PATCH ; `ensure_csrf_cookie` sur les vues frontend concernées (cause racine : le cookie n'était jamais émis).
- **Tarifs** : endpoint `GET /subscriptions/plans/` + migration seed `mensuel` (25 000 BIF/30 j) et `annuel` (250 000 BIF/365 j), modifiables via l'admin Django. Le `<select>` de formule pré-remplit le champ montant (lecture seule) ; ajout de l'option « Espèces (agent) ».
- **Statut de demande** : message dédié « en cours d'examen » / « validé » / autre statut dans la page Abonnement (fr/en/rn).
- **Admin** : boutons Valider / Rejeter (avec motif obligatoire) + endpoint de rejet tracé dans l'audit ; l'activation reste conditionnée à la validation admin.

## Gaps connus
- Les prix 25 000 / 250 000 BIF sont des **hypothèses** du cahier §5.1 (« à confirmer après visites terrain »). Ils sont en DB et modifiables via l'administration Django, sans déploiement.
- Aucune intégration mobile money automatique : le parcours reste manuel (déclaration + vérification admin), conformément au cahier §5.3.
- `PaymentValidateView` n'empêche pas la revalidation d'un paiement déjà validé (receipt `OneToOne` empêche le doublon de reçu, mais le prolongement serait appliqué deux fois). À durcir si besoin.
