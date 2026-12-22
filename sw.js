// Offline copy of the app.
// App files (page, styles, script, program data): always ask the server first, so a new version shows on the
// next open, and fall back to the saved copy when there's no signal or it's slow.
// Pictures, icons and fonts: saved copy first. They don't change, and they're kept from build to build,
// so an update doesn't make the phone download every picture again.
const CACHE = 'training-v23';       // app files. Bump with every build.
const KEEP = 'training-photos-1';   // pictures, icons, fonts. Bump only when a picture is replaced under the same file name.
const CORE = ['./', 'index.html', 'app.css', 'app.js', 'manifest.webmanifest',
  'data/program.json', 'data/howto.json', 'icons/icon-192.png'];

self.addEventListener('install', e => {
  // cache:'reload' skips the browser's own 10-minute cache, so a new version is really new
  e.waitUntil(caches.open(CACHE)
    .then(c => c.addAll(CORE.map(u => new Request(u, { cache: 'reload' }))))
    .then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil((async () => {
    const keys = await caches.keys();
    const old = keys.filter(k => k !== CACHE && k !== KEEP);
    try {
      // Builds up to 24 kept the pictures and fonts in with the app files. Carry them over before that copy is dropped.
      const keep = await caches.open(KEEP);
      for (const k of old.filter(k => k.startsWith('training-v'))) {
        const from = await caches.open(k);
        for (const req of await from.keys()) {
          if (!/\/(photos|icons)\/|\/\/fonts\.(googleapis|gstatic)\.com\//.test(req.url) || await keep.match(req)) continue;
          const res = await from.match(req);
          if (res) await keep.put(req, res);
        }
      }
    } catch (err) { /* worst case the pictures download again in the background */ }
    await Promise.all(old.map(k => caches.delete(k)));
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET') return;
  const sameOrigin = url.origin === location.origin;
  const fonts = /fonts\.(googleapis|gstatic)\.com$/.test(url.hostname);
  if (!sameOrigin && !fonts) return; // YouTube etc. go straight to the network
  if (url.searchParams.has('fresh')) return; // the Update button asking the server directly: stay out of the way

  const staticFile = fonts || /\/(photos|icons)\//.test(url.pathname);
  // One saved copy per file. The ?v= number on the script and style addresses is only there to get past the
  // browser's own cache, so it isn't part of the name the copy is saved under.
  const key = sameOrigin ? url.origin + url.pathname : e.request;
  e.respondWith(caches.open(staticFile ? KEEP : CACHE).then(async cache => {
    const hit = await cache.match(key);
    if (staticFile) {
      if (hit) return hit;
      const res = await fetch(e.request);
      if (res && (res.ok || res.type === 'opaque')) cache.put(key, res.clone());
      return res;
    }
    const fresh = fetch(e.request.url, { cache: 'no-cache' }).then(res => {
      if (res && res.ok) cache.put(key, res.clone());
      return res;
    });
    if (!hit) return fresh;
    // saved copy if the network fails or takes longer than 3 s
    const slow = new Promise(r => setTimeout(() => r(hit), 3000));
    return Promise.race([fresh.catch(() => hit), slow]);
  }));
});
