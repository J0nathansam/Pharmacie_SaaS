# MAPPING_FONCTIONNALITES.md — Prototype ↔ exigences du cahier des charges

**Date :** 13 décembre 2026
**Références :** `cahier_pharmacies/Cahier_des_charges_SaaS_Pharmacies_Burundi.md` (cahier détaillé, prioritaire) + `cahier_pharmacies/SaaS_Pharmcie_Burundi.txt` (plan de création converti, 9 pages — utilisé pour les parcours, seuils et objectifs ; sa stack React/Supabase est écartée au profit du §7.2 du cahier, voir Q24). Les fichiers frontend auditées sont désormais dans `templates/`.

Légende des décisions (§0.3 du cahier) : **Réutiliser** / **Adapter** / **Compléter** / **Créer** / **Retirer**.

| # | Exigence (section CDC) | Élément existant | Décision | Détail de l'action (backend uniquement sauf mention) |
|---|---|---|---|---|
| 1 | §2.1 Recherche sans compte | `pharmacies-interface-v0-1.html` §accueil | Adapter | API publique `GET /api/v1/search/` sans session requise ; garder le formulaire tel quel |
| 2 | §3.1 Multi-médicaments | `#tags`, `#add`, `sel[]` | Adapter | Envoyer `?medicaments=...` à l'API ; matcher par id stable, pas par `includes` |
| 3 | §3.1 Forme/dosage/synonymes | `M[]` (6 entrées), `nn()` | Adapter | Table `medicines` + `medicine_synonyms` ; recherche `pg_trgm` ; refuser les correspondances de dosage different |
| 4 | §3.2 Recherche pharmacie | `mode="ph"`, `nm` | Adapter | `GET /api/v1/pharmacies/?q=` avec filtre `statut=validee` et abonnement actif |
| 5 | §3.3 Classement objectif | `.sort((a,b)=>b.c-a.c \|\| b.p.f-a.p.f \|\| a.p.d-b.p.d)` | Adapter | Déplacer le tri dans le backend ; départage stable documenté (ex. id croissant) |
| 6 | §3.3 Interdiction du classement payant | Aucun prix dans le tri actuel | Réutiliser | Conserver le principe ; le garantir par tests + absence de champ `poids_paye` |
| 7 | §3.4 Informations publiques | `card(i)` | Adapter | Serializer public white-list ; `afficher_prix` pilote l'affichage du prix |
| 8 | §3.5 Stock par médicament | `it[]`, `.sb`, `.pi` | Compléter | `POST/PATCH /api/v1/stocks/` avec `pharmacy_id` **dérivé de la session**, jamais du navigateur |
| 9 | §3.5 Confirmation globale | `#cf` → `touch()` | Compléter | `POST /api/v1/stocks/confirm-all/` → horodatage + `confirmed_by` |
| 10 | §3.5 Import CSV | `#imp` → lecture `f.text()` directe | Compléter | Upload + validation + aperçu + rapport + trace (aucune exécution de contenu) |
| 11 | §4.1 Fraîcheur 2/7 j | `status()` (`days<=2`, `<=7`) | Adapter | Paramètres DB (`freshness_recent_days`, `freshness_stale_days`), configurables admin |
| 12 | §4.2 Statuts pharmacie | Aucun | Créer | `statut` + transitions + motif + trace |
| 13 | §4.3 Période de grâce 7 j | `plan()` date figée | Créer | `subscriptions.grace_days`, calcul serveur de la visibilité publique |
| 14 | §4.5 Recherches sans résultat | `t("none")` | Compléter | `search_logs` anonymisé (aucun identifiant ni position) |
| 15 | §5.1 Formules | `t("pilot")` codé en dur | Créer | Table `plans`, prix en BIF configurable, jamais dans le frontend |
| 16 | §5.2/5.3 Paiements | `#pf`, `pays[]` | Compléter | `payments` + statuts + validateur + reçu numéroté unique ; pas de PIN stocké |
| 17 | §6.1 Google | Absent | **Créer — SEUL MODE D'AUTH** | Vérification `id_token` serveur (iss/aud/exp/signature/nonce), `sub` comme clé externe ; **décision propriétaire : Google exclusivement** |
| 18 | §6.2 Alternative email/mot de passe | `#em` + `#pw`, `novalidate`, `auth=1` | **Retirer / Adapter — PRIORITAIRE** | **Aucun mot de passe stocké** ; validation email stricte pour la liaison Google, rate limit, récupération silencieuse ; suppression du champ `#pw` côté frontend **sous réserve d'accord (Q14)** |
| 19 | §6.3 Appartenance | Aucune | Créer | `pharmacy_memberships` + invitation/acceptation/révocation |
| 20 | §7.3 API versionnée | Aucune | Créer | `/api/v1/...`, réponses cohérentes, codes HTTP, docs OpenAPI |
| 21 | §7.5 Isolation multi-pharmacie | Une pharmacie fictive | Créer | Filtrage serveur + tests A-ne-peut-pas-voir-B |
| 22 | §8.3 Écrans | 4 pages couvrent accueil/résultats/fiche/connexion/stock/profil/abonnement | Réutiliser | Ne pas créer de nouvelles pages ; brancher les existantes sur l'API |
| 23 | §9 PWA | Aucune | Créer | Manifest + service worker **côté projet plus tard** (pas de modification frontend sans accord) |
| 24 | §10 FR/EN/RN | `T`, `U`, `D` déjà centralisés | Réutiliser | Côté backend : messages d'erreur traduits (FR/EN) via gettext ; RN à confirmer |
| 25 | §11.1 Sécurité | `novalidate`, `innerHTML` non échappé | Compléter | Validation DRF, échappement, CORS, CSRF, rate limit, secrets en `.env` |
| 26 | §12 Administration | Aucune | Créer | Endpoints admin + journal d'audit non modifiable |
| 27 | §13 Tests | Aucun test | Créer | TDD : unités validateur, intégration API, isolation, imports malveillants |

## Décisions de périmètre pour le lot 1 (backend uniquement)

**Dans le lot 1 :** items 1, 2, 5, 7, 11 (partie backend), **17 (auth Google — seul mode)**, 18 (validation email, sans mot de passe), 19, 20, 24 (messages d'erreur), 25, 27.
**Reporté :** 3 (catalogue riche), 8–10 (stock/import), 12–16 (cycle de vie + paiements), 22 (câblage frontend — **accord requis**), 23 (PWA — **accord requis**), 26 (admin complet).

→ Le support du catalogue (item 3) sera minimal dans le lot 1 : quelques médicaments de démonstration en base pour rendre la recherche testable de bout en bout, sans prétendre que c'est le catalogue définitif.
