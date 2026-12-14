# Contrat d'API — Frontend ↔ Backend (lot 6)

Préfixe : `/api/v1/`. Enveloppe uniforme : `{"success": bool, "data": ..., "error": ..., "meta": {...}}`.

## Attention : deux formes d'`error`
- Les vues métier renvoient `error = {"code": "...", "message": "..."}`.
- Le gestionnaire d'exceptions DRF et les 404 renvoient `error = "chaîne"`.
- Normalisation JS : `typeof e === "string" ? e : (e && e.message) || ""`.

## Routes utilisées par le frontend

| Action | Appel | Remarques |
|---|---|---|
| Auto-complétion | `GET /catalog/medicines/` | `{id, name, form, dosage, prescription_only}` |
| Recherche médicaments | `GET /search/?medicaments=a,b` | `data.results[]`, `count`, `ambiguous[]` |
| Recherche pharmacie | `GET /search/?pharmacie=nom` | `data.results[]` **plat** `{id,name,address,phone,whatsapp}` |
| Connexion | `POST /auth/google/` `{id_token}` | Google Identity Services ; aucun mot de passe |
| État session | `GET /auth/me/` | `{..., pharmacy}` ; `pharmacy: null` si aucun membership |
| Déconnexion | `POST /auth/logout/` | session |
| Stock | `GET/POST /pharmacies/me/stocks/` | `pharmacy_id` ignoré côté serveur |
| Modifier stock | `PATCH /pharmacies/me/stocks/{id}/` | `available`, `price_bif` |
| Confirmation globale | `POST /pharmacies/me/stocks/confirm-all/` | `{count, confirmed_at}` |
| Import | `POST /pharmacies/me/stocks/import/preview/` (multipart `file`) puis `.../import/apply/` `{preview}` | aperçu non modifié (checksum) ; `;` comme séparateur |
| Profil | `PATCH /pharmacies/me/` | `id/status/license_number` ignorés |
| Abonnement | `GET /subscriptions/me/` | `{}` ou `{plan, ends_at, grace_days, status}` |
| Paiements | `GET/POST /payments/` | `{amount_bif, method, reference}` ; pas de secret |
| Récupération | `POST /auth/recover/` `{email}` | toujours **202**, réponse identique |

## Champs de résultat de recherche
`{id, name, address, found, total, freshness:"ok"|"check", f:bool, d:float, g:bool, h:[open|null, close|null], t:phone, s:{"<medicine_id>":[bool, price?]}}`
- `d = 999.0` → distance inconnue, afficher « — », **jamais** « 999 km ». Tri déjà fait côté serveur.
- `ambiguous` → termes non résolus : afficher le message « médicament non reconnu » sans les compter comme trouvés.
- `price` uniquement si `show_prices=true` côté pharmacie.

## Sécurité / coordination
- Session `HttpOnly` : le JS ne lit pas `sessionid` ; utiliser `credentials:"same-origin"`.
- CSRF : envoyer le cookie `csrftoken` dans l'en-tête `X-CSRFToken` sur POST/PATCH.
- CORS : origines explicites uniquement (jamais `*`).
- Aucune donnée sensible en `localStorage` ni dans le cache du service worker.
- Définir `window.GOOGLE_CLIENT_ID` avant le script Google.
- `python manage.py collectstatic` avant déploiement ; `manage.py migrate` sur la prod.
