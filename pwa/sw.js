/* Service worker PWA : assets statiques en cache (rapide), API/HTML toujours réseau.
   - Aucune donnée patient, session, ordonnance, stock ou tarif n'est mis en cache.
   - Stale-while-revalidate sur CSS/JS/icônes : affichage immédiat + mise à jour en fond.
   - Version du cache à incrémenter lors d'un changement de nom de fichier statique. */
const ASSETS_CACHE = "pharmacie-assets-v3";
// Assets immuables / peu changeants : cache immédiat.
const ASSETS = [
  "/static/icon.svg", "/static/icon-maskable.svg", "/static/manifest.json",
  "/static/css/espace.css", "/static/css/interface.css", "/static/css/legales.css",
  "/static/css/inscription.css",
];
// JS : réseau en priorité (toujours la dernière version après déploiement),
// cache uniquement en secours hors ligne.
const SCRIPTS = [
  "/static/js/api.js", "/static/js/espace.js", "/static/js/admin.js",
  "/static/js/interface.js", "/static/js/legales.js",
];
const ALL = [...ASSETS, ...SCRIPTS];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(ASSETS_CACHE)
      .then((cache) => cache.addAll(ALL).catch(() => {}))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== ASSETS_CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;
  // Jamais de cache sur HTML, i18n ni API : données fraîches et aucune session/ordonnance stockée.
  if (ASSETS.includes(url.pathname)) {
    event.respondWith(
      caches.match(request).then((cached) => {
        const network = fetch(request).then((resp) => {
          if (resp && resp.ok) {
            caches.open(ASSETS_CACHE).then((c) => c.put(request, resp.clone()));
          }
          return resp;
        }).catch(() => cached);
        return cached || network;
      })
    );
    return;
  }
  if (SCRIPTS.includes(url.pathname)) {
    event.respondWith(
      fetch(request).then((resp) => {
        if (resp && resp.ok) caches.open(ASSETS_CACHE).then((c) => c.put(request, resp.clone()));
        return resp;
      }).catch(() => caches.match(request))
    );
  }
});
