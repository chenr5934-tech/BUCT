// 诗境 — Service Worker (离线缓存)
const CACHE = "shijing-v1";
const ASSETS = ["/", "/style.css", "/script.js", "/manifest.json"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(ASSETS)));
});

self.addEventListener("fetch", (e) => {
  e.respondWith(
    caches.match(e.request).then((r) => r || fetch(e.request))
  );
});
