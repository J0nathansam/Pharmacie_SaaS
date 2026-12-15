# Connexion Google — mode d'emploi

La plateforme n'utilise **que** Google pour identifier les pharmaciens et l'administrateur. Aucun mot de passe utilisateur n'est stocké.

## État actuel (important)

| Élément | État |
|---|---|
| Bibliothèque `google-auth` (vérification côté serveur) | ✅ installée |
| Vérification des claims (`iss`, `aud`, `exp`, signature, `email_verified`) | ✅ implémentée dans `apps/accounts/services.py` |
| Script Google Identity Services chargé dans la page | ✅ ajouté dans `base.html` (si `GOOGLE_CLIENT_ID` renseigné) |
| Message clair si non configuré | ✅ dans `espace.js` |
| **`GOOGLE_CLIENT_ID` réel** | ❌ **à fournir par toi** (étape 1 ci-dessous) |

---

## Étape 1 — Créer le client Google (à faire une seule fois)

1. Va sur https://console.cloud.google.com/ et connecte-toi avec ton compte Google.
2. Crée un projet (ex. `Pharmacie_SaaS`).
3. **API et services** → active **Google Identity Services** (ou « Google Sign-In » / API Google+ selon l'interface).
4. **Écran de consentement OAuth** :
   - Type : **Externe** (utilisateurs hors de ton organisation).
   - Nom de l'application : `Médicaments à Bujumbura`.
   - Ajoute les portées : `openid`, `email`, `profile`.
   - Domaines autorisés : ton domaine de production (en dev, `localhost` est accepté par Google).
   - **Publie** l'application (mode « Test » = seuls les comptes ajoutés comme testeurs peuvent se connecter — pratique pour le pilote).
5. **Identifiants** → **Créer un identifiant** → **ID client OAuth** :
   - Type d'application : **Application Web**.
   - **Origines JavaScript autorisées** :
     - `http://localhost:8000` (développement)
     - `https://ton-domaine.fr` (production)
   - **URI de redirection autorisés** : `http://localhost:8000/espace-pharmacie/` (et l'URL de prod équivalente).
   - Copie le **Client ID** (ressemble à `123456789-abcdef.apps.googleusercontent.com`).
   - Copie aussi le **Client secret** (serveur uniquement).

---

## Étape 2 — Configurer le projet

### En développement

Crée `backend/.env` (non commité, déjà ignoré par Git) :

```env
GOOGLE_CLIENT_ID=123456789-abcdef.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=ton-secret-ici
```

Puis **redémarre le serveur** :

```bash
cd backend
.venv/bin/python manage.py runserver 127.0.0.1:8000 --noreload
```

Le bouton Google apparaîtra sur `/espace-pharmacie/`.

### En production

Renseigne les deux variables dans l'environnement de l'hébergeur (jamais dans Git).
`settings/prod.py` impose `DEBUG=False`, HTTPS, cookies `Secure`.

---

## Étape 3 — Créer les comptes

Un compte n'existe qu'après une première connexion Google, sauf si tu le crées à l'avance :

### Pharmacien

```
POST /api/v1/auth/register/pharmacy/
{
  "email": "pharmacien@pharmacie.bi",
  "google_sub": "<le sub du compte Google>",
  "full_name": "Jean Dupont",
  "pharmacy_name": "Pharmacie Jean",
  "license_number": "LIC-123"
}
```

Le `sub` est l'identifiant stable de ton compte Google. Tu peux le récupérer après une première connexion via `GET /api/v1/auth/me/`.

### Administrateur

En développement seulement :

```
POST /api/v1/auth/admin/create/
{ "email": "admin@pharmacie.bi", "google_sub": "<ton sub Google>", "is_staff": true }
```

En production, promeus un compte existant via le shell Django :

```bash
.venv/bin/python manage.py shell -c \
"from apps.accounts.models import User; u=User.objects.get(email='admin@pharmacie.bi'); u.is_staff=True; u.is_superuser=True; u.save()"
```

---

## Étape 4 — Vérifier que ça marche

1. Ouvre `http://localhost:8000/espace-pharmacie/`.
2. Le bouton **« Se connecter avec Google »** doit apparaître.
3. Connecte-toi avec un compte autorisé dans l'écran de consentement.
4. Le backend reçoit l'`id_token`, le vérifie, crée/reprend le compte et ouvre une session.
5. `GET /api/v1/auth/me/` doit renvoyer ton email **et ta pharmacie active**.

Si le message « Connexion Google non configurée (GOOGLE_CLIENT_ID manquant) » apparaît, c'est que la variable d'environnement n'est pas lue : vérifie `backend/.env` et redémarre le serveur.

---

## Sécurité

- Le `GOOGLE_CLIENT_SECRET` ne doit **jamais** apparaître dans le frontend ni dans Git.
- Le backend vérifie la signature, l'émetteur, le destinataire (`aud = CLIENT_ID`), l'expiration et le nonce.
- Aucun mot de passe utilisateur n'est stocké.
- La session utilise un cookie `HttpOnly` ; le JS ne peut pas lire le `sessionid`.
