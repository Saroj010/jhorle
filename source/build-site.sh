#!/bin/sh
# Builds the public, installable website copy of Jhorle into ./site from index.html.
# Run from /mnt/project-files/magar-app:  sh build-site.sh
set -e
cd "$(dirname "$0")"
mkdir -p site
HEAD='<!doctype html><html lang="en" class="site"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="description" content="Speak Magar. Keep it alive. Free Magar Dhut and Kham lessons, grammar, alphabet, translator and practice games."><link rel="apple-touch-icon" href="icon-180.png"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="color-scheme" content="light dark"><meta name="darkreader-lock"><meta name="apple-mobile-web-app-title" content="Jhorle"><meta property="og:type" content="website"><meta property="og:site_name" content="Jhorle"><meta property="og:title" content="Jhorle: Learn Magar"><meta property="og:description" content="Speak Magar. Keep it alive. Free lessons, the Magar Akkha alphabet, a translator and practice games."><meta property="og:url" content="https://saroj010.github.io/jhorle/"><meta property="og:image" content="https://saroj010.github.io/jhorle/og.jpg"><meta name="twitter:card" content="summary_large_image"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="icon" href="icon.svg" type="image/svg+xml">'
{ echo "$HEAD"; sed -n '1,/<\/style>/p' index.html; echo '</head><body>'; sed -n '/<\/style>/,$p' index.html | tail -n +2; echo '</body></html>'; } \
  | sed 's/^const PUBLIC=false;/const PUBLIC=true;/' | sed 's/^@media (min-width:720px),(min-width:430px) and (pointer:fine){$/@media (min-width:100000px){/' | sed "s/^const APPV=\"dev\";/const APPV=\"$(date +%Y.%m.%d-%H%M)\";/" > site/index.html
grep -q '^const PUBLIC=true;' site/index.html
cp icon.svg site/icon.svg
cp og.jpg site/og.jpg
# characters, scenes and animations (made by the person; optimised copies)
rm -rf site/media && cp -r media site/media
cat > site/manifest.webmanifest <<'EOF'
{"id":"./","name":"Jhorle: Learn Magar","short_name":"Jhorle","description":"Speak Magar. Keep it alive. Free Magar lessons.","start_url":"./","scope":"./","display":"standalone","orientation":"portrait","background_color":"#f6f4ef","theme_color":"#0a7a4f",
 "icons":[{"src":"icon-192.png","sizes":"192x192","type":"image/png"},{"src":"icon-512.png","sizes":"512x512","type":"image/png"},{"src":"icon-maskable-512.png","sizes":"512x512","type":"image/png","purpose":"maskable"},{"src":"icon.svg","sizes":"any","type":"image/svg+xml"}]}
EOF
V=$(date +%Y%m%d%H%M)
cat > site/sw.js <<EOF
// Offline cache for the Jhorle website. The version changes on every build.
const CACHE = "jhorle-site-$V";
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
EOF
touch site/.nojekyll
echo "built site/ ($V)"
mkdir -p android/app/src/main/assets && cp site/index.html android/app/src/main/assets/index.html && rm -rf android/app/src/main/assets/media && cp -r media android/app/src/main/assets/media && echo "copied to android assets"
