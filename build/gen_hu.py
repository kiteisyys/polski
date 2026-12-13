"""Generate hu/app.js and static files from the Polish app."""
import os, shutil, re
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); H=R+'/hu'
s=open(R+'/app.js',encoding='utf8').read()
def rep(a,b,n=None):
    global s
    assert a in s, a[:60]
    s=s.replace(a,b)
rep("localStorage.getItem('polski')","localStorage.getItem('magyar')"); rep("localStorage.setItem('polski'","localStorage.setItem('magyar'"); rep("localStorage.removeItem('polski')","localStorage.removeItem('magyar')")
rep("caches.open('polski-audio')","caches.open('magyar-audio')")
rep("const WORD = /[a-zA-ZąćęłńóśźżĄĆĘŁŃÓŚŹŻ]+/g;","const WORD = /[a-zA-ZáéíóöőúüűÁÉÍÓÖŐÚÜŰ]+/g;")
i=s.index("const TIPS = ["); j=s.index("function respHTML")
s=s[:i]+r'''const TIPS = [[/ssz|ccs|ggy|nny|tty|zzs|lly|([bcdfghjklmnprstvz])\1/, 'double letters', 'hold the consonant twice as long. ssz = long sz, ggy = long gy, and so on'],
[/(?<![cz])s(?!z)/, 's', 'English "sh". Budapest ends in "pesht"'], [/sz/, 'sz', 'English "s" as in sun'], [/zs/, 'zs', '"zh" like the s in measure'], [/cs/, 'cs', '"ch" as in church'], [/c(?!s)/, 'c', '"ts" as in cats'],
[/gy/, 'gy', 'soft "dy", one sound, like d in British "during"'], [/ty/, 'ty', 'soft "ty", one sound, like t in British "tune"'], [/ny/, 'ny', '"ny" as in canyon'], [/ly/, 'ly', 'just "y" as in yes. The l is silent'], [/j/, 'j', 'English y'],
[/a/, 'a', 'short, dark and rounded, like "o" in British "hot". Not "ah"'], [/á/, 'á', 'long bright "aa" as in father'], [/é/, 'é', '"ay" as in say, held steady'], [/ö|ő/, 'ö / ő', 'say "e" in bed with rounded lips. ő is the long one'], [/ü|ű/, 'ü / ű', 'say "ee" with tightly rounded lips. ű is the long one'], [/[íóú]/, 'í ó ú', 'the accent means long, not stressed. Stress is always on the first syllable']];
'''+s[j:]
rep("replace(/[A-Z][A-Z'ⁿ]+/g","replace(/[A-ZÖÜ][A-ZÖÜː]+/g")
LEG="CAPITALS = stressed syllable (always the first) · aw = short rounded a · aa = long á · ay = é · ö ü = e / ee with rounded lips · ː = hold the vowel · dy ty ny = one soft sound · doubled consonant = hold it"
s=re.sub(r'CAPITALS = stressed syllable · sh.*?</div>', lambda m: LEG+'</div>', s, count=1)
s=s.replace("sh' ch' zh' j' = soft, smiling · ⁿ = nasal · kh = rough h ·","aw = dark short a · ö ü = rounded lips · ː = long · dy ty ny = soft ·")
rep("Cześć, Krystal! 👋","Szia, Krystal! 👋"); rep("Your Polish crash course for the flight","Your Hungarian crash course for the flight")
rep("['🇵🇱', 'Polski', 'Polish', './'], ['🇭🇺', 'Magyar', 'Hungarian', 'hu/']], CUR = 0;","['🇵🇱', 'Polski', 'Polish', '../'], ['🇭🇺', 'Magyar', 'Hungarian', './']], CUR = 1;")
rep("shell('Polski', h);","shell('Magyar', h);"); rep("Search English or Polish…","Search English or Hungarian…")
rep("['Świetnie!', 'Dobrze!', 'Brawo!', 'Super!']","['Nagyszerű!', 'Jó!', 'Bravó!', 'Szuper!']"); rep("'Brawo!' : 'Dobra robota!'","'Bravó!' : 'Szép munka!'")
rep('''href="hu/">🇭🇺 Switch to the Hungarian course</a>''','''href="../">🇵🇱 Switch to the Polish course</a>''')
i=s.index("const hard = w =>"); j=s.index("const GW =")
s=s[:i]+"const hard = w => (w.toLowerCase().match(/ssz|ccs|ggy|nny|tty|zzs|dzs|cs|gy|ty|ny|ly|sz|zs|ö|ő|ü|ű|([bdfgklmnprtz])\\1/g) || []).length + (w.length > 11 ? 2 : 0);\n"+s[j:]
rep("hard(b.pl) <= 1)]","hard(b.pl) <= 0)]"); rep("hard(b.pl) === 2)]","hard(b.pl) === 1)]"); rep("hard(b.pl) >= 3 && hard(b.pl) <= 4)]","hard(b.pl) === 2)]"); rep("hard(b.pl) >= 5)]","hard(b.pl) >= 3)]")
rep("unitItems(UBY.s10)","unitItems(UBY.s8)")
i=s.index("const CHART = ["); j=s.index("let lookQ")
s=s[:i]+'''const CHART = [['a', 'nap', 'aw'], ['á', 'ház', 'aa'], ['e', 'nem', 'eh'], ['é', 'szép', 'ay'], ['i', 'itt', 'ee'], ['í', 'víz', 'ee long'], ['o', 'sok', 'oh'], ['ó', 'jó', 'oh long'], ['ö', 'sör', 'ö'], ['ő', 'nő', 'ö long'], ['u', 'busz', 'oo'], ['ú', 'út', 'oo long'], ['ü', 'ül', 'ü'], ['ű', 'tű', 'ü long'], ['s', 'só', 'sh'], ['sz', 'szó', 's'], ['zs', 'zseb', 'zh'], ['z', 'ház', 'z'], ['c', 'cukor', 'ts'], ['cs', 'csak', 'ch'], ['dzs', 'dzsem', 'j'], ['j', 'jó', 'y'], ['ly', 'hely', 'y'], ['gy', 'egy', 'dy'], ['ty', 'kutya', 'ty'], ['ny', 'lány', 'ny'], ['r', 'három', 'rolled r'], ['h', 'ház', 'h'], ['ssz', 'hosszú', 'long s'], ['ggy', 'meggy', 'long dy'], ['nny', 'mennyi', 'long ny'], ['tt', 'ott', 'long t'], ['ll', 'toll', 'long l']];
'''+s[j:]
open(H+'/app.js','w',encoding='utf8').write(s)
for f in ['style.css','.nojekyll']: shutil.copy(R+'/'+f,H+'/'+f) if os.path.exists(R+'/'+f) else None
open(H+'/index.html','w').write(open(R+'/index.html').read().replace('<title>Polski</title>','<title>Magyar</title>').replace('#d7263d','#2f7d4f'))
open(H+'/manifest.webmanifest','w').write('{"name":"Magyar: Hungarian for the plane","short_name":"Magyar","start_url":"./index.html","scope":"./","display":"standalone","background_color":"#fff8f1","theme_color":"#2f7d4f","icons":[{"src":"icon-192.png","sizes":"192x192","type":"image/png"},{"src":"icon-512.png","sizes":"512x512","type":"image/png","purpose":"any maskable"}]}')
open(H+'/icon.svg','w').write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><rect width="512" height="512" fill="#fff8f1"/><rect width="512" height="171" fill="#ce2939"/><rect y="341" width="512" height="171" fill="#2f7d4f"/><text x="256" y="345" font-family="Arial,Helvetica,sans-serif" font-weight="900" font-size="250" text-anchor="middle" fill="#1f2340">Ő</text></svg>')
c=open(H+'/style.css').read().replace('--red:#d7263d;--red-d:#a81a2e','--red:#2f7d4f;--red-d:#1f5a37').replace('--red:#f04a60;--red-d:#b52a3d','--red:#3f9c66;--red-d:#27653f').replace('linear-gradient(135deg,var(--red),#f0624d)','linear-gradient(135deg,#ce2939,#2f7d4f)')
open(H+'/style.css','w').write(c)
print('gen ok')
