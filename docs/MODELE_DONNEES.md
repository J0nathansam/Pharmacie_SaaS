# MODELE_DONNEES.md — Modèle de données initial

**Date :** 13 décembre 2026
**Statut :** proposition à valider. Dérivé du §7.4 du cahier des charges.

## 1. Entités et relations

```
User ──< Membership >── Pharmacy ──< StockItem >── Medicine
  │                        │                          └──< MedicineSynonym
  │                        ├──< Subscription >──< Payment >── Receipt
  │                        └── AuditLog (acteur = User, cible = Pharmacy ...)
  └── SearchLog (anonyme, sans FK vers User)
```

## 2. Détail des modèles

### `accounts.User`
| Champ | Type | Contraintes |
|---|---|---|
| `id` | bigserial | PK |
| `email` | EmailField(254) | **normalisé à la baisse**, unique via `UniqueConstraint(Lower("email"))` |
| `email_local_part` | char/varchar | optionnel, pour politique de casse du local part (Q16) |
| ~~`password`~~ | — | **SUPPRIMÉ — décision propriétaire : aucun mot de passe stocké** |
| `google_sub` | varchar(255) | **unique, NOT NULL** — identifiant stable de Google, seule clé d'authentification (§6.1) |
| `full_name` | varchar(150) | |
| `is_active` | bool | défaut `true` |
| `is_staff` / `is_superuser` | bool | **jamais assignable par l'utilisateur** |
| `phone` | varchar(20) | optionnel, validé format international |
| `created_at` / `updated_at` | datetime | |

### `accounts.AccountRecoveryToken` (récupération de compte — pas de mot de passe)
| Champ | Type | Contraintes |
|---|---|---|
| `user` | FK | |
| `token_hash` | char(64) | hash du token, jamais le token en clair |
| `expires_at` | datetime | courte durée (ex. 30 min — Q17) |
| `used_at` | datetime | nullable, usage unique |
| `created_at` | datetime | |

### `pharmacies.Pharmacy`
| Champ | Type | Contraintes |
|---|---|---|
| `id` | bigserial | PK — jamais accepté tel quel du client |
| `name` | varchar(200) | obligatoire |
| `type` | varchar(50) | optionnel (Q2) |
| `address`, `quarter`, `lat`, `lon` | | `lat/lon` nullables avec contrainte de plage |
| `phone`, `whatsapp` | varchar(20) | |
| `opening_hour`, `closing_hour` | time | |
| `on_duty` | bool | |
| `show_prices` | bool | pilote l'affichage public du prix (§3.4) |
| `license_number` | varchar(100) | justificatif (Q3) |
| `status` | enum | `brouillon`, `demande_soumise`, `en_verification`, `validee`, `refusee`, `suspendue`, `cloturee` |
| `status_reason` | text | obligatoire pour refus/suspension |
| `created_at` / `updated_at` | datetime | |

### `pharmacies.Membership`
| Champ | Type | Contraintes |
|---|---|---|
| `user` | FK | |
| `pharmacy` | FK | |
| `role` | enum | `titulaire`, `gestionnaire_stock`, `lecture_seule`, ... (Q5) |
| `status` | enum | `invite`, `accepte`, `revoque` |
| `invited_at` / `accepted_at` | datetime | |
| `unique(user, pharmacy)` | | contrainte |
| `user.is_active_pharmacy` | | « pharmacie active » stockée dans la session, pas en DB globale (Q5) |

### `catalog.Medicine`
`id`, `generic_name`, `brand_name`, `form`, `dosage`, `prescription_only`, `is_active`, `created_at`.
**Règle :** deux médicaments avec même nom mais forme/dosage différents restent distincts (§3.1).

### `catalog.MedicineSynonym`
`id`, `medicine` FK, `label`, `language` (`fr`, `en`, `rn`…), `validated` bool.

### `stocks.StockItem`
| Champ | Type | Contraintes |
|---|---|---|
| `pharmacy` | FK | indexé |
| `medicine` | FK | |
| `available` | bool | |
| `price_bif` | decimal(12,2) | nullable, affiché seulement si `pharmacy.show_prices` |
| `last_confirmed_at` | datetime | **source de vérité de la fraîcheur** (§4.1) |
| `confirmed_by` | FK User | audit interne |
| `unique(pharmacy, medicine)` | | pas de doublon |
| `created_at` / `updated_at` | datetime | |

### `subscriptions.Plan`
`id`, `code` (`pilote`, `mensuel`, `annuel`), `price_bif`, `duration_days`, `is_active`. **Prix en DB, jamais dans le frontend** (§5.1).

### `subscriptions.Subscription`
`pharmacy` FK, `plan` FK, `starts_at`, `ends_at`, `grace_days`, `status` (`active`, `grace`, `expiree`, `suspendue`, `cloturee`), `created_at`.

### `payments.Payment`
`subscription` FK, `amount_bif`, `method` (`especes`, `lumicash`, `ecocash`), `reference`, `status` (`en_attente`, `soumis`, `en_verification`, `valide`, `rejete`, `rembourse`, `annule`), `validator` FK User nullable, `validated_at`, `reason`, `created_at`. **Aucun champ PIN/secret de portefeuille.**

### `payments.Receipt`
`number` unique (numérotation serveur, non réutilisable), `payment` FK one-to-one, `issued_at`, `pdf` (stockage sécurisé).

### `search.SearchLog`
`term_hash` (ou terme anonymisé), `results_count`, `created_at`. **Aucune FK User, aucune position précise** (§7.4).

### `audit.AuditLog` — append-only
`actor` FK, `action`, `object_type`, `object_id`, `result`, `reason`, `created_at`. Aucune mutation via API.

## 3. Règles d'isolation (§7.5) — à prouver par tests

1. `queryset = StockItem.objects.filter(pharmacy=request.user.pharmacy_active)` : jamais un queryset global.
2. Un `pharmacy_id` dans le payload est **ignoré** pour les endpoints `/pharmacies/me/...`.
3. Sur les endpoints publics, serializer whitelisté : `name`, `address`, `phone`, `whatsapp`, `hours`, `on_duty`, `status`, `stock` (avec fraîcheur), `price` **si `show_prices`**.
4. Scénarios de test obligatoires :
   - User A tente `GET /api/v1/pharmacies/me/stocks/` avec l'id de B en query → 404/ignoré.
   - User A tente `PATCH /api/v1/stocks/{id_de_B}/` → 404.
   - User ordinaire tente `PATCH /api/v1/admin/pharmacies/{id}/status/` → 403.
   - Requête sans session sur endpoint privé → 401.

## 4. Fraîcheur (calcul serveur, §4.1)

```
age = now - last_confirmed_at
age <= recent_days  → "Mis à jour récemment"        (défaut 2)
age <= stale_days   → "À confirmer par téléphone"   (défaut 7), classement dégradé
age >  stale_days   → retiré des résultats publics + avertissement pharmacie
```
`recent_days` / `stale_days` configurables (admin, Q8). La date de création ne doit **jamais** servir de replacement.

## 5. Points de validation restants

- Q3 (documents justificatifs), Q5 (plusieurs pharmacies / points de vente), Q6 (prix facultatif — déjà prévu `show_prices`), Q8 (seuils), Q16 (casse du local part de l'email), Q17 (durée du token de récupération), **Q11dev (décision entérinée : Google exclusif, aucun mot de passe)**.
