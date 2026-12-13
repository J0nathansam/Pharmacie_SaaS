# AUDIT_EXISTANT.md — Audit du prototype Pharmacie_SaaS

**Date :** 13 décembre 2026
**Périmètre :** dépôt local `/home/charles/Projets_Python/Pharmacie_SaaS`
**Méthode :** lecture intégrale des fichiers présents (aucune exécution navigateur, aucun test dynamique — voir limite en fin de document).
**Contrainte respectée :** aucun fichier frontend modifié.

> **Sources analysées (mise à jour 13/12/2026) :** le Markdown `Cahier_des_charges_SaaS_Pharmacies_Burundi.md` (1138 lignes) **et** la conversion texte du plan de création, `cahier_pharmacies/SaaS_Pharmcie_Burundi.txt` (244 lignes), fournie par le propriétaire. Le PDF d'origine reste non lisible par ce modèle mais sa conversion texte couvre bien les 9 pages (marqueurs `1/9` … `9/9` présents).
>
> **Déplacement des fichiers :** les 5 fichiers frontend ont été déplacés par le propriétaire de la racine vers `templates/`. `diff` contre `HEAD` prouve qu'ils sont **octet pour octet identiques** aux fichiers audités : l'analyse fonctionnelle reste valable, seul le chemin change. Les fichiers racine `01:` et `02:` (doublons) sont toujours présents.

---

## 1. État Git et protection de l'existant

- Branche active : `main`.
- 3 commits (`e406f08`, `ff6523b`, `9ac5c51`) — tous « Add files via upload ».
- **Dossiers non suivis : `cahier_pharmacies/` et `docs/`.** À ne pas écraser.
- **Déplacements non commités (faits par le propriétaire) :** les 5 fichiers frontend supprimés de la racine et recréés dans `templates/`. À respecter — je ne les modifie pas.
- Aucune autre modification non commitée détectée sur les fichiers suivis au moment de l'audit.
- Aucune branche de travail dédiée créée à ce stade (à créer avant implémentation, voir `PLAN_IMPLEMENTATION.md`).

## 2. Inventaire des fichiers

| Fichier | Rôle constaté | État |
|---|---|---|
| `index.html` (racine) + `templates/script.js` + `templates/style.css` | Pages légales (version autonome, CSS/JS externalisés) | Fonctionnel, statique |
| `templates/pharmacies-interface-v0-1.html` | Recherche publique (recherche meds/pharma, résultats, fiche), tout inline | Fonctionnel, **données fictives** — identique à l'original `HEAD` (`diff` = 0) |
| `templates/pharmacies-espace-pharmacie-v0-1.html` | Espace pharmacie (connexion, stock, profil, abonnement), tout inline | Fonctionnel, **simulé** — identique à l'original `HEAD` (`diff` = 0) |
| `templates/pharmacies-pages-legales-v0-1.html` | Pages légales (version autonome, tout inline) | Fonctionnel, statique — identique à l'original `HEAD` (`diff` = 0) |
| `templates/script.js` + `templates/style.css` | JS/CSS externalisés de la version autonome | Identiques à l'original `HEAD` (`diff` = 0) |
| `01:index.html.html` + `01:script.js` + `01:style.css.css` | Copie autonome de la recherche publique (scripts identiques à la version inline, vérifié par `diff`) | Redondant |
| `02:index.html.html` + `02:script.js` + `02:style.css.css` | Copie autonome de l'espace pharmacie (scripts identiques, CSS légèrement différent) | Redondant |
| `cahier_pharmacies/*.md`, `*.pdf`, `SaaS_Pharmcie_Burundi.txt` | Cahier des charges + plan de création + sa conversion texte | Non suivi par Git |

→ Les fichiers `01:` et `02:` (le `:` fait partie du nom) sont des **doublons** des deux pages v0.1 avec CSS/JS séparés. Ils ne sont pas des dossiers. À conserver tels quels ; décision de consolidation à valider par le propriétaire (voir `QUESTIONS_A_VALIDER.md`).

## 3. Inventaire page par page

| Page ou composant existant | Fonction actuelle | État constaté | À conserver | À corriger ou compléter |
|---|---|---|---|---|
| `pharmacies-interface-v0-1.html` — accueil | Saisie d'un ou plusieurs médicaments (tags), ou recherche pharmacie par nom ; boutons FR/EN/RN | Fonctionnel mais **100 % côté navigateur** | Oui — structure, design, i18n | Brancher sur `GET /api/v1/search/` ; retirer les données codées en dur |
| `pharmacies-interface-v0-1.html` — résultats | Cartes pharmacies avec nb médicaments trouvés, distance, fraîcheur (« Mis à jour récemment » / « À confirmer »), lien fiche | Fonctionnel avec données de démo | Oui — rendu et règles d'affichage | Classement réel serveur (nb trouvés → fraîcheur → distance), seuils configurables, exclusion > 7 jours |
| `pharmacies-interface-v0-1.html` — fiche pharmacie | Horaires, garde, stock, prix, liens `tel:`, WhatsApp, Google Maps | Fonctionnel avec données de démo | Oui | Champs publics limités par l'API ; prix conditionné à `afficher_prix` |
| `pharmacies-espace-pharmacie-v0-1.html` — connexion | Champ `type="email"` + mot de passe, `onsubmit` met `auth=1` **sans aucune vérification** | **Fictif / non sécurisé** | Oui — structure et libellés ; **le champ mot de passe sera supprimé côté frontend avec accord (Q14)** | Remplacer par flux **« Continuer avec Google »** ; validation email serveur ; limitation des tentatives ; **aucun mot de passe stocké** (décision propriétaire du 13/12/2026) |
| `pharmacies-espace-pharmacie-v0-1.html` — stock | Boutons Disponible/Rupture, prix, KPI, « Mon stock est toujours exact », bouton « Démo : avancer de 3 jours », import CSV | Fonctionnel en mémoire only (`days`, `it[]`) | Oui — UX et bouton de confirmation | Persistance backend, audit (utilisateur + date), import sécurisé avec aperçu et rapport |
| `pharmacies-espace-pharmacie-v0-1.html` — profil | Nom, adresse, téléphone, WhatsApp, horaires, garde, affichage des prix | Enregistrement local factice (`$("#pm").textContent`) | Oui — champs | Validation serveur, isolation multi-pharmacie |
| `pharmacies-espace-pharmacie-v0-1.html` — abonnement | Formule pilote, déclaration paiement (méthode, montant, référence), historique | Fonctionnel en mémoire (`pays[]`) | Oui — parcours de déclaration | Statuts serveur, reçu numéroté unique, vérification admin, période de grâce |
| `pharmacies-pages-legales-v0-1.html` / `index.html` | Confidentialité, CGU, cookies, remboursement, bannière consentement (`localStorage.ck`) | Fonctionnel ; textes avec crochets `[nom de l’exploitant]` à compléter | Oui — structure et bannière | Textes à faire valider par un juriste ; traductions FR/EN/RN déjà présentes |
| Design system (couleurs `#0B6B4F`, « Source Sans 3 » non présente — police système utilisée, 44px min, focus visible, dark mode) | Cohérent entre pages | Bon | Oui | Remplacer l'illustration `mq` (bandeau animé) par des données réelles ou la retirer si jugé trompeur |

## 4. Cartographie prototype ↔ cahier des charges

| Exigence (§ CDC) | État prototype | Décision |
|---|---|---|
| §3.1 Recherche multi-médicaments, synonymes, forme/dosage | 6 médicaments codés en dur, `includes()` simple, pas de forme/dosage | **Adapter** — garder l'UI, matcher côté API |
| §3.2 Recherche pharmacie | Filtrage sur tableau local | **Adapter** |
| §3.3 Classement nb trouvés → fraîcheur → distance | Implémenté en JS (`.sort`) | **Adapter** — déplacer la règle dans le backend (source de vérité) |
| §3.4 Profil public | Fiche statique | **Adapter** |
| §3.5 Stock + confirmation globale | Bouton « stock toujours exact » présent | **Compléter** — persistance + audit |
| §3.5 Import CSV | Parse minimal (`split(/[;,\t]/)`), appliqué directement, **aucun aperçu, aucune détection d'ambiguïté** | **Compléter** — workflow complet côté backend |
| §4.1 Fraîcheur 2/7 jours | Seuils codés en dur dans `status()` (`days<=2`, `<=7`) | **Adapter** — config DB |
| §4.2 Statuts pharmacie | Aucun | **Créer** |
| §5 Abonnements/paiements | Formule pilote codée en dur, paiements locaux | **Créer** (backend) / **Adapter** (UI) |
| §6.1 Connexion Google | Absente | **Créer** |
| §6.2 Alternative email/mot de passe | Formulaire présent mais **accepte n'importe quoi** — **écarté par décision propriétaire : Google uniquement** | **Retirer** le mot de passe / **Adapter** l'email au profit de Google — voir point critique ci-dessous |
| §6.3 Appartenance pharmacie | Aucune | **Créer** |
| §7.5 Isolation multi-pharmacie | Aucune (une seule pharmacie fictive) | **Créer** + tests |
| §9 PWA | Absente | **Créer** |
| §10 Multilingue | FR/EN/RN (kirundi en plus du cahier) déjà centralisés dans `T`/`U`/`D` | **Réutiliser** |
| §11 Sécurité | `novalidate` sur les formulaires, `innerHTML` avec valeurs non échappées, secret aucun | **Compléter** côté backend |
| §12 Administration | Absente | **Créer** |
| §13 Tests | Aucun test | **Créer** |

## 5. Point critique : validation de l'adresse email du pharmacien

**Constat dans `pharmacies-espace-pharmacie-v0-1.html` (lignes 63 et 129) :**

```html
<input id="em" type="email" autocomplete="username">
...
$("#lf").onsubmit = e => { e.preventDefault(); auth = 1; ... };
```

- Le formulaire porte `novalidate` (ligne 62) : **la contrainte HTML `type="email"` est désactivée**.
- Le JavaScript ne lit même pas `#em` : n'importe quelle chaîne, champ vide compris, connecte l'utilisateur (`auth=1`).
- Aucun contrôle serveur n'existe (il n'y a pas de backend).
- `pharmacien@`, `abc`, `a@b`, `jean@pharmacie..bi`, espaces, caractères de contrôle sont acceptés.

**Risque direct pour ton besoin :** l'email reste crucial **même sans mot de passe** : il identifie le compte lié au `sub` Google et servira aux communications de récupération de compte / vérification. Une adresse invalide ou non normalisée permettra des doublons (`Jean@x.bi` vs `jean@x.bi`), empêchera la liaison de compte sécurisée (§6.1 : « ne pas fusionner automatiquement deux comptes sur la seule base d'une adresse email ») et ouvrira la porte à l'abus des flux de récupération. Le cahier confirme §11.1 : « validation des données côté serveur ».

**Décision propriétaire (13/12/2026) :** aucun mot de passe utilisateur ne sera stocké. L'authentification se fera exclusivement via **Google Identity Services / OpenID Connect** — Google vérifie l'identité ; le backend ne conserve que le `sub` stable, l'email validé, les rôles et les memberships. Le formulaire `#pw` du prototype devra être retiré **uniquement avec ton accord et celui de ton pote** (Q14).

**Mesures proposées (côté backend uniquement, sans toucher au HTML) :**

1. **Validator serveur unique** (Django `EmailValidator` + `EmailField`) appliqué à : liaison du compte Google, invitation membre, changement d'email, récupération de compte.
2. **Normalisation** : `strip()`, minuscules sur le domaine (et sur le local part selon la politique retenue — à valider), suppression des espaces invisibles ; longueur max 254 caractères.
3. **Rejet** des domaines sans point, des `..`, des caractères de contrôle, des domaines à tiret en début/fin ; contrôle DNS/MX configurable (à valider — peut bloquer des domaines locaux de test).
4. **Unicité** case-insensitive au niveau DB (`UniqueConstraint` sur `Lower(email)`), avec transaction atomique.
5. **Réponse uniforme** pour la récupération de compte : toujours `202 Accepted` avec le même message, quoi qu'il arrive (pas d'énumération — §6.2 transposé).
6. **Rate limiting** par IP + par email sur les endpoints sensibles (échange `id_token`, liaison de compte, récupération) — §11.1.
7. **Tests RED en premier** (TDD) : emails valides acceptés, invalides rejetés avec 400, normalisation, casse, doublons, récupération silencieuse, **et aucun champ `password` nulle part en base ni dans les sérialiseurs**.

→ Détail des règles et décisions à confirmer dans `QUESTIONS_A_VALIDER.md` (Q15–Q18).

## 6. Limites de cet audit

- Aucun navigateur/serveur lancé : le comportement responsive, le dark mode et les parcours ont été déduits de la lecture du code, pas observés. Le cahier exige un test reproductible (§0.2) — à faire avant implémentation si tu veux une validation visuelle.
- Le PDF source n'est pas lisible par ce modèle (voir note en tête).
- Aucun backend, requirements.txt, package.json, ou configuration d'environnement n'existe : la stack cible (Django/DRF/PostgreSQL du §7.2) est à créer de zéro.

## 6bis. Conflit de stack entre les deux documents (arbitré)

Le plan de création converti (`SaaS_Pharmcie_Burundi.txt`, §6, lignes 109–128) propose **React + TypeScript + Vite, Supabase, Cloudflare Pages**, alors que le cahier des charges détaillé (§7.2, §0.1, §18) impose **Django + DRF + PostgreSQL** et interdit explicitement de migrer le prototype vers React « par préférence personnelle ».

**Arbitrage retenu :** le cahier des charges détaillé prévaut — il est postérieur (13/12 vs 8/12), plus précis, et contient une instruction impérative. Le plan de création est traité comme **document de cadrage commercial** (parcours, seuils, tarifs, visites pharmacies, budget), pas comme décision technique. Le choix Django/DRF/PostgreSQL est donc maintenu. Ce point est consigné dans `QUESTIONS_A_VALIDER.md` (Q24) si le propriétaire souhaite revenir dessus.

Les éléments utiles du plan de création et **non contradictoires** sont intégrés : seuils 2/7 jours (§3), période de grâce 7 jours, interdiction du classement payant, prix BIF facultatif, reçu numéroté, recherche anonyme, ABREMA/OBR à vérifier, objectifs du pilote (6/10 et 3/10 puis 8/10, 6/10, 3 abonnements).

## 7. Conclusion

Le prototype est **visuellement abouti et bien structuré** (design system cohérent, i18n centralisée, accessibilité de base correcte), mais **toutes les données et règles sont côté navigateur**. Le point le plus urgent, avant même le choix de la stack, est la **validation serveur de l'email** et la mise en place du contrat d'API, car la liaison de compte Google et la récupération en dépendent directement. **Aucun mot de passe utilisateur ne sera stocké** (décision propriétaire). Aucun fichier frontend n'a été modifié lors de cet audit.
