# QUESTIONS_A_VALIDER.md — Décisions métier ouvertes

**Date :** 13 décembre 2026
**Règle :** ne pas inventer les réponses. Poser au propriétaire au moment opportun sans bloquer les travaux indépendants.

## Reprises du cahier (§17) — à confirmer

| # | Question | Impact backend |
|---|---|---|
| Q1 | Bujumbura seulement ou tout le Burundi au lancement ? | Filtre géographique / `quarter` |
| Q2 | Hôpitaux avec pharmacie éligibles à l'inscription ? | Valeurs de `Pharmacy.type` |
| Q3 | Quels documents précis pour vérifier un établissement ? | Champs justificatifs + stockage sécurisé |
| Q4 | Qui a le droit de valider une pharmacie ? | Rôle `agent_administratif` |
| Q5 | Plusieurs utilisateurs **et plusieurs points de vente** par pharmacie ? | `Membership`, pharmacie active en session, `StockItem.pharmacy` |
| Q6 | Prix affiché par médicament ou toujours facultatif ? | Déjà prévu `show_prices` — à confirmer |
| Q7 | Horaires de garde saisis manuellement ou calendrier ? | `on_duty` bool vs table de garde |
| Q8 | Seuils 2 j / 7 j et grâce 7 j confirmés ? | `recent_days`, `stale_days`, `grace_days` |
| Q9 | Tarifs pilote/mensuel/annuel retenus ? | `Plan.price_bif` |
| Q10 | Méthodes de paiement réellement disponibles au lancement ? | Enum `Payment.method` |
| ~~Q11~~ | ~~Connexion Google obligatoire ou option ?~~ | **TRÈSÉE par le propriétaire le 13/12/2026 : Google exclusivement, aucun mot de passe utilisateur stocké.** Le backend conserve `sub` + email validé + droits. Le cahier §6.2 restera non implémenté (choix propriétaire prévalant). |
| Q12 | Données exactes visibles publiquement sur le profil ? | Serializer public whitelisté |
| Q13 | Hébergeur et budget mensuel acceptables ? | `settings/prod.py`, Postgres géré ou non |

## Questions ajoutées lors de l'audit

| # | Question | Pourquoi c'est bloquant |
|---|---|---|
| Q14 | **Accord pour brancher le frontend existant sur l'API ?** | Le frontend est réservé à ton pote. Le lot 1 reste backend-only ; le câblage (formulaires → API) nécessite ton feu vert et le sien. |
| Q15 | **Règle email — casse du domaine : forcer en minuscules ?** | `Jean@Pharmacie.BI` doit-il être le même compte que `jean@pharmacie.bi` ? Recommandation : oui (domaine case-insensitive selon RFC). |
| Q16 | **Règle email — casse du local part : sensible ou non ?** | Recommandation : **sensible** (RFC 5321), mais normaliser à la baisse au moment de l'inscription pour éviter les doublons accidentels. À trancher explicitement. |
| Q17 | **Durée de validité du lien de récupération de compte et politique de renvoi ?** | Recommandation : 30 min, usage unique, renvoi limité (ex. 3 par heure par email). |
| Q18 | **Contrôle DNS/MX du domaine email à la liaison du compte Google ?** | Utile pour la récupération, mais peut bloquer des domaines de test internes. Recommandation : activé en prod, désactivé en dev/test via setting. |
| Q19 | **Faut-il conserver les fichiers `01:` et `02:` (doublons) ?** | Ils sont redondants avec les pages v0.1. Aucune suppression ne sera faite sans accord (§0.4). |
| Q20 | **Le PDF `cahier_pharmacies/…plan de création.pdf` peut-il être converti en texte ou résumé ?** | Ce modèle ne peut pas le lire. S'il contient des exigences supplémentaires, elles manquent à l'analyse. |
| Q21 | **Envoi d'email réel (SMTP) dès le lot 1 ou service fictif injecté ?** | Pour la récupération de compte, l'envoi réel nécessite des credentials (secrets). Recommandation : abstraction `EmailSender` + backend console en dev, SMTP en prod. |
| Q22 | **Langue des messages d'erreur API : FR uniquement ou FR/EN/RN ?** | Le frontend gère FR/EN/RN. Recommandation : FR par défaut + EN, RN à confirmer (le cahier §10 ne prévoit que FR/EN ; le prototype a ajouté RN). |
| Q23 | **Le champ mot de passe `#pw` du prototype doit-il être retiré côté frontend ?** | Cohérent avec « aucun mot de passe stocké ». **Nécessite ton accord ET celui de ton pote** — je ne toucherai pas au frontend sans feu vert (Q14). |
| ~~Q20~~ | ~~PDF illisible~~ | **RÉSOLU :** le propriétaire a fourni `cahier_pharmacies/SaaS_Pharmcie_Burundi.txt` (conversion des 9 pages). Analysé. |
| Q24 | **Conflit de stack : le plan de création propose React/Vite + Supabase + Cloudflare, le cahier détaillé impose Django/DRF/PostgreSQL.** | **Arbitrage provisoire : cahier détaillé prévaut** (postérieur, impératif, interdit explicitement la migration React). Confirme si tu veux plutôt suivre le plan de création — cela changerait toute l'architecture. |
| Q25 | **Les fichiers `templates/` sont-ils la seule source frontend à conserver ?** | Les doublons racine `01:`/`02:` restent présents. Aucune suppression sans accord (§0.4 du cahier). |

## Décisions déjà prises sans accord supplémentaire (cadrage technique, réversibles)

- Stack Django/DRF/PostgreSQL conforme §7.2 (pas de React/Vue — §0.1 du cahier).
- Aucun fichier frontend modifié à ce stade (y compris le champ `#pw`, voir Q23).
- **Google exclusif, zéro mot de passe stocké** (décision propriétaire du 13/12/2026) — voir Q11.
- Aucun commit Git créé pendant l'audit.
- Aucune suppression de fichier, aucun secret généré.
