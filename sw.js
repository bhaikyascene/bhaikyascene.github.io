/* Bhai Kya Scene service worker.
   The page itself: network first, so a new day's stories show up when online,
   with the saved copy used offline. App files: cache first. Fonts: saved copy
   first, refreshed in the background. Bump VERSION to clear old caches. */
const VERSION = 'bks-20261224-dd2ed985';
const APP = VERSION + '-app';
const FONTS = 'bks-fonts-v1';
const CORE = ['./', './index.html', './manifest.webmanifest', './icon-192.png', './icon-512.png',
  './icon-maskable-192.png', './icon-maskable-512.png', './apple-touch-icon.png', './favicon-32.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(APP).then(c => c.addAll(CORE.map(u => new Request(u, {cache: 'reload'})))).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== APP && k !== FONTS).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

function timeout(ms) { return new Promise((_, no) => setTimeout(() => no(new Error('timeout')), ms)); }

async function pageFirst(req) {
  const cache = await caches.open(APP);
  // The network copy keeps downloading after the 8 second wait, and is saved when it arrives,
  // so a slow connection still gets the new version the next time the app opens.
  const net = fetch(req, {cache: 'no-cache'}).then(res => { if (res && res.ok) cache.put('./index.html', res.clone()); return res; });
  net.catch(() => {});
  try {
    const res = await Promise.race([net, timeout(8000)]);
    if (res && res.ok) return res;
    throw new Error('bad response');
  } catch (e) {
    return (await cache.match('./index.html')) || (await cache.match('./')) ||
      new Response('<!doctype html><meta charset="utf-8"><title>Offline</title><p style="font:18px system-ui;padding:24px">You are offline and the stories have not been saved yet. Open the app once with internet.</p>',
        {headers: {'Content-Type': 'text/html; charset=utf-8'}});
  }
}

async function cacheFirst(req) {
  const cache = await caches.open(APP);
  const hit = await cache.match(req, {ignoreSearch: true});
  if (hit) return hit;
  const res = await fetch(req);
  if (res && res.ok) cache.put(req, res.clone());
  return res;
}

// A language file's address carries a hash of its contents, so the saved copy for that exact
// address is always right; offline, any saved copy of that language is better than English.
async function langFile(req) {
  const cache = await caches.open(APP);
  const hit = await cache.match(req);
  if (hit) return hit;
  try {
    const res = await fetch(req);
    if (res && res.ok) cache.put(req, res.clone());
    return res;
  } catch (e) {
    return (await cache.match(req, {ignoreSearch: true})) || Response.error();
  }
}

async function fontsSWR(req) {
  const cache = await caches.open(FONTS);
  const hit = await cache.match(req);
  const net = fetch(req).then(res => { if (res && (res.ok || res.type === 'opaque')) cache.put(req, res.clone()); return res; }).catch(() => hit || Response.error());
  return hit || net;
}

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.hostname === 'fonts.googleapis.com' || url.hostname === 'fonts.gstatic.com') { e.respondWith(fontsSWR(req)); return; }
  if (url.origin !== self.location.origin) return;
  if (url.pathname.includes('/audio/')) return;      // read aloud recordings: plain network, so phones can stream them
  if (url.pathname.includes('/lang/')) { e.respondWith(langFile(req)); return; }   // story translations: one file per language
  const isApp = url.pathname.endsWith('/') || url.pathname.endsWith('/index.html');
  if (req.mode === 'navigate' && !isApp) return;   // other pages, e.g. privacy.html: plain network
  e.respondWith(isApp ? pageFirst(req) : cacheFirst(req));
});
