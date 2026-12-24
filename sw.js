// Offline cache for the Jhorle website. The version changes on every build.
const CACHE = "jhorle-site-202612241458";
const FILES = ["./", "./index.html", "./manifest.webmanifest", "./icon.svg", "./icon-192.png", "./icon-512.png", "./icon-180.png", "./icon-maskable-512.png"];
self.addEventListener("install", e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES))); });
self.addEventListener("activate", e => e.waitUntil(
  caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches["delete"](k)))).then(() => self.clients.claim())
));
// Pages: network first (skipping the browser's HTTP cache) so updates arrive right away, cache when offline. Other files: cache first, and fonts get cached as they load.
self.addEventListener("fetch", e => {
  if (e.request.method !== "GET") return;
  if (e.request.mode === "navigate") {
    // Wait up to 4 seconds for the network (slow mobile data), then fall back to the saved copy.
    const net = fetch(e.request.url, { cache: "no-cache" }).then(r => { if (r.ok) { const c = r.clone(); caches.open(CACHE).then(x => x.put("./", c)); } return r; });
    const slow = new Promise(res => setTimeout(res, 4000)).then(() => caches.match("./")).then(r => r || net);
    e.respondWith(Promise.race([net.catch(() => caches.match("./")), slow]));
    return;
  }
  e.respondWith(caches.match(e.request).then(r => r || fetch(e.request).then(res => {
    if (res.ok && (/fonts\.(googleapis|gstatic)\.com/.test(e.request.url) || /\/media\/[^/]+\.(webp|webm|svg|js)$/.test(e.request.url))) { const c = res.clone(); caches.open(CACHE).then(x => x.put(e.request, c)); }
    return res;
  })));
});
