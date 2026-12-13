import json, os, hashlib, glob
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
L=json.load(open(ROOT+'/build/audio_list.json'))
os.makedirs(ROOT+'/audio',exist_ok=True)
for f in glob.glob(ROOT+'/audio/*'): os.remove(f)
idx={'keys':L['keys'],'files':{},'sizes':{}}
missing=0
for d in 'ns':
    buf=bytearray(); offs=[0]
    for k in L['keys']:
        h=hashlib.md5(k.encode()).hexdigest()[:12]; p=f'/home/claude/audio/{d}/{h}.ogg'
        if os.path.exists(p): buf+=open(p,'rb').read()
        else: missing+=1
        offs.append(len(buf))
    hh=hashlib.md5(buf).hexdigest()[:8]; fn=f'{d}.{hh}.bin'
    open(f'{ROOT}/audio/{fn}','wb').write(buf)
    idx[d]=offs; idx['files'][d]=fn; idx['sizes'][d]=len(buf)
json.dump(idx,open(ROOT+'/audio/index.json','w'),ensure_ascii=False,separators=(',',':'))
shell=['./','index.html','style.css','app.js','data.js','manifest.webmanifest','icon.svg','icon-192.png','icon-512.png','audio/index.json']
ver=hashlib.md5(b''.join(open(ROOT+'/'+(f if f!='./' else 'index.html'),'rb').read() for f in shell)).hexdigest()[:10]
open(ROOT+'/sw.js','w').write("""const V='polski-%s',SHELL=%s;
self.addEventListener('install',e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(SHELL)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith('polski-')&&k!==V&&k!=='polski-audio').map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET'||new URL(r.url).origin!==location.origin)return;
e.respondWith(caches.match(r,{ignoreSearch:true}).then(h=>h||fetch(r).then(res=>{if(res.ok&&res.status===200&&!r.url.endsWith('.bin')){const cp=res.clone();caches.open(V).then(c=>c.put(r,cp));}return res;}).catch(()=>caches.match('index.html'))))});
"""%(ver,json.dumps(shell)))
print('missing',missing,'sizes MB',{k:round(v/1e6,1) for k,v in idx['sizes'].items()},'ver',ver)
