import json, os, hashlib, glob
import sys
LANG=sys.argv[1] if len(sys.argv)>1 else 'pl'; HU=LANG!='pl'
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+{'pl':'','hu':'/hu','cs':'/cs'}[LANG]
SRC={'pl':'/home/claude/audio','hu':'/home/claude/audio_hu','cs':'/home/claude/audio_cs'}[LANG]; PRE={'pl':'polski','hu':'magyar','cs':'cesky'}[LANG]
L=json.load(open(ROOT+'/audio_list.json'))
os.makedirs(ROOT+'/audio',exist_ok=True)
for f in glob.glob(ROOT+'/audio/*'): os.remove(f)
idx={'keys':L['keys'],'files':{},'sizes':{}}
missing=0
for d in 'ns':
    buf=bytearray(); offs=[0]
    for k in L['keys']:
        h=hashlib.md5(k.encode()).hexdigest()[:12]; p=f'{SRC}/{d}/{h}.ogg'
        if os.path.exists(p): buf+=open(p,'rb').read()
        else: missing+=1
        offs.append(len(buf))
    hh=hashlib.md5(buf).hexdigest()[:8]; fn=f'{d}.{hh}.bin'
    open(f'{ROOT}/audio/{fn}','wb').write(buf)
    idx[d]=offs; idx['files'][d]=fn; idx['sizes'][d]=len(buf)
json.dump(idx,open(ROOT+'/audio/index.json','w'),ensure_ascii=False,separators=(',',':'))
shell=['./','index.html','style.css','app.js','data.js','manifest.webmanifest','icon.svg','icon-192.png','icon-512.png','audio/index.json']
ver=hashlib.md5(b''.join(open(ROOT+'/'+(f if f!='./' else 'index.html'),'rb').read() for f in shell)).hexdigest()[:10]
open(ROOT+'/sw.js','w').write("""const V='PRE-%s',AUD='PRE-audio',SHELL=%s,SKIP=%s;
self.addEventListener('install',e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(SHELL)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith('PRE-')&&k!==V&&k!==AUD).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
const hit=async r=>{for(const n of [V,AUD]){const m=await (await caches.open(n)).match(r,{ignoreSearch:true});if(m)return m;}};
self.addEventListener('fetch',e=>{const r=e.request,u=new URL(r.url);if(r.method!=='GET'||u.origin!==location.origin)return;if(SKIP.some(x=>u.pathname.includes(x)))return;
e.respondWith(hit(r).then(h=>h||fetch(r).then(res=>{if(res.ok&&res.status===200&&!r.url.endsWith('.bin')){const cp=res.clone();caches.open(V).then(c=>c.put(r,cp));}return res;}).catch(()=>caches.open(V).then(c=>c.match('index.html')))))});
""".replace('PRE',PRE)%(ver,json.dumps(shell),json.dumps([] if HU else ['/hu/','/cs/'])))
print('missing',missing,'sizes MB',{k:round(v/1e6,1) for k,v in idx['sizes'].items()},'ver',ver)
