# Cahier des charges fonctionnel et technique
## SaaS de recherche de médicaments et de gestion de disponibilité des pharmacies au Burundi

**Version :** 1.0 — document de travail  
**Date :** 13 décembre 2026  
**Statut :** base de spécification à valider avec les porteurs du projet et les pharmacies pilotes  
**Destinataire :** OpenCode et les agents de développement  
**Projet :** plateforme SaaS multi-pharmacies destinée au marché burundais

---

# 0. Instruction prioritaire à OpenCode : auditer et préserver l’existant

## 0.1 Règle impérative

Le dépôt contient déjà un prototype frontend réalisé en **HTML, CSS et JavaScript**. Ce prototype constitue le point de départ du travail.

**Ne reconstruis pas l’application depuis zéro. Ne supprime pas les pages existantes. Ne remplace pas arbitrairement le frontend par React, Vue ou un autre framework.**

Avant toute modification, tu dois examiner le code réellement présent dans le dépôt et comprendre son organisation. L’objectif est de transformer progressivement le prototype en une application fonctionnelle, sécurisée et maintenable, tout en réutilisant autant que possible les pages, composants, styles, ressources graphiques et interactions existants.

Dépôt communiqué par le propriétaire du projet :

`https://github.com/J0nathansam/Pharmacie_SaaS`

Si le dépôt est inaccessible depuis ton environnement, ne prétends pas l’avoir analysé. Signale précisément l’erreur (droits, URL, réseau, dépôt introuvable, etc.) et demande l’accès ou une copie locale. N’invente jamais le contenu des fichiers.

## 0.2 Première étape obligatoire : audit sans modification

Avant d’écrire ou de modifier du code :

1. Examiner l’arborescence complète du dépôt.
2. Lire les fichiers HTML, CSS et JavaScript pertinents, pas uniquement le README.
3. Identifier les pages, composants réutilisables, ressources, polices, icônes et images.
4. Examiner les liens de navigation, formulaires, boutons, menus, filtres et interactions.
5. Repérer les données statiques, données fictives, tableaux de démonstration et fonctions simulées.
6. Vérifier le comportement responsive sur mobile, tablette et ordinateur.
7. Repérer les problèmes d’accessibilité, de performance, de sécurité et de maintenabilité.
8. Identifier les bibliothèques et dépendances utilisées, leurs versions et leur utilité.
9. Vérifier les éventuels mécanismes de stockage local et déterminer s’ils ne servent qu’à la démonstration.
10. Produire un rapport d’audit avant de commencer l’implémentation.

Créer un inventaire page par page sous cette forme :

| Page ou composant existant | Fonction actuelle | État constaté | À conserver | À corriger ou compléter |
|---|---|---|---|---|
| À remplir après inspection | Description réelle | Fonctionnel / partiel / fictif / cassé | Oui / partiellement / non, avec justification | Travail nécessaire |

Chaque constat doit être fondé sur le code effectivement lu ou sur un test reproductible.

## 0.3 Cartographie entre le prototype et le cahier des charges

Après l’audit, produire une matrice reliant chaque exigence à l’existant :

- **Réutiliser :** le code répond déjà correctement au besoin.
- **Adapter :** la page existe mais doit être reliée au backend ou améliorée.
- **Compléter :** une partie de la fonctionnalité existe, mais il manque des éléments.
- **Créer :** aucun élément exploitable n’existe.
- **Retirer :** uniquement si un élément est réellement inutile, dangereux ou incompatible, avec justification et accord du propriétaire si la suppression est importante.

Ne pas confondre une interface visuellement terminée avec une fonctionnalité réellement opérationnelle. Un bouton qui affiche une alerte JavaScript, une liste codée en dur ou un formulaire sans API n’est pas une fonctionnalité métier terminée.

## 0.4 Protection du travail existant

Avant toute intervention :

- Vérifier l’état Git et les modifications non commitées.
- Créer une branche de travail dédiée.
- Préserver une référence du prototype initial.
- Ne jamais écraser les travaux non commités du propriétaire.
- Ne pas supprimer ou renommer des fichiers sans nécessité démontrée.
- Ne pas effectuer de migration destructive.
- Ne pas effacer les données existantes, même si elles semblent être des données de test, sans confirmation.
- Documenter les changements et les raisons de chaque changement structurel.

Procéder par étapes courtes et vérifiables. Après chaque étape, lancer les tests disponibles et expliquer ce qui a changé.

---

# 1. Présentation générale du projet

## 1.1 Problème à résoudre

Au Burundi, un patient qui recherche un ou plusieurs médicaments peut être obligé de se déplacer de pharmacie en pharmacie sans savoir à l’avance où ces produits sont disponibles. Il peut perdre du temps et de l’argent, particulièrement lorsque sa recherche concerne plusieurs médicaments.

Les pharmacies, de leur côté, ont besoin d’un moyen simple de présenter leurs coordonnées et de tenir à jour les disponibilités de leur stock sans devoir adopter un logiciel complexe.

## 1.2 Solution envisagée

Développer une plateforme web, utilisable sur téléphone et ordinateur, permettant :

- aux patients de rechercher un ou plusieurs médicaments ;
- de trouver les pharmacies qui déclarent ces médicaments disponibles ;
- de comparer les résultats selon le nombre de médicaments trouvés, la fraîcheur de l’information et la distance ;
- de consulter les coordonnées et informations pratiques des pharmacies ;
- aux pharmacies inscrites et validées de gérer leur profil et de mettre à jour leurs disponibilités ;
- aux administrateurs de vérifier les pharmacies, gérer le catalogue, contrôler les paiements et administrer les abonnements.

La plateforme doit être pensée comme un **SaaS multi-pharmacies** : plusieurs pharmacies indépendantes utilisent le même service, mais chacune ne peut accéder qu’à ses propres informations privées.

## 1.3 Objectifs

1. Réduire les déplacements inutiles des patients.
2. Améliorer la visibilité des pharmacies participantes.
3. Faciliter la mise à jour quotidienne des disponibilités.
4. Donner aux patients une information honnête sur la fraîcheur des stocks.
5. Construire un service simple, rapide et adapté aux téléphones modestes et aux connexions parfois instables.
6. Permettre au projet de financer son fonctionnement par des abonnements de pharmacies.
7. Construire une base technique évolutive, pouvant accueillir ultérieurement une application Android et de nouvelles fonctionnalités.

## 1.4 Hors périmètre de la première version

Les éléments suivants ne doivent pas être ajoutés implicitement à la première version :

- vente en ligne de médicaments ;
- paiement des médicaments par les patients ;
- livraison à domicile ;
- conseil ou diagnostic médical ;
- recommandation de traitement ou de dosage ;
- conservation des ordonnances des patients ;
- classement payant des pharmacies ;
- intégration automatique à des logiciels de caisse, sauf décision ultérieure.

La plateforme informe sur les disponibilités déclarées par les pharmacies. Elle ne remplace ni le pharmacien, ni une consultation médicale, ni les contrôles réglementaires.

---

# 2. Utilisateurs et espaces de la plateforme

## 2.1 Patient ou visiteur

Le patient utilise la recherche sans devoir créer de compte.

Il peut :

- rechercher un médicament ;
- ajouter plusieurs médicaments à une même recherche ;
- rechercher une pharmacie par son nom ;
- consulter les pharmacies correspondant à sa recherche ;
- voir le nombre de médicaments trouvés dans chaque pharmacie ;
- consulter l’état et la date de dernière confirmation du stock ;
- consulter le prix lorsqu’une pharmacie accepte de l’afficher ;
- consulter l’adresse, les horaires, les informations de garde et les contacts ;
- appeler une pharmacie ou ouvrir une conversation WhatsApp ;
- ouvrir un itinéraire dans Google Maps ;
- autoriser sa position pour calculer une distance, ou choisir un quartier manuellement.

La position du patient ne doit être demandée que si elle est utile et avec son consentement. Elle ne doit pas être conservée inutilement.

## 2.2 Pharmacie

La pharmacie dispose d’un espace privé après inscription et validation.

Elle peut :

- créer une demande d’inscription ;
- renseigner les informations de son établissement ;
- fournir les éléments nécessaires à la vérification de son autorisation d’exercer ;
- consulter le statut de validation de son établissement ;
- gérer les membres autorisés de son équipe, selon les rôles retenus ;
- modifier ses coordonnées, horaires et informations publiques ;
- consulter son catalogue de médicaments ;
- mettre à jour la disponibilité de chaque médicament ;
- importer un stock à partir d’un fichier CSV ou Excel ;
- confirmer rapidement que son stock a été vérifié ;
- consulter la date de dernière confirmation ;
- consulter son abonnement, son échéance et ses paiements ;
- consulter et télécharger ses reçus.

La pharmacie ne doit jamais pouvoir consulter ou modifier les données privées d’une autre pharmacie.

## 2.3 Administrateur de la plateforme

L’administrateur gère le service dans son ensemble.

Il peut :

- consulter les demandes d’inscription ;
- vérifier, accepter, refuser ou suspendre une pharmacie ;
- enregistrer le motif et la date de chaque décision ;
- gérer le catalogue central des médicaments et leurs synonymes ;
- gérer les formules d’abonnement ;
- enregistrer et vérifier les paiements ;
- activer, prolonger, suspendre ou clôturer un abonnement selon les règles ;
- consulter l’historique des opérations sensibles ;
- consulter des statistiques agrégées ;
- consulter la liste anonymisée des médicaments recherchés mais introuvables ;
- gérer les demandes d’assistance.

L’accès administrateur doit être protégé par une authentification renforcée, idéalement avec double authentification.

## 2.4 Rôles et permissions

Prévoir une gestion de rôles évolutive. Les rôles exacts doivent être confirmés avec les porteurs du projet, mais une première proposition est :

- **Superadministrateur :** contrôle complet de la plateforme.
- **Agent administratif :** vérification des pharmacies et gestion des dossiers autorisés.
- **Agent de paiement :** enregistrement et vérification des paiements, sans accès inutile aux autres données.
- **Titulaire ou responsable de pharmacie :** gestion de l’établissement, de son abonnement et de ses utilisateurs.
- **Gestionnaire de stock :** mise à jour des disponibilités et import de stock.
- **Consultation pharmacie :** accès en lecture seule aux informations autorisées.

Un utilisateur peut éventuellement être membre de plusieurs pharmacies. Dans ce cas, le système doit toujours connaître la pharmacie active et appliquer ses permissions dans ce contexte.

Aucun utilisateur ne doit pouvoir s’attribuer lui-même un rôle privilégié.

---

# 3. Fonctionnalités de la première version

## 3.1 Recherche publique de médicaments

La recherche doit permettre de saisir un ou plusieurs médicaments.

Pour chaque médicament, le catalogue doit pouvoir prendre en compte :

- nom générique ;
- nom commercial ;
- forme pharmaceutique ;
- dosage ;
- indication « sur ordonnance » lorsque cette information est connue et validée ;
- synonymes et variantes orthographiques ;
- langues ou variantes de saisie utiles.

La recherche doit éviter de considérer deux médicaments comme identiques uniquement parce que leurs noms se ressemblent. La forme et le dosage doivent être pris en compte.

Exemple : une recherche portant sur un médicament avec un dosage précis ne doit pas être considérée comme satisfaite par une présentation de dosage différent.

Prévoir une recherche tolérante aux fautes de frappe, sans produire de correspondances dangereuses ou trompeuses. Les correspondances incertaines doivent être présentées clairement ou demander une précision.

## 3.2 Recherche d’une pharmacie

Le visiteur peut rechercher une pharmacie par son nom.

Les résultats ne doivent inclure que les établissements autorisés à être visibles publiquement, selon leur statut de validation et leur abonnement.

## 3.3 Résultats multi-médicaments

Pour une recherche contenant plusieurs médicaments, chaque pharmacie doit afficher :

- le nombre de médicaments trouvés ;
- le nombre total de médicaments demandés ;
- les disponibilités correspondantes ;
- la fraîcheur des informations ;
- la distance, si une position ou un quartier est disponible ;
- le prix, uniquement s’il est fourni et que la pharmacie accepte de le publier.

Le classement doit respecter les critères suivants :

1. nombre de médicaments trouvés ;
2. fraîcheur des confirmations de stock ;
3. distance, si elle peut être calculée.

**Aucune pharmacie ne doit pouvoir payer pour améliorer son classement.** Les résultats doivent rester fondés sur les critères objectifs annoncés.

En cas d’égalité, le système doit appliquer une règle stable et documentée. Ne pas introduire de classement commercial caché.

## 3.4 Informations publiques d’une pharmacie

Le profil public peut présenter :

- nom de l’établissement ;
- type d’établissement, si nécessaire ;
- adresse ;
- position géographique ;
- téléphone ;
- WhatsApp ;
- horaires ;
- informations de garde ;
- statut de validation ;
- médicaments recherchés et disponibilités correspondantes ;
- date de dernière confirmation du stock ;
- prix, si la pharmacie accepte de les afficher ;
- lien vers un itinéraire.

Les informations doivent être vérifiées et modifiables uniquement par les personnes autorisées.

## 3.5 Gestion du stock par la pharmacie

La première version doit privilégier une interface extrêmement simple.

Pour chaque médicament du stock, prévoir au minimum :

- médicament ;
- forme et dosage ;
- statut « Disponible » ou « Rupture » ;
- prix facultatif ;
- date et heure de dernière confirmation ;
- utilisateur ayant effectué la confirmation, pour l’audit interne.

L’interface doit permettre une mise à jour rapide, notamment sur téléphone.

### Confirmation globale du stock

Prévoir un bouton du type :

**« Mon stock est toujours exact »**

Cette action doit enregistrer une nouvelle date de confirmation pour les éléments concernés, après une confirmation explicite de l’utilisateur.

Ne pas faire passer automatiquement un stock en « confirmé » simplement parce que l’utilisateur ouvre la page.

### Import CSV ou Excel

La pharmacie doit pouvoir importer son stock depuis un fichier CSV ou Excel.

Le processus doit :

1. accepter uniquement les formats autorisés ;
2. vérifier le type et la taille du fichier ;
3. présenter un aperçu avant import ;
4. détecter les colonnes reconnues ;
5. signaler les lignes invalides ou ambiguës ;
6. éviter les doublons ;
7. permettre de corriger ou d’exclure les lignes problématiques ;
8. demander une confirmation avant l’application des changements ;
9. produire un rapport d’import ;
10. conserver une trace de l’opération.

Ne jamais exécuter directement un fichier importé. Traiter toutes les valeurs comme des données non fiables.

---

# 4. Règles métier essentielles

## 4.1 Fraîcheur des stocks

La disponibilité publiée doit refléter la date de dernière confirmation, et non simplement la date de création de la ligne.

Règles initiales proposées dans le document de cadrage :

| Dernière confirmation | Présentation publique |
|---|---|
| 0 à 2 jours | « Mis à jour récemment » |
| 3 à 7 jours | « À confirmer par téléphone » et classement moins favorable |
| Plus de 7 jours | Ne plus présenter le médicament comme disponible dans les résultats ; avertir la pharmacie |

Ces seuils sont des paramètres métier à rendre configurables par l’administrateur. Ils devront être validés pendant le pilote.

Le système ne doit jamais présenter un stock ancien comme une disponibilité actuelle.

Une pharmacie doit pouvoir être avertie lorsque certaines disponibilités deviennent trop anciennes.

## 4.2 Statut d’une pharmacie

États proposés :

- brouillon ;
- demande soumise ;
- en vérification ;
- validée ;
- refusée ;
- suspendue ;
- clôturée.

Seules les pharmacies validées et répondant aux règles d’abonnement peuvent apparaître dans les résultats publics.

Toute suspension ou tout refus doit être accompagné d’un motif et d’une trace administrative.

## 4.3 Expiration d’un abonnement

Règle initiale proposée :

- à l’expiration, ouvrir une période de grâce de 7 jours ;
- après cette période, masquer le profil de la pharmacie des résultats publics ;
- conserver les données privées et l’historique ;
- permettre la réactivation après régularisation.

La période de grâce et ses effets exacts doivent être configurables et confirmés.

## 4.4 Médicaments sur ordonnance

Afficher une mention claire « Sur ordonnance » lorsque cette information est connue.

La plateforme ne doit jamais recommander de prendre un médicament, proposer un dosage ou encourager l’automédication.

## 4.5 Résultats vides et pénuries

Si aucun résultat n’est trouvé, l’application doit le dire honnêtement.

Elle peut proposer une recherche plus large ou afficher les coordonnées des pharmacies pertinentes si elles sont connues, mais ne doit jamais inventer une disponibilité.

Les recherches sans résultat peuvent être enregistrées sous forme anonymisée pour aider à enrichir le catalogue.

---

# 5. Abonnements et paiements

## 5.1 Formules initiales proposées

Les tarifs du document initial sont des hypothèses à valider auprès des pharmacies.

| Formule | Proposition initiale | Durée |
|---|---:|---:|
| Pilote | Gratuit | 2 mois |
| Mensuelle | Équivalent d’environ 10 USD, fixé en BIF | 1 mois |
| Annuelle | Prix de 10 mois | 12 mois |

Les prix définitifs doivent être exprimés en francs burundais (BIF), configurables depuis l’administration et confirmés après les visites terrain.

Ne pas coder les prix en dur dans les pages frontend.

## 5.2 Paiement en espèces

Un agent autorisé peut :

1. recevoir le paiement ;
2. enregistrer le montant, la date et la pharmacie ;
3. générer un reçu numéroté unique ;
4. remettre le reçu à la pharmacie ;
5. activer l’abonnement après validation de l’encaissement.

Chaque reçu doit être traçable et non réutilisable.

## 5.3 Paiement par Lumicash ou EcoCash

Pour la première version, le parcours prévu est manuel :

1. la pharmacie effectue le transfert via Lumicash ou EcoCash ;
2. elle saisit la référence de transaction dans son espace ;
3. elle indique le montant et la méthode ;
4. un administrateur vérifie la réception réelle sur le compte du projet ;
5. l’administrateur valide ou rejette la demande ;
6. l’abonnement est activé uniquement après validation.

**Une capture d’écran seule ne constitue jamais une preuve suffisante de réception du paiement.**

L’automatisation ne devra être développée que si un prestataire propose une API officielle et que le projet dispose des autorisations et contrats nécessaires.

Ne jamais simuler un paiement réel. Ne jamais demander ni stocker le PIN ou les identifiants secrets d’un portefeuille mobile.

Si une intégration officielle devient possible, prévoir :

- vérification serveur des notifications ;
- signature ou mécanisme d’authenticité du prestataire ;
- protection contre les notifications répétées ;
- identifiant unique de transaction ;
- traitement idempotent ;
- journalisation des changements de statut ;
- environnement de test ;
- procédure de rapprochement et de remboursement.

## 5.4 Statuts de paiement

Prévoir au minimum :

- en attente ;
- soumis ;
- en vérification ;
- validé ;
- rejeté ;
- remboursé ;
- annulé.

Chaque changement doit enregistrer l’auteur, la date, l’ancien statut, le nouveau statut et le motif lorsque nécessaire.

## 5.5 Remboursements

Règle proposée :

- remboursement en cas de double paiement ou d’erreur de montant ;
- pour l’abonnement annuel, possibilité de rembourser les mois non commencés.

Les conditions, délais, frais éventuels et modalités doivent être définis dans la politique de remboursement avant le lancement.

---

# 6. Authentification et comptes

## 6.1 Connexion avec Google

Prévoir un bouton « Continuer avec Google » pour faciliter la connexion des responsables et employés des pharmacies.

Utiliser un flux officiel Google Identity Services / OpenID Connect avec les permissions minimales nécessaires : `openid`, `email`, `profile`.

Google confirme l’identité du compte. **Google ne décide pas des droits dans la plateforme.** Le backend doit conserver et gérer les utilisateurs, leurs pharmacies, leurs rôles, leurs permissions et leurs abonnements.

Le backend doit :

- vérifier le jeton côté serveur ;
- contrôler la signature, l’émetteur (`iss`), le destinataire (`aud`) et l’expiration (`exp`) ;
- vérifier le nonce lorsque le flux utilisé l’exige ;
- utiliser l’identifiant Google stable (`sub`) comme identifiant externe ;
- ne jamais faire confiance à des informations de rôle envoyées par le navigateur ;
- ne pas fusionner automatiquement deux comptes sur la seule base d’une adresse email ;
- demander une procédure de liaison de compte sécurisée en cas de compte déjà existant.

Le secret client ne doit jamais être exposé dans le JavaScript frontend ni commité dans Git.

## 6.2 Autre moyen de connexion

Prévoir une solution alternative pour les utilisateurs qui ne souhaitent pas ou ne peuvent pas utiliser Google : email et mot de passe, ou lien de connexion sécurisé, selon la décision du propriétaire.

Si un mot de passe est utilisé :

- le hacher avec les mécanismes éprouvés du framework ;
- ne jamais le stocker en clair ;
- appliquer une politique de réinitialisation sécurisée ;
- limiter les tentatives de connexion ;
- ne jamais révéler si un email est inscrit lors d’une demande de réinitialisation.

## 6.3 Appartenance à une pharmacie

Une connexion réussie ne donne pas automatiquement accès à une pharmacie.

L’accès à l’espace d’une pharmacie nécessite une association validée entre le compte et l’établissement, avec un rôle explicite.

Prévoir invitation, acceptation et révocation des accès.

---

# 7. Architecture technique cible

## 7.1 Principes

L’application doit séparer clairement :

- le frontend : interface et interactions utilisateur ;
- le backend : règles métier, authentification, autorisations et traitements ;
- la base de données : stockage structuré et cohérent ;
- l’API : contrat de communication entre frontend et backend.

L’API sera le point d’accès central pour le site web et une future application Android.

## 7.2 Stack technique cible

Architecture cible proposée :

| Couche | Technologie |
|---|---|
| Backend | Python avec Django |
| API | Django REST Framework |
| Base de données | PostgreSQL |
| Frontend existant | HTML, CSS et JavaScript, conservés et adaptés autant que possible |
| Authentification Google | Google Identity Services / OpenID Connect |
| PWA | Manifest et Service Worker adaptés au frontend retenu |
| Recherche approximative | PostgreSQL avec `pg_trgm`, si pertinent |
| Géolocalisation et distances | PostGIS, si retenu après vérification |
| Cartographie | Leaflet et OpenStreetMap |
| Itinéraire | Lien externe Google Maps |
| Code source | GitHub |

Le prototype actuel ne doit pas être migré vers React ou TypeScript simplement par préférence personnelle. Si l’audit démontre que le frontend existant est exploitable, le conserver. Toute proposition de remplacement doit être justifiée par des contraintes techniques concrètes et soumise au propriétaire avant exécution.

Le choix final d’hébergement doit être documenté. Ne pas supposer que les services gratuits seront adaptés à une production utilisée par de vraies pharmacies.

## 7.3 API centrale

Créer une API versionnée, documentée et cohérente.

Exemples de familles d’API à définir :

- `/api/v1/auth/`
- `/api/v1/pharmacies/`
- `/api/v1/medicaments/`
- `/api/v1/search/`
- `/api/v1/stocks/`
- `/api/v1/subscriptions/`
- `/api/v1/payments/`
- `/api/v1/admin/`

Ces chemins sont indicatifs. OpenCode doit définir les routes réelles selon les conventions retenues et les documenter.

Les réponses doivent avoir un format cohérent, des codes HTTP appropriés et des messages d’erreur compréhensibles.

## 7.4 Modèle de données initial

Le schéma exact doit être produit après analyse métier. Les entités principales envisagées sont :

### `pharmacies`
- identifiant ;
- nom ;
- type ;
- adresse ;
- quartier ou commune ;
- latitude et longitude facultatives ;
- téléphone ;
- WhatsApp ;
- horaires ;
- informations de garde ;
- autorisation et références de vérification ;
- statut ;
- dates de création et de mise à jour.

### `users`
- identifiant ;
- nom ;
- email ;
- identifiant externe Google, si applicable ;
- statut ;
- dates de création et de mise à jour.

### `pharmacy_memberships`
- utilisateur ;
- pharmacie ;
- rôle ;
- statut de l’association ;
- date d’invitation et de validation.

### `medicines`
- nom générique ;
- nom commercial ;
- forme ;
- dosage ;
- statut « sur ordonnance » ;
- statut actif.

### `medicine_synonyms`
- médicament lié ;
- variante ou synonyme ;
- langue ;
- source ou statut de validation, si nécessaire.

### `stocks`
- pharmacie ;
- médicament ;
- disponibilité ;
- prix facultatif ;
- date de dernière confirmation ;
- utilisateur ayant confirmé ;
- dates de création et de mise à jour.

### `subscriptions`
- pharmacie ;
- formule ;
- date de début ;
- date de fin ;
- statut ;
- période de grâce éventuelle.

### `payments`
- abonnement ;
- montant en BIF ;
- méthode ;
- référence ;
- reçu ;
- statut ;
- validateur ;
- date de validation.

### `search_logs`
- terme ou identifiant de médicament recherché ;
- nombre de résultats ;
- date ;
- données anonymisées ou agrégées.

Ne pas enregistrer l’identité ou la position précise d’un patient dans les journaux de recherche sans nécessité et base légitime clairement définie.

## 7.5 Isolation multi-pharmacies

C’est une exigence critique.

Toutes les opérations privées doivent être filtrées et autorisées côté serveur en fonction de l’appartenance de l’utilisateur à la pharmacie concernée.

Ne jamais se fier à un `pharmacy_id` transmis par le navigateur sans vérifier les droits de l’utilisateur.

Prévoir des tests automatisés prouvant qu’un utilisateur de la pharmacie A ne peut ni lire, ni modifier, ni supprimer les données privées de la pharmacie B, même en modifiant manuellement une URL ou un identifiant d’API.

Les endpoints publics ne doivent exposer que les champs explicitement autorisés.

---

# 8. Interface et expérience utilisateur

## 8.1 Principes de conception

L’interface doit être :

- claire en plein jour ;
- rapide sur un téléphone modeste ;
- utilisable avec une connexion lente ;
- compréhensible sans formation ;
- cohérente entre les pages ;
- accessible au clavier ;
- lisible avec un contraste suffisant.

Conserver l’identité visuelle du prototype existant lorsque celle-ci est exploitable.

## 8.2 Direction graphique proposée

| Élément | Proposition initiale |
|---|---|
| Vert principal | `#0B6B4F` |
| Texte | `#14201C` |
| Fond | `#F7F9F8` et blanc |
| Ambre | `#8F5500` à confirmer |
| Rupture | `#B3261E` |
| Police | Source Sans 3, hébergée localement |
| Boutons | Coins de 8 px, hauteur minimale de 44 px |
| Icônes | SVG simples accompagnées d’un libellé |

Les couleurs ne doivent jamais être le seul moyen de communiquer un statut. Afficher également le texte « Disponible », « Rupture », « À confirmer », etc.

Éviter :

- faux avis ;
- statistiques inventées ;
- textes vagues ;
- animations excessives ;
- dégradés décoratifs sans fonction ;
- emojis utilisés à la place d’icônes fonctionnelles ;
- boutons difficiles à toucher ;
- images génériques trompeuses.

## 8.3 Écrans attendus

| Écran | Contenu principal | Action principale |
|---|---|---|
| Accueil public | Titre, recherche, langue | Chercher |
| Résultats | Pharmacies, médicaments trouvés, fraîcheur, distance | Voir la pharmacie |
| Profil pharmacie | Coordonnées, horaires, contacts, informations de stock | Appeler |
| Connexion | Google et méthode alternative retenue | Se connecter |
| Inscription pharmacie | Formulaire et justificatifs requis | Soumettre |
| Tableau de bord pharmacie | Résumé du stock et abonnement | Gérer |
| Gestion du stock | Recherche, disponibilité, import | Confirmer le stock |
| Abonnement | Formule, échéance, paiements, reçus | Payer / soumettre une référence |
| Administration | Demandes, pharmacies, paiements, catalogue | Vérifier / valider |

Les écrans existants doivent être cartographiés vers cette liste. Ne créer une nouvelle page que si aucune page existante ne peut être adaptée raisonnablement.

---

# 9. Application web progressive (PWA)

La plateforme doit être installable sur téléphone et ordinateur.

Prévoir :

- fichier manifest valide ;
- icônes adaptées ;
- nom et couleurs de l’application ;
- service worker ;
- instructions d’installation Android ;
- instructions d’installation iPhone ;
- comportement responsive ;
- stratégie de cache maîtrisée.

Le mode hors connexion doit rester prudent.

**Ne jamais afficher comme actuel un stock ancien ou non synchronisé.** Les données sensibles de l’espace pharmacie ne doivent pas être mises en cache de façon exposée sur un appareil partagé.

Si certaines fonctions hors ligne sont ajoutées, documenter :

- les données stockées localement ;
- leur durée de conservation ;
- la protection de l’appareil ;
- la synchronisation ;
- les conflits entre modifications ;
- le comportement en cas d’échec de synchronisation.

Ne pas implémenter une synchronisation complexe avant d’avoir défini les besoins réels.

---

# 10. Multilingue

Langues prévues pour la première version :

- français ;
- anglais.

Le français est la langue par défaut. Proposer la langue du navigateur ou du téléphone lors de la première visite, sans imposer ce choix.

Un sélecteur de langue doit rester facilement accessible.

Aucun texte d’interface ne doit être dispersé en dur dans le code. Centraliser les traductions, par exemple dans des fichiers `fr.json` et `en.json` ou un mécanisme équivalent.

Prévoir :

- traduction des pages publiques ;
- traduction des espaces pharmacie et administration ;
- traduction des messages d’erreur ;
- traduction des pages légales ;
- formatage adapté des dates et montants.

Les noms des médicaments ne doivent pas être traduits comme des mots ordinaires. Ils doivent être reliés à des synonymes ou variantes de recherche.

Le kirundi et le swahili sont des évolutions futures, à prévoir dans la structure sans les rendre obligatoires dans la première version.

---

# 11. Sécurité, confidentialité et conformité

## 11.1 Principes de sécurité

Appliquer les bonnes pratiques OWASP et les mécanismes de sécurité de Django.

Exigences minimales :

- HTTPS en production ;
- validation des données côté serveur ;
- protection CSRF adaptée au mécanisme de session ;
- contrôle strict des permissions ;
- protection contre les injections ;
- échappement des contenus affichés ;
- limitation des tentatives de connexion ;
- limitation des requêtes sensibles ;
- CORS restreint aux origines autorisées ;
- secrets stockés dans des variables d’environnement ou un gestionnaire de secrets ;
- aucun secret dans Git ;
- journalisation des actions sensibles ;
- sauvegardes régulières ;
- procédure de restauration testée ;
- mises à jour maîtrisées des dépendances ;
- absence de données sensibles dans les logs.

## 11.2 Protection des données

Collecter uniquement les données nécessaires au fonctionnement du service.

Pour les patients :

- ne pas imposer de création de compte pour la recherche ;
- ne demander la position qu’avec consentement ;
- ne pas conserver la position précise sans nécessité ;
- anonymiser ou agréger les recherches lorsque cela suffit.

Pour les pharmacies :

- protéger les coordonnées privées et les justificatifs ;
- limiter l’accès aux personnes autorisées ;
- tracer les consultations et modifications sensibles lorsque nécessaire.

Définir une politique de conservation et de suppression des données.

## 11.3 Vérifications réglementaires

Avant le lancement, les porteurs du projet doivent vérifier auprès des autorités et professionnels compétents :

- les obligations liées à l’ABREMA ;
- les conditions de publication des disponibilités et des prix ;
- les justificatifs nécessaires pour vérifier une pharmacie ;
- les obligations d’enregistrement de l’activité ;
- les obligations fiscales applicables, notamment auprès de l’OBR ;
- les règles burundaises applicables aux données personnelles.

OpenCode ne doit pas inventer une conformité juridique. Les points non vérifiés doivent être signalés comme tels et les pages légales doivent être validées par une personne compétente.

## 11.4 Pages légales

Prévoir au minimum :

- politique de confidentialité ;
- conditions d’utilisation ;
- politique de cookies ;
- gestion du consentement pour les cookies non indispensables ;
- politique de remboursement ;
- coordonnées de contact.

Les textes doivent être disponibles en français et en anglais.

---

# 12. Administration et traçabilité

Le tableau de bord administratif doit offrir une vue claire des opérations.

Prévoir des listes filtrables et paginées pour :

- demandes de pharmacies ;
- pharmacies validées, suspendues ou refusées ;
- paiements à vérifier ;
- abonnements actifs ou expirés ;
- catalogue de médicaments ;
- recherches anonymisées sans résultat.

Pour les actions importantes, conserver :

- utilisateur ayant agi ;
- action ;
- objet concerné ;
- date et heure ;
- résultat ;
- motif, si nécessaire.

Les journaux d’audit ne doivent pas être modifiables par les utilisateurs ordinaires.

---

# 13. Tests et critères d’acceptation

Aucune fonctionnalité ne doit être considérée comme terminée uniquement parce que l’écran s’affiche.

## 13.1 Tests fonctionnels

Vérifier au minimum :

- recherche d’un médicament ;
- recherche de plusieurs médicaments ;
- prise en compte du dosage et de la forme ;
- recherche par nom de pharmacie ;
- affichage de résultats sans stock ;
- affichage de la fraîcheur ;
- retrait des disponibilités trop anciennes ;
- affichage des contacts ;
- liens téléphone, WhatsApp et itinéraire ;
- mise à jour du stock ;
- confirmation globale ;
- import CSV et Excel ;
- gestion d’un import invalide ;
- inscription et validation d’une pharmacie ;
- expiration et réactivation d’un abonnement ;
- enregistrement manuel d’un paiement ;
- génération d’un reçu unique.

## 13.2 Tests de sécurité

Tester notamment :

- accès d’une pharmacie à ses propres données ;
- impossibilité d’accéder aux données d’une autre pharmacie ;
- impossibilité pour un utilisateur ordinaire de devenir administrateur ;
- accès refusé aux endpoints sans authentification lorsque nécessaire ;
- vérification des jetons Google côté serveur ;
- protection des endpoints de paiement ;
- protection contre les imports malveillants ;
- absence de secrets dans le dépôt et les réponses API.

## 13.3 Tests techniques

Prévoir :

- tests unitaires ;
- tests d’intégration ;
- tests API ;
- tests de migrations ;
- tests responsive ;
- tests sur téléphones Android et iPhone ;
- tests sur connexions lentes ;
- tests de sauvegarde et restauration ;
- tests de performance sur les recherches principales.

## 13.4 Critères de validation de la première version

La première version pourra être proposée à un pilote lorsque :

1. un visiteur peut rechercher un ou plusieurs médicaments sans compte ;
2. les résultats ne présentent que les pharmacies autorisées à être publiques ;
3. la fraîcheur des stocks est visible et respectée ;
4. une pharmacie validée peut gérer son profil et ses disponibilités ;
5. une pharmacie ne peut accéder aux données privées d’aucune autre ;
6. l’administrateur peut vérifier les pharmacies et les paiements ;
7. les reçus et abonnements sont traçables ;
8. l’application est utilisable sur téléphone ;
9. les parcours essentiels sont testés ;
10. aucune erreur bloquante connue ne subsiste.

---

# 14. Déploiement et exploitation

Séparer au minimum trois environnements :

- développement local ;
- préproduction / staging ;
- production.

Prévoir :

- configuration par variables d’environnement ;
- base PostgreSQL ;
- migrations versionnées ;
- stockage sécurisé des fichiers justificatifs ;
- service de fichiers statiques ;
- HTTPS ;
- sauvegardes automatisées ;
- surveillance des erreurs ;
- journaux applicatifs ;
- procédure de restauration ;
- procédure de mise à jour et de retour arrière.

Docker peut être envisagé si cela simplifie réellement le développement et le déploiement, mais ne doit pas être ajouté sans expliquer son intérêt.

Ne jamais lancer une migration destructive en production sans sauvegarde vérifiée, plan de retour arrière et autorisation explicite.

Les offres gratuites et tarifs d’hébergement mentionnés dans le document initial sont des estimations à vérifier au moment du choix. Ne pas bâtir la disponibilité du service sur une offre gratuite sans examiner ses limites et ses conditions.

---

# 15. Plan de réalisation proposé

Le calendrier initial est une hypothèse, pas une promesse. L’ordre des travaux doit être ajusté après l’audit du prototype.

| Phase | Travail | Résultat attendu |
|---|---|---|
| 0. Audit | Inventaire du dépôt et analyse page par page | Rapport d’audit et matrice de réutilisation |
| 1. Conception | Modèle de données, rôles, parcours, API | Architecture documentée |
| 2. Fondations | Projet Django, PostgreSQL, configuration, migrations | Backend exécutable et testé |
| 3. Comptes | Authentification et associations pharmacie/utilisateur | Connexion sécurisée |
| 4. Pharmacies | Inscription, validation et profils | Cycle de vie d’une pharmacie |
| 5. Catalogue et stock | Médicaments, synonymes, disponibilités, import | Gestion de stock opérationnelle |
| 6. Recherche | Recherche simple et multi-médicaments, classement | Parcours public fonctionnel |
| 7. Abonnements | Formules, paiements manuels, reçus | Gestion financière traçable |
| 8. Administration | Vérifications, catalogue, paiements, audit | Espace d’administration |
| 9. PWA et langues | Installation, responsive, français et anglais | Expérience mobile complète |
| 10. Qualité | Tests, sécurité, performance, corrections | Version pilote |
| 11. Pilote | Déploiement limité et retours terrain | Décision de lancement |

Le document initial suggère de visiter 10 pharmacies avant de s’engager pleinement, avec comme indicateurs de validation :

- au moins 6 pharmacies sur 10 acceptant de mettre à jour leur stock quotidiennement ;
- au moins 3 pharmacies se déclarant prêtes à payer.

Pour le passage du pilote au lancement payant, les objectifs proposés sont :

- 8 pharmacies pilotes sur 10 actives chaque semaine ;
- 6 recherches sur 10 obtenant au moins un résultat ;
- au moins 3 abonnements promis.

Ces indicateurs sont des objectifs de validation commerciale, à confirmer par les porteurs du projet.

---

# 16. Risques principaux et réponses

| Risque | Réponse prévue |
|---|---|
| Stocks non actualisés | Confirmation simple, rappels et retrait automatique des stocks anciens |
| Pharmacies réticentes à payer | Entretiens terrain et validation du prix avant lancement |
| Refus d’afficher les prix | Prix facultatif |
| Pénurie générale | Message honnête, aucun résultat inventé |
| Automédication | Mention « Sur ordonnance », aucun conseil médical |
| Pharmacie non autorisée | Vérification avant publication |
| Connexion faible | Pages légères, chargement de carte à la demande |
| Paiement non reçu ou contesté | Vérification manuelle et historique des validations |
| Fuite entre pharmacies | Autorisations côté serveur et tests multi-tenant |
| Dépendance à un service gratuit | Étude des limites, sauvegarde et stratégie de migration |

---

# 17. Questions à faire valider par les propriétaires du projet

OpenCode doit conserver une liste des décisions métier qui ne peuvent pas être déduites du code ou de ce document.

Ne pas inventer les réponses. Présenter les questions au propriétaire au moment approprié, sans bloquer les travaux indépendants.

1. Le service vise-t-il d’abord Bujumbura ou tout le Burundi dès le lancement ?
2. Les hôpitaux disposant d’une pharmacie peuvent-ils s’inscrire au même titre que les pharmacies indépendantes ?
3. Quels documents précis doivent être demandés pour vérifier un établissement ?
4. Qui, dans l’équipe du projet, aura le droit de valider une pharmacie ?
5. Les pharmacies pourront-elles gérer plusieurs utilisateurs et plusieurs points de vente ?
6. Le prix doit-il être affiché pour chaque médicament ou rester facultatif ?
7. Les horaires de garde doivent-ils être saisis manuellement ou suivre un calendrier spécifique ?
8. Les seuils de fraîcheur de 2 jours, 7 jours et la période de grâce de 7 jours sont-ils confirmés ?
9. Les tarifs proposés (pilote gratuit 2 mois, mensuel et annuel) sont-ils retenus ?
10. Quelles méthodes de paiement seront réellement disponibles au lancement ?
11. La connexion Google sera-t-elle obligatoire ou une option parmi plusieurs ?
12. Quelles données doivent être visibles publiquement sur le profil d’une pharmacie ?
13. Quel hébergeur et quel budget mensuel sont acceptables ?
14. Qui sera responsable du support des pharmacies et du traitement des remboursements ?

---

# 18. Instructions opérationnelles finales à OpenCode

Tu dois travailler comme un ingénieur logiciel chargé de faire évoluer un produit existant, et non comme un générateur qui remplace tout le projet.

## Étape A — Comprendre

- Vérifier l’accès au dépôt.
- Examiner tous les fichiers pertinents.
- Exécuter le prototype si possible.
- Décrire précisément son fonctionnement réel.
- Identifier les pages et composants réutilisables.
- Signaler les fonctionnalités fictives ou incomplètes.

**Ne commence pas par coder le backend avant d’avoir compris les parcours et les pages existants.**

## Étape B — Proposer

Produire les documents suivants :

1. `AUDIT_EXISTANT.md` : inventaire technique et fonctionnel du prototype.
2. `MAPPING_FONCTIONNALITES.md` : correspondance entre pages existantes et exigences.
3. `ARCHITECTURE_TECHNIQUE.md` : architecture cible, choix et justification.
4. `MODELE_DONNEES.md` : entités, relations, contraintes et règles d’isolation.
5. `PLAN_IMPLEMENTATION.md` : lots de travail ordonnés et critères de validation.
6. `QUESTIONS_A_VALIDER.md` : décisions métier encore ouvertes.

Présenter les décisions structurelles importantes au propriétaire avant les changements irréversibles.

## Étape C — Construire progressivement

- Préserver le frontend existant chaque fois que raisonnable.
- Connecter les pages au backend via l’API.
- Centraliser les règles métier dans le backend.
- Ne jamais mettre les règles d’autorisation uniquement dans le JavaScript.
- Écrire les migrations et tests avec le code.
- Documenter les variables d’environnement.
- Ne pas commiter de secrets.
- Garder une trace des changements.

## Étape D — Vérifier

Après chaque lot :

- exécuter les tests ;
- vérifier les parcours concernés ;
- vérifier les permissions ;
- vérifier l’absence de régression sur les pages existantes ;
- mettre à jour la documentation ;
- fournir un résumé des fichiers créés ou modifiés ;
- signaler les problèmes non résolus.

## Étape E — Rendre compte

À la fin de chaque phase, fournir :

- ce qui a été analysé ;
- ce qui a été conservé ;
- ce qui a été modifié ;
- ce qui a été créé ;
- les tests exécutés et leurs résultats ;
- les risques et blocages ;
- les décisions attendues du propriétaire ;
- la prochaine étape recommandée.

**Ne déclare jamais une fonctionnalité terminée si elle n’a pas été testée de bout en bout. Ne masque pas les erreurs. Ne simule pas une intégration externe en la présentant comme réelle.**

---

# 19. Définition du produit attendu

Le résultat attendu est une plateforme SaaS de recherche de médicaments et de gestion des disponibilités des pharmacies, adaptée au contexte burundais, avec :

- un accès public simple pour les patients ;
- des profils de pharmacies vérifiées ;
- une gestion de stock facile à actualiser ;
- une recherche multi-médicaments fiable ;
- une information explicite sur la fraîcheur des stocks ;
- des abonnements et paiements contrôlés ;
- une administration traçable ;
- une séparation stricte des données entre pharmacies ;
- une interface mobile, installable et multilingue ;
- une architecture backend/API évolutive ;
- la réutilisation maximale du prototype HTML, CSS et JavaScript déjà développé.

La priorité absolue est la **fiabilité de l’information**, la **simplicité d’utilisation** et la **sécurité des données**. Une interface séduisante ne doit jamais masquer des données fictives, des disponibilités périmées ou des opérations non sécurisées.
