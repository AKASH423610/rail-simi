// offline support: page is network-first so updates arrive, everything else is cache-first
const CACHE = 'bharatrail-d5e551d066';
const ASSETS = ["./","index.html","three.min.js","manifest.webmanifest","icon-192.png","icon-512.png","icon-maskable-512.png","apple-touch-icon.png"];
self.addEventListener('install', e => e.waitUntil(caches.open(CACHE).then(c => c.addAll(ASSETS.map(a => new Request(a, { cache: 'reload' })))).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(k => Promise.all(k.filter(n => n.startsWith('bharatrail-') && n !== CACHE).map(n => caches.delete(n)))).then(() => self.clients.claim())));
self.addEventListener('fetch', e => {
  const r = e.request, u = new URL(r.url);
  const font = /^fonts\.(googleapis|gstatic)\.com$/.test(u.hostname);
  if (r.method !== 'GET' || (u.origin !== location.origin && !font)) return;
  const save = res => { if (res.ok || res.type === 'opaque') { const copy = res.clone(); e.waitUntil(caches.open(CACHE).then(c => c.put(r, copy))); } return res; };
  if (r.mode === 'navigate') e.respondWith(fetch(r).then(save).catch(() => caches.match(r).then(m => m || caches.match('./'))));
  else e.respondWith(caches.match(r).then(m => m || fetch(r).then(save)));
});
