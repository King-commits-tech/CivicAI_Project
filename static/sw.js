const CACHE='civicai-public-v4-2';
self.addEventListener('install',e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll(['/offline','/static/style.css','/static/offline.js','/static/icon.svg']))));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k!==CACHE && k.startsWith('civicai-public-')).map(k=>caches.delete(k))))));
self.addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method!=='GET'||u.origin!==location.origin)return;if(e.request.mode==='navigate'){e.respondWith(fetch(e.request).catch(()=>caches.match('/offline')));return;}if(['/static/style.css','/static/offline.js','/static/icon.svg'].includes(u.pathname))e.respondWith(caches.match(e.request).then(r=>r||fetch(e.request)));});
