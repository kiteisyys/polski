'use strict';
const D = window.DATA, $ = (s, e = document) => e.querySelector(s);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const norm = s => s.trim().replace(/[.!]+$/, '').toLowerCase();
const shuffle = a => { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.random() * (i + 1) | 0;[a[i], a[j]] = [a[j], a[i]]; } return a; };
const WORD = /[a-zA-ZąćęłńóśźżĄĆĘŁŃÓŚŹŻ]+/g;

const CUR = 0;
const LANGS = [['🇵🇱', 'Polski', 'Polish', ''], ['🇨🇿', 'Čeština', 'Czech', 'cs/'], ['🇭🇺', 'Magyar', 'Hungarian', 'hu/']].map(l => [l[0], l[1], l[2], (CUR ? '../' : '') + l[3] || './']);
/* ---------- state ---------- */
const S = Object.assign({ done: {}, xp: 0, missed: {}, speed: 1, card: {}, gym: { ok: 0, again: 0 }, ear: { ok: 0, n: 0 }, seenIntro: false }, JSON.parse(localStorage.getItem('polski') || '{}'));
const save = () => { try { localStorage.setItem('polski', JSON.stringify(S)); } catch (e) { } };

/* ---------- audio ---------- */
const A = { idx: null, map: new Map(), blobs: {}, el: new Audio(), ready: false, status: 'Checking audio…', pct: 0 };
A.el.preservesPitch = true;
async function loadAudio() {
  try {
    A.idx = await (await fetch('audio/index.json')).json();
    A.idx.keys.forEach((k, i) => A.map.set(k, i));
    const cache = 'caches' in window ? await caches.open('polski-audio') : null;
    const total = A.idx.sizes.n + A.idx.sizes.s; let got = 0;
    for (const p of ['n', 's']) {
      const url = 'audio/' + A.idx.files[p];
      let res = cache && await cache.match(url);
      if (!res) {
        const r = await fetch(url); if (!r.ok) throw new Error('HTTP ' + r.status);
        const rd = r.body.getReader(), parts = [];
        for (; ;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); got += value.length; A.pct = got / total; A.status = 'Downloading audio for offline use… ' + Math.round(A.pct * 100) + '%'; dlUpdate(); }
        const blob = new Blob(parts, { type: 'application/octet-stream' });
        if (cache) { try { await cache.put(url, new Response(blob, { headers: { 'Content-Type': 'application/octet-stream', 'Content-Length': blob.size } })); } catch (e) { console.warn('cache put', e); } }
        A.blobs[p] = blob;
      } else { A.blobs[p] = await res.blob(); got += A.blobs[p].size; }
      if (p === 'n') { A.ready = true; }
    }
    if (cache) for (const k of await cache.keys()) if (!Object.values(A.idx.files).some(f => k.url.endsWith(f))) cache.delete(k);
    if (navigator.storage && navigator.storage.persist) navigator.storage.persist();
    A.status = 'ok'; A.full = true; dlUpdate();
  } catch (e) { A.status = 'Audio could not load (' + e.message + '). Connect to wifi once and reopen.'; A.err = true; dlUpdate(); }
}
function dlUpdate() { const el = $('#dl'); if (el) el.outerHTML = dlHTML(); }
function dlHTML() {
  if (A.status === 'ok') return S.seenOk ? '<div id="dl"></div>' : '<div id="dl" class="dl">✅ <b>Ready for the plane.</b> All audio is stored on this phone. Add this page to your home screen (⋮ menu → Add to Home screen) and open it once in airplane mode to check.<br><button class="pill" data-act="hideok" style="margin-top:8px">Got it</button></div>';
  return `<div id="dl" class="dl">${A.err ? '⚠️' : '⬇️'} ${esc(A.status)}${A.err ? '' : `<div class="bar dark"><i style="width:${A.pct * 100}%"></i></div>`}</div>`;
}
let playingEl = null, curUrl = null;
function has(key) { return A.map.has(norm(key)); }
function play(text, speed, el) {
  const i = A.map.get(norm(text)); speed = speed || S.speed;
  if (i == null) return false;
  const p = speed === 1 ? 'n' : 's', blob = A.blobs[p];
  if (!blob) { toast(A.err ? 'Audio is not downloaded yet' : 'Audio is still downloading…'); return false; }
  const off = A.idx[p];
  if (curUrl) URL.revokeObjectURL(curUrl);
  curUrl = URL.createObjectURL(blob.slice(off[i], off[i + 1], 'audio/ogg'));
  A.el.pause(); A.el.src = curUrl; A.el.playbackRate = speed === 0.25 ? 0.5 : 1; A.el.preservesPitch = true;
  if (playingEl) playingEl.classList.remove('playing');
  playingEl = el || null; if (el) el.classList.add('playing');
  A.el.onended = () => { if (playingEl) playingEl.classList.remove('playing'); };
  A.el.play().catch(() => { });
  return true;
}
let actx;
function beep(ok) {
  try {
    actx = actx || new (window.AudioContext || window.webkitAudioContext)();
    const t = actx.currentTime, notes = ok ? [660, 880] : [300, 220];
    notes.forEach((f, i) => { const o = actx.createOscillator(), g = actx.createGain(); o.type = ok ? 'sine' : 'triangle'; o.frequency.value = f; g.gain.setValueAtTime(.0001, t + i * .11); g.gain.exponentialRampToValueAtTime(.18, t + i * .11 + .02); g.gain.exponentialRampToValueAtTime(.0001, t + i * .11 + .16); o.connect(g).connect(actx.destination); o.start(t + i * .11); o.stop(t + i * .11 + .18); });
  } catch (e) { }
}
function toast(m) { const t = document.createElement('div'); t.className = 'toast'; t.textContent = m; document.body.appendChild(t); setTimeout(() => t.remove(), 2200); }

/* ---------- content helpers ---------- */
const U = D.units, UBY = Object.fromEntries(U.map(u => [u.id, u]));
const unitItems = u => u.cards.flatMap(c => c.b.filter(b => b.t === 'i'));
const ALL = U.flatMap(u => unitItems(u).map(b => Object.assign({ u: u.id }, b)));
function rich(s) { return esc(s).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/\{([^}]+)\}/g, (m, x) => `<button class="chip" data-k="${x}">${x}</button>`); }
function itemHTML(b) { return `<div class="item" data-k="${esc(b.pl)}"><span class="tx"><span class="pl">${esc(b.pl)}</span><span class="en">${esc(b.en)}</span>${b.n ? `<span class="nt">${esc(b.n)}</span>` : ''}</span><button class="more" data-info="${esc(b.pl)}" data-en="${esc(b.en)}" aria-label="How to say it">Aa</button></div>`; }
function blockHTML(b) {
  if (b.t === 'p') return `<p>${rich(b.x)}</p>`;
  if (b.t === 'i') return itemHTML(b);
  if (b.t === 't') return `<div class="tw"><table>${b.r.map((r, i) => '<tr>' + r.map(c => i ? `<td>${rich(c)}</td>` : `<th>${rich(c)}</th>`).join('') + '</tr>').join('')}</table></div>`;
  return '';
}
const TIPS = [[/szcz/, 'szcz', 'sz + cz, like "fre<b>sh ch</b>eese" said fast'], [/prz/, 'prz', '"psh": after p the rz turns into sz'], [/trz/, 'trz', '"tsh": t + sz'], [/krz/, 'krz', '"ksh": k + sz'], [/chrz/, 'chrz', '"kh-sh": ch + sz'],
[/sz/, 'sz', 'dark "sh": tongue tip back, lips rounded'], [/cz/, 'cz', 'dark "ch": tongue tip back, lips rounded'], [/(?<![ptk]|ch)rz|ż/, 'ż / rz', 'dark "zh" like the s in measure. ż and rz are the same sound'], [/dż/, 'dż', 'dark "j" as in jam'],
[/ś|si/, 'ś / si', 'bright "sh\'": smile, middle of tongue up'], [/ć|ci/, 'ć / ci', 'bright "ch\'": smile, middle of tongue up'], [/ź|(?<!d)zi/, 'ź / zi', 'bright "zh\'": smile, middle of tongue up'], [/dź|dzi/, 'dź / dzi', 'bright "j\'": smile, middle of tongue up'], [/ń|ni/, 'ń / ni', '"ny" as in canyon'],
[/ł/, 'ł', 'English w'], [/w/, 'w', 'English v (f at the end of a word or next to a voiceless sound)'], [/ch|h/, 'ch / h', 'rough h, like Scottish "loch"'], [/c(?![hiz])/, 'c', '"ts" as in cats'], [/j/, 'j', 'English y'], [/ó/, 'ó', '"oo", same as u'], [/y/, 'y', 'short "i" as in bit, tongue pulled back'], [/ą/, 'ą', 'nasal "o". Before a consonant it becomes om / on'], [/ę/, 'ę', 'nasal "e". At the end of a word, plain e'], [/[bdgzż]$|rz$|dź$/, 'last letter', 'voiced consonants go voiceless at the end: b→p, d→t, g→k, z→s, ż/rz→sz']];
function respHTML(r) { return esc(r).replace(/[A-Z][A-Z'ⁿ]+/g, m => `<u>${m}</u>`); }

/* ---------- pronunciation sheet ---------- */
function openSheet(text, en, extra, parent) {
  const k = norm(text), pr = D.pron[k] || ['', ''];
  const words = (text.match(WORD) || []);
  const multi = words.length > 1;
  const tips = TIPS.filter(t => t[0].test(k)).slice(0, 6);
  const lexOf = w => D.lex[w.toLowerCase()] || '';
  const h = `<div class="sheetbg" data-act="closesheet"><div class="sheet">
  <button class="x" data-act="closesheet">✕</button>
  ${parent ? `<button class="pill" data-info="${esc(parent[0])}" data-en="${esc(parent[1])}">‹ ${esc(parent[0].length > 26 ? parent[0].slice(0, 26) + '…' : parent[0])}</button>` : ''}${extra ? `<div class="tip">${extra}</div>` : ''}
  <div class="bigpl">${multi ? text.replace(WORD, w => `<button data-info="${w}" data-parent="${esc(text)}" data-pen="${esc(en || '')}">${w}</button>`) : esc(text)}</div>
  <div class="sub">${esc(en || lexOf(k) || '')}</div>
  ${has(k) ? `<div class="plays"><button data-p="${esc(text)}" data-s="1">▶ Normal</button><button data-p="${esc(text)}" data-s="0.5">🐢 Half</button><button data-p="${esc(text)}" data-s="0.25">🐌 Quarter</button></div>` : ''}
  <div class="lbl">Say it like (English-style)</div><div class="resp">${respHTML(pr[1])}</div>
  <div class="legend">CAPITALS = stressed syllable · sh' ch' zh' j' = soft, smiling · ⁿ = through the nose · kh = rough h · oh = short o as in "more", no glide · ih = i as in "bit"</div>
  <div class="lbl">IPA</div><div class="ipa">/${esc(pr[0])}/</div>
  ${multi ? `<div class="lbl">Word by word (tap a word)</div>` + words.map(w => { const p = D.pron[w.toLowerCase()] || ['', '']; return `<div class="wrow"><div><b>${esc(w)}</b> <span class="r">${esc(p[1])}</span><small>${esc(lexOf(w))}</small></div>${has(w) ? `<button data-p="${esc(w)}" data-s="0.5">🐢</button><button data-p="${esc(w)}" data-s="0.25" style="margin-left:0">🐌</button>` : ''}</div>`; }).join('') : ''}
  ${tips.length ? `<div class="lbl">Tricky bits in here</div>` + tips.map(t => `<div class="tip"><b>${t[1]}</b> — ${t[2]}</div>`).join('') : ''}
  </div></div>`;
  closeSheet(); document.body.insertAdjacentHTML('beforeend', h);
}
function closeSheet() { const s = $('.sheetbg'); if (s) s.remove(); }

/* ---------- views ---------- */
let view = { name: 'home' }, tab = 'home', sess = null;
const app = $('#app');
function speedHTML() { return `<div class="speed" title="Playback speed">${[[1, '1×'], [0.5, '½'], [0.25, '¼']].map(([v, l]) => `<button data-speed="${v}" class="${S.speed == v ? 'on' : ''}">${l}</button>`).join('')}</div>`; }
function navHTML() { return `<nav class="nav"><div>${[['home', '🏠', 'Learn'], ['say', '🗣️', 'Say it'], ['ear', '👂', 'Ear'], ['look', '🔎', 'Look up']].map(([t, i, l]) => `<button data-tab="${t}" class="${tab === t ? 'on' : ''}"><span>${i}</span>${l}</button>`).join('')}</div></nav>`; }
function shell(title, body, opts = {}) {
  app.innerHTML = `<div class="top">${opts.back ? '<button class="back" data-act="back" aria-label="Back">‹</button>' : ''}${opts.back ? `<h1>${title}</h1>` : `<button class="lang" data-act="langmenu">${LANGS[CUR][0]} ${LANGS[CUR][1]} ▾</button><h1></h1>`}${speedHTML()}</div><main>${body}</main>${opts.foot || navHTML()}`;
  if (!opts.keep) window.scrollTo(0, 0);
  document.querySelectorAll('.tw').forEach(t => { if (t.scrollWidth > t.clientWidth + 4) t.insertAdjacentHTML('beforebegin', '<div class="legend" style="text-align:right">swipe table →</div>'); });
}
function go(v, push = true) { view = v; if (push) history.pushState(v, ''); render(); }
window.addEventListener('popstate', e => { if ($('.sheetbg')) { closeSheet(); history.pushState(view, ''); return; } view = e.state || { name: 'home' }; if (['home', 'say', 'ear', 'look'].includes(view.name)) tab = view.name; render(); });
function render() { ({ home: vHome, unit: vUnit, quiz: vQuiz, done: vDone, say: vSay, ear: vEar, look: vLook })[view.name](); }

function vHome() {
  const total = U.length, done = U.filter(u => S.done[u.id]).length, mins = U.reduce((a, u) => a + u.min, 0), minsDone = U.filter(u => S.done[u.id]).reduce((a, u) => a + u.min, 0);
  const next = U.find(u => !S.done[u.id]) || U[0], missed = Object.keys(S.missed).length;
  let h = dlHTML() + `<div class="hero"><h2>Cześć, Krystal! 👋</h2><p>${done ? `${done} of ${total} units done` : 'Your Polish crash course for the flight'}</p>
  <div class="bar"><i style="width:${done / total * 100}%"></i></div><div class="stats"><span>⭐ ${S.xp} XP</span><span>⏱ ${Math.round((mins - minsDone) / 60)} h left of ${Math.round(mins / 60)} h</span></div>
  <button class="btn white" data-unit="${next.id}">${done ? 'Continue' : 'Start'}: ${esc(next.title)}</button></div>`;
  if (!S.seenIntro) h += `<div class="dl"><b>How it works</b><br>Tap any <span class="chip">blue word</span> or phrase to hear it. Use <b>1× ½ ¼</b> at the top to slow the voice down. Tap <b>Aa</b> or hold a blue word to see how to say it: English-style spelling, IPA, and tips.<br><button class="pill" data-act="hideintro" style="margin-top:8px">Got it</button></div>`;
  if (missed) h += `<button class="btn ghost" data-act="review">🔁 Review ${missed} missed item${missed > 1 ? 's' : ''}</button>`;
  let sec = '';
  for (const u of U) {
    if (u.sec !== sec) { sec = u.sec; h += `<h3 class="sec">${sec}</h3>`; }
    h += `<button class="unit ${S.done[u.id] ? 'done' : ''}" data-unit="${u.id}"><span class="ic">${u.icon}</span><span><b>${esc(u.title)}</b><small>${u.min} min${S.done[u.id] ? ' · best ' + S.done[u.id] + '%' : ''}</small></span><span class="st">${S.done[u.id] ? '✅' : '›'}</span></button>`;
  }
  h += `<p class="legend center" style="margin-top:20px">Progress is saved on this phone. <button class="pill" data-act="reset">Reset progress</button></p><p class="center"><a class="pill" style="text-decoration:none;display:inline-block" href="hu/">🇭🇺 Switch to the Hungarian course</a></p>`;
  shell('Polski', h);
}

function vUnit() {
  const u = UBY[view.id], n = u.cards.length, i = Math.min(view.i || 0, n - 1), c = u.cards[i];
  S.card[u.id] = i; save();
  const body = `<div class="card"><h2>${esc(c.h)}</h2>${c.b.map(blockHTML).join('')}</div>`;
  const last = i === n - 1;
  const foot = `<div class="pager"><div style="align-items:center;margin-bottom:8px"><div class="pbar"><i style="width:${(i + 1) / n * 100}%"></i></div><small style="color:var(--mute);font-weight:700">${i + 1}/${n}</small></div><div>${i ? '<button class="btn ghost" data-act="prev" style="flex:0 0 30%">Back</button>' : ''}<button class="btn ${last ? 'green' : ''}" data-act="${last ? 'practice' : 'next'}">${last ? 'Practice ✏️' : 'Next'}</button></div></div>`;
  shell(u.icon + ' ' + esc(u.title), body + '<div style="height:60px"></div>', { back: true, foot });
}

/* ---------- quiz session ---------- */
function distract(pool, item, field, n) {
  const out = [], seen = new Set([item[field], item.en]);
  const wc = z => z.split(' ').length, tw = wc(item[field]);
  for (const x of shuffle(pool).sort((a, b) => Math.abs(wc(a[field]) - tw) - Math.abs(wc(b[field]) - tw))) { if (!seen.has(x[field]) && x.en !== item.en && x.pl !== item.pl) { seen.add(x[field]); out.push(x[field]); if (out.length === n) break; } }
  return out;
}
function buildSession(u, items) {
  if (u && items.length < 8) { const prev = ALL.filter(x => U.findIndex(z => z.id === x.u) < U.indexOf(u)); items = items.concat(shuffle(prev.length >= 8 ? prev : ALL).slice(0, 10 - items.length)); }
  const pool = items.length >= 6 ? items : items.concat(shuffle(ALL).slice(0, 12));
  const qs = [];
  if (u) {
    shuffle(u.quiz).slice(0, 8).forEach(q => qs.push({ k: 'mc', label: 'Choose the right answer', prompt: q.q, sub: q.en, opts: shuffle(q.o), ans: q.o[0], ex: q.x, audio: q.a }));
    shuffle(u.pairs).slice(0, 5).forEach(p => { const a = p[Math.random() * p.length | 0]; qs.push({ k: 'listen', label: 'Which word do you hear?', audio: a, opts: p, ans: a }); });
  }
  const want = Math.max(6, 15 - qs.length);
  shuffle(items).slice(0, want).forEach((it, j) => {
    const words = it.pl.match(WORD) || [], t = j % 5;
    if (t === 3 && words.length >= 3 && words.length <= 7) {
      const extra = shuffle(ALL.flatMap(x => x.pl.match(WORD) || [])).filter(w => !words.includes(w) && !/^pan/i.test(w)).slice(0, 2);
      qs.push({ k: 'build', label: 'Build the sentence', prompt: it.en, tiles: shuffle(words.concat(extra)), ans: words.join(' '), audio: it.pl, item: it });
    } else if (t === 0 && has(it.pl)) qs.push({ k: 'listen', label: 'What does this mean?', audio: it.pl, opts: shuffle([it.en, ...distract(pool, it, 'en', 2)]), ans: it.en, item: it, show: it.pl });
    else if (t === 1 || t === 3) qs.push({ k: 'mc', label: 'How do you say it?', prompt: it.en, opts: shuffle([it.pl, ...distract(pool, it, 'pl', 2)]), ans: it.pl, audio: it.pl, item: it });
    else if (t === 4) qs.push({ k: 'say', label: 'Say it out loud', item: it });
    else qs.push({ k: 'mc', label: 'What does this mean?', prompt: it.pl, playPrompt: it.pl, opts: shuffle([it.en, ...distract(pool, it, 'en', 2)]), ans: it.en, item: it });
  });
  return { u: u ? u.id : null, qs: shuffle(qs), i: 0, right: 0, total: 0, redo: [] };
}
function startUnitQuiz(id) { const u = UBY[id]; sess = buildSession(u, unitItems(u)); go({ name: 'quiz' }); }
function vQuiz() {
  if (!sess) return go({ name: 'home' }, false);
  const q = sess.qs[sess.i]; sess.sel = null; sess.built = []; sess.answered = false;
  let body = `<div class="q">${q.label}</div>`;
  if (q.k === 'listen') body += `<button class="big-play" data-p="${esc(q.audio)}">🔊</button><div class="mini"><button data-p="${esc(q.audio)}" data-s="0.5">🐢 ½</button><button data-p="${esc(q.audio)}" data-s="0.25">🐌 ¼</button></div>`;
  if (q.k === 'mc') body += `<div class="prompt">${q.playPrompt ? `<button class="chip" style="font-size:24px" data-k="${esc(q.playPrompt)}">${esc(q.prompt)}</button>` : esc(q.prompt)}</div>${q.sub ? `<p class="sub">${esc(q.sub)}</p>` : ''}`;
  if (q.k === 'listen' || q.k === 'mc') body += q.opts.map((o, j) => `<button class="opt" data-opt="${j}">${esc(o)}</button>`).join('');
  if (q.k === 'build') body += `<div class="prompt">${esc(q.prompt)}</div><div class="tiles ans" id="ans"></div><div class="tiles" id="bank">${q.tiles.map((t, j) => `<button class="tile" data-tile="${j}">${esc(t)}</button>`).join('')}</div>`;
  if (q.k === 'say') body += `<div class="flash"><div class="w">${esc(q.item.pl)}</div><p class="sub">${esc(q.item.en)}</p><p class="legend">Say it out loud first. Then reveal.</p></div><div id="rev"></div>`;
  const foot = `<div class="pager"><div>${q.k === 'say' ? `<button class="btn" data-act="sayreveal">Reveal how to say it</button>` : `<button class="btn" data-act="check" disabled id="chk">Check</button>`}</div></div>`;
  shell(`<div class="pbar"><i style="width:${sess.i / sess.qs.length * 100}%"></i></div>`, body + '<div style="height:120px"></div>', { back: true, foot });
  $('.speed').style.display = 'none';
  if (q.k === 'listen') setTimeout(() => play(q.audio, 1), 250);
}
function check() {
  const q = sess.qs[sess.i]; if (sess.answered) return; let ok;
  if (q.k === 'build') { const srt = a => a.map(x => x.toLowerCase()).sort().join(' '); ok = srt(sess.built.map(j => q.tiles[j])) === srt(q.ans.split(' ')); }
  else ok = q.opts[sess.sel] === q.ans;
  finishQ(ok);
}
function finishQ(ok) {
  const q = sess.qs[sess.i]; sess.answered = true; sess.total++; if (ok) sess.right++;
  document.querySelectorAll('.opt').forEach((b, j) => { if (q.opts[j] === q.ans) b.classList.add('ok'); else if (j === sess.sel) b.classList.add('no'); });
  beep(ok);
  if (q.item) { const k = q.item.pl; if (ok) { if (S.missed[k]) { S.missed[k]--; if (S.missed[k] <= 0) delete S.missed[k]; } } else S.missed[k] = 2; }
  if (!ok && !q.redone) sess.redo.push(Object.assign({}, q, { redone: true }));
  const pl = q.audio || (q.item && q.item.pl) || '';
  const pr = pl && D.pron[norm(pl)];
  const ans = q.k === 'build' ? q.ans : q.ans;
  $('.pager').outerHTML = `<div class="fb ${ok ? 'ok' : 'no'}"><div><h4>${ok ? ['Świetnie!', 'Dobrze!', 'Brawo!', 'Super!'][Math.random() * 4 | 0] : 'Not quite'}</h4>
  ${ok ? '' : `<p><b>Answer:</b> ${esc(ans)}</p>`}${q.show ? `<p><b>${esc(q.show)}</b></p>` : ''}${q.ex ? `<p>${esc(q.ex)}</p>` : ''}
  ${pl && has(pl) ? `<p><button class="chip" data-k="${esc(pl)}">🔊 ${esc(pl)}</button> ${pr ? `<span class="legend">${esc(pr[1])}</span>` : ''}</p>` : ''}
  <button class="btn ${ok ? 'green' : ''}" data-act="cont">Continue</button></div></div>`;
  if (pl && has(pl) && q.k !== 'listen') setTimeout(() => play(pl, 1), 350);
  save();
}
function cont() {
  sess.i++;
  if (sess.i >= sess.qs.length && sess.redo.length) { sess.qs = sess.qs.concat(sess.redo); sess.redo = []; }
  if (sess.i >= sess.qs.length) {
    const pct = Math.round(sess.right / Math.max(1, sess.total) * 100), xp = 10 + sess.right * 2;
    S.xp += xp; if (sess.u) S.done[sess.u] = Math.max(S.done[sess.u] || 0, pct); save();
    view = { name: 'done', pct, xp, u: sess.u }; history.replaceState(view, ''); sess = null; render();
  } else render();
}
function vDone() {
  const idx = U.findIndex(u => u.id === view.u), next = U[idx + 1];
  shell('Done', `<div class="center"><div class="done-emoji">${view.pct >= 80 ? '🎉' : '💪'}</div><h2>${view.pct >= 80 ? 'Brawo!' : 'Dobra robota!'}</h2><p class="sub">${view.pct}% correct · +${view.xp} XP</p></div>
  ${next ? `<button class="btn" data-unit="${next.id}">Next: ${esc(next.title)}</button>` : ''}<button class="btn ghost" data-tab="say">🗣️ Play Say It</button><button class="btn ghost" data-tab="home">Home</button>`);
}

/* ---------- Say It game ---------- */
const hard = w => (w.toLowerCase().match(/szcz|sz|cz|rz|dż|dź|dz|ch|ś|ć|ź|ż|ń|ł|ą|ę|si|ci|zi|ni/g) || []).length + (/[bcdfghjklłmnńprsśtwzźż]{4}/i.test(w) ? 2 : 0);
const GW = ALL.filter(b => (b.pl.match(WORD) || []).length <= 2 && !/[?]/.test(b.pl));
const LV = [['Warm-up', GW.filter(b => hard(b.pl) <= 1)], ['Tricky', GW.filter(b => hard(b.pl) === 2)], ['Hard', GW.filter(b => hard(b.pl) >= 3 && hard(b.pl) <= 4)], ['Monster', GW.filter(b => hard(b.pl) >= 5)], ['Cities & food', unitItems(UBY.s10)], ['Phrases', ALL.filter(b => b.u[0] === 'p' && (b.pl.match(WORD) || []).length >= 3)]];
let gym = { lv: 0, q: [], cur: null, rev: false, n: 0 };
function gymNext() { if (!gym.q.length) gym.q = shuffle(LV[gym.lv][1]); gym.cur = gym.q.pop(); gym.rev = false; }
function vSay() {
  tab = 'say'; if (!gym.cur) gymNext();
  const b = gym.cur, k = norm(b.pl), pr = D.pron[k] || ['', ''];
  const tips = TIPS.filter(t => t[0].test(k)).slice(0, 4);
  let h = `<div class="lvl">${LV.map((l, i) => `<button class="pill ${gym.lv === i ? 'on' : ''}" data-lv="${i}">${l[0]} <small>${l[1].length}</small></button>`).join('')}</div>
  <div class="card"><div class="flash" ${gym.rev ? 'style="min-height:110px"' : ''}><div class="w">${esc(b.pl)}</div><p class="sub">${esc(b.en)}</p>${gym.rev ? '' : '<p class="legend">1. Say it out loud. 2. Reveal. 3. Copy the slow voice.</p>'}</div>`;
  if (gym.rev) h += `<div class="lbl">Say it like</div><div class="resp">${respHTML(pr[1])}</div><div class="lbl">IPA</div><div class="ipa">/${esc(pr[0])}/</div>
  <div class="plays"><button data-p="${esc(b.pl)}" data-s="0.25">🐌 Quarter</button><button data-p="${esc(b.pl)}" data-s="0.5">🐢 Half</button><button data-p="${esc(b.pl)}" data-s="1">▶ Normal</button></div>
  <div class="row2" style="margin-bottom:12px"><button class="btn ghost" data-act="gymagain">🔁 Again later</button><button class="btn green" data-act="gymok">✅ Nailed it</button></div>
  ${tips.map(t => `<div class="tip"><b>${t[1]}</b> — ${t[2]}</div>`).join('')}<div class="legend">sh' ch' zh' j' = soft, smiling · ⁿ = nasal · kh = rough h · <button class="chip" data-info="${esc(b.pl)}" data-en="${esc(b.en)}">more</button></div>`;
  h += `</div>`;
  h += gym.rev ? '' : `<button class="btn" data-act="gymreveal">Reveal how to say it</button><button class="btn ghost" data-p="${esc(b.pl)}" data-s="1">🔊 Just let me hear it</button>`;
  h += `<p class="legend center" style="margin-top:14px">Nailed ${S.gym.ok} · marked again ${S.gym.again}</p>`;
  shell('Say it', h, { keep: gym.rev });
  $('.speed').style.display = 'none';
}

/* ---------- Ear trainer ---------- */
const PAIRS = U.flatMap(u => u.pairs);
let ear = { cur: null, ans: null, picked: null };
function earNext() { let c; do { c = PAIRS[Math.random() * PAIRS.length | 0]; } while (c === ear.cur && PAIRS.length > 1); ear.cur = c; ear.ans = ear.cur[Math.random() * ear.cur.length | 0]; ear.picked = null; }
function vEar() {
  tab = 'ear'; if (!ear.cur) earNext();
  const d = ear.picked != null;
  let h = `<div class="card center"><div class="q">Which word do you hear?</div><button class="big-play" data-p="${esc(ear.ans)}" data-s="1">🔊</button>
  <div class="mini"><button data-p="${esc(ear.ans)}" data-s="0.5">🐢 ½</button><button data-p="${esc(ear.ans)}" data-s="0.25">🐌 ¼</button></div>
  ${ear.cur.map((w, i) => `<button class="opt ${d ? (w === ear.ans ? 'ok' : (i === ear.picked ? 'no' : '')) : ''}" data-ear="${i}">${esc(w)} ${d ? `<span class="legend">${esc((D.pron[norm(w)] || ['', ''])[1])}</span>` : ''}</button>`).join('')}
  ${d ? `<p class="legend">Tap each to compare:</p><div>${ear.cur.map(w => `<button class="chip" data-k="${esc(w)}">${esc(w)}</button>`).join(' ')}</div><button class="btn" data-act="earnext">Next</button>` : ''}</div>
  <p class="legend center" style="margin-top:14px">Score ${S.ear.ok} / ${S.ear.n}${S.ear.n ? ' · ' + Math.round(S.ear.ok / S.ear.n * 100) + '%' : ''}</p>
  <p class="legend">These are minimal pairs: words that differ by one sound. Training your ear on them is the fastest way to fix your own pronunciation.</p>`;
  shell('Ear training', h, { keep: d });
  $('.speed').style.display = 'none';
  if (!d) setTimeout(() => play(ear.ans, 1), 300);
}

/* ---------- Look up ---------- */
const CHART = [['a', 'tak', 'ah'], ['e', 'ten', 'eh'], ['i', 'wino', 'ee'], ['o', 'to', 'oh'], ['u', 'tu', 'oo'], ['ó', 'góra', 'oo'], ['y', 'ty', 'ih'], ['ą', 'są', 'nasal o'], ['ę', 'język', 'nasal e'], ['w', 'woda', 'v'], ['ł', 'mały', 'w'], ['j', 'ja', 'y'], ['c', 'co', 'ts'], ['ch', 'chleb', 'kh'], ['h', 'hotel', 'kh'], ['r', 'rok', 'tap r'], ['sz', 'szum', 'sh'], ['ż', 'żaba', 'zh'], ['rz', 'rzeka', 'zh'], ['cz', 'czas', 'ch'], ['dż', 'dżem', 'j'], ['ś', 'środa', "sh'"], ['ź', 'źle', "zh'"], ['ć', 'być', "ch'"], ['dź', 'idź', "j'"], ['ń', 'koń', 'ny'], ['si', 'siedem', "sh'"], ['zi', 'zielony', "zh'"], ['ci', 'ciepło', "ch'"], ['dzi', 'dzień', "j'"], ['ni', 'nie', 'ny'], ['dz', 'dzwon', 'dz'], ['szcz', 'barszcz', 'shch'], ['prz', 'przepraszam', 'psh'], ['trz', 'trzy', 'tsh'], ['krz', 'krzesło', 'ksh'], ['chrz', 'chrzan', 'khsh']];
let lookQ = '';
function lookResults() {
  const q = lookQ.trim().toLowerCase(); if (q.length < 2) return '';
  const strip = s => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/ł/g, 'l');
  const seen = new Set(), r = ALL.filter(b => { if (seen.has(b.pl)) return false; const m = strip(b.pl).includes(strip(q)) || b.en.toLowerCase().includes(q); if (m) seen.add(b.pl); return m; }).slice(0, 40);
  return r.length ? r.map(itemHTML).join('') : '<p class="legend">Nothing found. Try an English word like "ticket" or "coffee".</p>';
}
function vLook() {
  tab = 'look';
  shell('Look up', `<input class="search" id="q" placeholder="Search English or Polish…" value="${esc(lookQ)}" autocomplete="off"><div id="res">${lookResults()}</div>
  <h3 class="sec">Sound chart: tap a spelling</h3><div class="grid">${CHART.map((c, i) => `<button data-chart="${i}">${c[0]}<small>${c[2]}</small></button>`).join('')}</div>
  <p class="legend" style="margin-top:12px">Small text shows the English-style sound. Apostrophe = soft (smile). Tap a tile to hear an example and see tips.</p>`);
}

/* ---------- events ---------- */
let pressT = null, longFired = false;
document.addEventListener('pointerdown', e => { const c = e.target.closest('.chip[data-k]'); longFired = false; if (c) pressT = setTimeout(() => { longFired = true; openSheet(c.dataset.k, ''); }, 480); });
['pointerup', 'pointercancel', 'pointermove'].forEach(ev => document.addEventListener(ev, e => { if (ev !== 'pointermove' || Math.abs(e.movementY) > 3) clearTimeout(pressT); }));
document.addEventListener('contextmenu', e => { if (e.target.closest('.chip')) e.preventDefault(); });
document.addEventListener('input', e => { if (e.target.id === 'q') { lookQ = e.target.value; $('#res').innerHTML = lookResults(); } });
document.addEventListener('click', e => {
  const t = e.target; let b;
  if (longFired) { longFired = false; return; }
  if ((b = t.closest('[data-info]'))) { e.stopPropagation(); const par = b.dataset.parent; openSheet(b.dataset.info, b.dataset.en || '', '', par ? [par, b.dataset.pen] : null); if (par) play(b.dataset.info, 0.5); return; }
  if ((b = t.closest('[data-p]'))) { play(b.dataset.p, +(b.dataset.s || 1), b.classList.contains('big-play') ? null : b); return; }
  if ((b = t.closest('.chip[data-k]'))) { if (!play(b.dataset.k, null, b) && !A.err && A.ready) openSheet(b.dataset.k, ''); return; }
  if ((b = t.closest('.item[data-k]'))) { play(b.dataset.k, null, b); return; }
  if ((b = t.closest('[data-speed]'))) { S.speed = +b.dataset.speed; save(); document.querySelectorAll('[data-speed]').forEach(x => x.classList.toggle('on', x.dataset.speed == S.speed)); toast(S.speed === 1 ? 'Normal speed' : S.speed === 0.5 ? 'Half speed' : 'Quarter speed'); return; }
  if ((b = t.closest('[data-tab]'))) { tab = b.dataset.tab; go({ name: tab }); return; }
  if ((b = t.closest('[data-unit]'))) { tab = 'home'; go({ name: 'unit', id: b.dataset.unit, i: S.done[b.dataset.unit] ? 0 : (S.card[b.dataset.unit] || 0) }); return; }
  if ((b = t.closest('[data-opt]'))) { if (sess.answered) return; sess.sel = +b.dataset.opt; document.querySelectorAll('.opt').forEach(o => o.classList.toggle('sel', o === b)); $('#chk').disabled = false; return; }
  if ((b = t.closest('[data-tile]'))) {
    if (sess.answered) return; const j = +b.dataset.tile, q = sess.qs[sess.i];
    if (b.parentElement.id === 'bank') { if (b.classList.contains('used')) return; b.classList.add('used'); sess.built.push(j); } else { sess.built = sess.built.filter(x => x !== j); $(`#bank [data-tile="${j}"]`).classList.remove('used'); }
    $('#ans').innerHTML = sess.built.map(x => `<button class="tile" data-tile="${x}">${esc(q.tiles[x])}</button>`).join(''); $('#chk').disabled = !sess.built.length; if (has(q.tiles[j]) && b.parentElement.id !== 'ans') play(q.tiles[j], 1); return;
  }
  if ((b = t.closest('[data-lv]'))) { gym.lv = +b.dataset.lv; gym.q = []; gymNext(); render(); return; }
  if ((b = t.closest('[data-ear]'))) { if (ear.picked != null) return; ear.picked = +b.dataset.ear; const ok = ear.cur[ear.picked] === ear.ans; S.ear.n++; if (ok) S.ear.ok++; save(); beep(ok); render(); return; }
  if ((b = t.closest('[data-chart]'))) { const c = CHART[+b.dataset.chart]; openSheet(c[1], '', `<b>${c[0]}</b> sounds like <b>${esc(c[2])}</b>. Example word below.`); play(c[1], 0.5); return; }
  if ((b = t.closest('[data-act]'))) {
    const a = b.dataset.act;
    if (a === 'langmenu') { closeSheet(); document.body.insertAdjacentHTML('beforeend', `<div class="sheetbg" data-act="closesheet"><div class="sheet"><button class="x" data-act="closesheet">✕</button><div class="lbl">Choose a course</div>${LANGS.map((l, i) => `<a class="btn ${i === CUR ? '' : 'ghost'}" style="text-decoration:none" href="${l[3]}">${l[0]} ${l[1]} · ${l[2]}${i === CUR ? ' ✓' : ''}</a>`).join('')}</div></div>`); return; }
    if (a === 'closesheet') { if (t === b || t.closest('.x')) closeSheet(); }
    else if (a === 'back') { if (view.name === 'quiz' && sess && sess.total && !confirm('Leave this practice?')) return; history.back(); }
    else if (a === 'next') { view.i = (view.i || 0) + 1; history.replaceState(view, ''); render(); }
    else if (a === 'prev') { view.i--; history.replaceState(view, ''); render(); }
    else if (a === 'practice') startUnitQuiz(view.id);
    else if (a === 'check') check();
    else if (a === 'cont') cont();
    else if (a === 'sayreveal') { const q = sess.qs[sess.i], pr = D.pron[norm(q.item.pl)] || ['', '']; $('#rev').innerHTML = `<div class="card"><div class="resp">${respHTML(pr[1])}</div><div class="ipa">/${esc(pr[0])}/</div><div class="plays"><button data-p="${esc(q.item.pl)}" data-s="0.25">🐌 Quarter</button><button data-p="${esc(q.item.pl)}" data-s="0.5">🐢 Half</button><button data-p="${esc(q.item.pl)}" data-s="1">▶ Normal</button></div></div>`; $('.pager').innerHTML = `<div><button class="btn ghost" data-act="sayno">Need practice</button><button class="btn green" data-act="sayyes">I said it right</button></div>`; play(q.item.pl, 0.5); }
    else if (a === 'sayyes' || a === 'sayno') { const ok = a === 'sayyes', q = sess.qs[sess.i]; sess.total++; if (ok) sess.right++; else { S.missed[q.item.pl] = 2; if (!q.redone) sess.redo.push(Object.assign({}, q, { redone: true })); } save(); cont(); }
    else if (a === 'gymreveal') { gym.rev = true; render(); play(gym.cur.pl, 0.5); }
    else if (a === 'gymok' || a === 'gymagain') { if (a === 'gymok') { S.gym.ok++; S.xp++; } else { S.gym.again++; gym.q.splice(Math.max(0, gym.q.length - 3), 0, gym.cur); } save(); gymNext(); render(); }
    else if (a === 'earnext') { earNext(); render(); }
    else if (a === 'review') { const items = ALL.filter(x => S.missed[x.pl]); const seen = new Set(); sess = buildSession(null, items.filter(x => !seen.has(x.pl) && seen.add(x.pl))); go({ name: 'quiz' }); }
    else if (a === 'hideintro') { S.seenIntro = true; save(); render(); }
    else if (a === 'hideok') { S.seenOk = true; save(); dlUpdate(); }
    else if (a === 'reset') { if (confirm('Erase all progress on this phone?')) { localStorage.removeItem('polski'); location.reload(); } }
  }
});

history.replaceState(view, '');
render();
loadAudio();
if ('serviceWorker' in navigator) { const had = !!navigator.serviceWorker.controller; let re = false; navigator.serviceWorker.addEventListener('controllerchange', () => { if (had && !re) { re = true; location.reload(); } }); navigator.serviceWorker.register('sw.js').then(r => r.update()).catch(() => { }); }
