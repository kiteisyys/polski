const V='polski-f13f9c80ce',AUD='polski-audio',SHELL=["./", "index.html", "style.css", "app.js", "data.js", "manifest.webmanifest", "icon.svg", "icon-192.png", "icon-512.png", "audio/index.json"],SKIP=["/hu/", "/cs/"];
self.addEventListener('install',e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(SHELL)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith('polski-')&&k!==V&&k!==AUD).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
const hit=async r=>{for(const n of [V,AUD]){const m=await (await caches.open(n)).match(r,{ignoreSearch:true});if(m)return m;}};
self.addEventListener('fetch',e=>{const r=e.request,u=new URL(r.url);if(r.method!=='GET'||u.origin!==location.origin)return;if(SKIP.some(x=>u.pathname.includes(x)))return;
e.respondWith(hit(r).then(h=>h||fetch(r).then(res=>{if(res.ok&&res.status===200&&!r.url.endsWith('.bin')){const cp=res.clone();caches.open(V).then(c=>c.put(r,cp));}return res;}).catch(()=>caches.open(V).then(c=>c.match('index.html')))))});
