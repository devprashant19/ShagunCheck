const CACHE = "shagun-v4";
const ASSETS = [
  "./",
  "./index.html",
  "./logo.svg",
  "./favicon.svg",
  "./illustrations/hero-family-shield.webp",
  "./illustrations/scam-traps-visual.webp",
  "./illustrations/aws-vault-recovery.webp",
  "./accuracy.html",
  "./results.json",
  "./trends.html",
  "./manifest.webmanifest"
];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(ASSETS)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(
    caches.keys().then(keys =>
      Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", e => {
  if (e.request.method !== "GET") return;
  const u = new URL(e.request.url);
  if (u.origin !== self.location.origin) return;
  e.respondWith(
    caches.match(e.request).then(cached =>
      cached ||
      fetch(e.request).then(resp => {
        if (resp && resp.ok) {
          const copy = resp.clone();
          caches.open(CACHE).then(c => c.put(e.request, copy));
        }
        return resp;
      }).catch(() => caches.match("./index.html"))
    )
  );
});
