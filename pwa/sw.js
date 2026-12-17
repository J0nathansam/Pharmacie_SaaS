/* Service worker prudent : AUCUN cache du HTML, du JS, du CSS ni de l'API.
   Seules les icônes PWA sont mises en cache (assets immuables). */
const CACHE = "pharmacie-icons-v2";
const ICONS = ["/static/icon.svg", "/static/icon-maskable.svg"];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE).then((cache) => cache.addAll(ICONS)).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  // Réseau systématique pour TOUT sauf les icônes : jamais de page ou de JS périmé.
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  if (ICONS.includes(url.pathname)) {
    event.respondWith(caches.match(request).then((c) => c || fetch(request)));
    return;
  }
  // Tout le reste (HTML, CSS, JS, i18n, API) : réseau direct, zéro cache.
  event.respondWith(fetch(request));
});
