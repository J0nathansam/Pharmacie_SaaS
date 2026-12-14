/* Service worker prudent : jamais de cache de données API ni de données sensibles. */
const CACHE = "pharmacie-static-v1";
const ASSETS = ["/static/pwa/icon.svg", "/static/pwa/icon-maskable.svg", "/static/pwa/manifest.json"];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(ASSETS)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  // Réseau uniquement pour l'API : aucune réponse n'est mise en cache.
  if (url.pathname.startsWith("/api/")) {
    event.respondWith(fetch(event.request));
    return;
  }
  // Cache-first uniquement pour les assets statiques versionnés.
  if (event.request.method === "GET" && url.pathname.startsWith("/static/")) {
    event.respondWith(
      caches.match(event.request).then((cached) => cached || fetch(event.request).then((response) => {
        const copy = response.clone();
        caches.open(CACHE).then((cache) => cache.put(event.request, copy));
        return response;
      }))
    );
  }
});
