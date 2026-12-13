"""Generate cs/app.js and static files from the Polish app."""
import os, shutil, re
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); H=R+'/cs'
s=open(R+'/app.js',encoding='utf8').read()
def rep(a,b):
    global s
    assert a in s, a[:60]
    s=s.replace(a,b)
rep("localStorage.getItem('polski')","localStorage.getItem('cesky')"); rep("localStorage.setItem('polski'","localStorage.setItem('cesky'"); rep("localStorage.removeItem('polski')","localStorage.removeItem('cesky')")
rep("caches.open('polski-audio')","caches.open('cesky-audio')")
rep("const WORD = /[a-zA-ZąćęłńóśźżĄĆĘŁŃÓŚŹŻ]+/g;","const WORD = /[a-zA-ZáčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ]+/g;")
i=s.index("const TIPS = ["); j=s.index("function respHTML")
s=s[:i]+r'''const TIPS = [[/ř/, 'ř', 'rolled r and ž at the same time. "rzh" is close enough. After p, t, k it is voiceless: "rsh"'],
[/(?<![aeiouyáéěíóúůý])[rl](?![aeiouyáéěíóúůý])/, 'r / l with no vowel', 'the r or l is the vowel here. Hum on it: krk = "kirk" without the i'],
[/š/, 'š', '"sh" as in ship'], [/č/, 'č', '"ch" as in church'], [/ž/, 'ž', '"zh" like the s in measure'], [/ch/, 'ch', 'rough h, like Scottish "loch"'], [/c(?!h)/, 'c', '"ts" as in cats'], [/j/, 'j', 'English y'],
[/ď|ť|ň|[dtn][iíě]/, 'ď ť ň / di ti ni / dě tě ně', 'soft dy, ty, ny: middle of the tongue on the roof of the mouth'], [/[bpvf]ě/, 'bě pě vě', 'ě here is "ye"'], [/mě/, 'mě', '"mnye"'],
[/ou/, 'ou', '"oh" gliding to "oo", like English "oh"'], [/[áéíóúůý]/, 'á é í ó ú ů ý', 'long vowel. The mark means length, not stress. Stress is always on the first syllable'], [/y|ý/, 'y / ý', 'same sound as i / í'], [/h(?<!ch)/, 'h', 'a voiced, breathy h'], [/[bdgzžvh]$/, 'last letter', 'voiced consonants go voiceless at the end: b→p, d→t, z→s, ž→š, v→f, h→ch']];
'''+s[j:]
rep("replace(/[A-Z][A-Z'ⁿ]+/g","replace(/[A-Z][A-Zː]+/g")
LEG="CAPITALS = stressed syllable (always the first) · aa ee = long vowels · ː = hold the vowel · ih = i as in bit · kh = rough h · dy ty ny = one soft sound · rzh = ř"
s=re.sub(r'CAPITALS = stressed syllable · sh.*?</div>', lambda m: LEG+'</div>', s, count=1)
s=s.replace("sh' ch' zh' j' = soft, smiling · ⁿ = nasal · kh = rough h ·","aa ee = long · kh = rough h · dy ty ny = soft · rzh = ř ·")
rep("Cześć, Krystal! 👋","Ahoj, Krystal! 👋"); rep("Your Polish crash course for the flight","Your Czech crash course for the flight")
rep("shell('Polski', h);","shell('Čeština', h);"); rep("Search English or Polish…","Search English or Czech…")
rep("['Świetnie!', 'Dobrze!', 'Brawo!', 'Super!']","['Výborně!', 'Dobře!', 'Skvěle!', 'Super!']"); rep("'Brawo!' : 'Dobra robota!'","'Výborně!' : 'Dobrá práce!'")
rep("const CUR = 0;","const CUR = 1;")
s=re.sub(r'<p class="center"><a class="pill"[^`]*?Switch to the Hungarian course</a></p>','',s)
i=s.index("const hard = w =>"); j=s.index("const GW =")
s=s[:i]+"const hard = w => (w.toLowerCase().match(/ř|ch|š|č|ž|ď|ť|ň|ě|[dtn][ií]|ou|[bcdfghjklmnprsštvzž]{3}/g) || []).length + (/ř/.test(w) ? 1 : 0);\n"+s[j:]
rep("hard(b.pl) <= 1)]","hard(b.pl) <= 0)]"); rep("hard(b.pl) === 2)]","hard(b.pl) === 1)]"); rep("hard(b.pl) >= 3 && hard(b.pl) <= 4)]","hard(b.pl) === 2)]"); rep("hard(b.pl) >= 5)]","hard(b.pl) >= 3)]")
rep("unitItems(UBY.s10)","unitItems(UBY.s6)")
i=s.index("const CHART = ["); j=s.index("let lookQ")
s=s[:i]+'''const CHART = [['a', 'mapa', 'ah'], ['á', 'máma', 'aa'], ['e', 'den', 'eh'], ['é', 'mléko', 'eh long'], ['i', 'pivo', 'ih'], ['í', 'víno', 'ee'], ['y', 'byt', 'ih'], ['ý', 'bílý', 'ee'], ['o', 'voda', 'oh'], ['u', 'ruka', 'oo'], ['ú', 'úterý', 'oo long'], ['ů', 'dům', 'oo long'], ['ou', 'mouka', 'ohw'], ['ě', 'pět', 'ye'], ['š', 'škola', 'sh'], ['č', 'čaj', 'ch'], ['ž', 'žena', 'zh'], ['c', 'co', 'ts'], ['j', 'já', 'y'], ['ch', 'chléb', 'kh'], ['h', 'hora', 'h'], ['ř', 'řeka', 'rzh'], ['tř', 'tři', 'trsh'], ['ď', 'teď', 'dy'], ['ť', 'chuť', 'ty'], ['ň', 'kůň', 'ny'], ['dě', 'děkuji', 'dye'], ['tě', 'tělo', 'tye'], ['ně', 'něco', 'nye'], ['mě', 'město', 'mnye'], ['r', 'krk', 'r as vowel'], ['l', 'vlk', 'l as vowel']];
'''+s[j:]
open(H+'/app.js','w',encoding='utf8').write(s)
open(H+'/.nojekyll','w').write('')
open(H+'/index.html','w').write(open(R+'/index.html').read().replace('<title>Polski</title>','<title>Čeština</title>').replace('#d7263d','#11457e'))
open(H+'/manifest.webmanifest','w').write('{"name":"Čeština: Czech for the plane","short_name":"Čeština","start_url":"./index.html","scope":"./","display":"standalone","background_color":"#fff8f1","theme_color":"#11457e","icons":[{"src":"icon-192.png","sizes":"192x192","type":"image/png"},{"src":"icon-512.png","sizes":"512x512","type":"image/png","purpose":"any maskable"}]}')
c=open(R+'/style.css').read().replace('--red:#d7263d;--red-d:#a81a2e','--red:#11457e;--red-d:#0b2f57').replace('--red:#f04a60;--red-d:#b52a3d','--red:#3d7fd0;--red-d:#285c9e').replace('linear-gradient(135deg,var(--red),#f0624d)','linear-gradient(135deg,#11457e,#d7141a)')
open(H+'/style.css','w').write(c)
print('gen cs ok')
