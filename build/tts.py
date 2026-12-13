import json, sys, os, wave, io, subprocess, re, hashlib
import numpy as np
from piper import PiperVoice, SynthesisConfig
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
part,nparts=int(sys.argv[1]),int(sys.argv[2]); LANG=sys.argv[3] if len(sys.argv)>3 else 'pl'
HU=LANG=='hu'; CS=LANG=='cs'
SUB={'hu':'/hu','cs':'/cs'}.get(LANG,'')
L=json.load(open(ROOT+SUB+'/audio_list.json'))
voice=PiperVoice.load('/home/claude/dl/jirka/vits-piper-cs_CZ-jirka-medium/cs_CZ-jirka-medium.onnx' if CS else '/home/claude/dl/berta/vits-piper-hu_HU-berta-medium/hu_HU-berta-medium.onnx' if HU else '/home/claude/dl/gosia/vits-piper-pl_PL-gosia-medium/pl_PL-gosia-medium.onnx')
out='/home/claude/audio_cs' if CS else '/home/claude/audio_hu' if HU else '/home/claude/audio'; os.makedirs(out+'/n',exist_ok=True); os.makedirs(out+'/s',exist_ok=True)
SAY={'széchenyi':'Szécsényi','unicum':'Unikum','wifi':'vifi','krystal':'Krisztál','krystalnak':'Krisztálnak'} if HU else {'wifi':'vifi','krystal':'Kristal'} if CS else {'menu':'meni','wifi':'łifi'}
EXTRA={'s':2,'ʃ':2,'ɕ':2,'f':2,'x':2,'z':1,'ʒ':1,'ʑ':1,'v':1}
if HU: EXTRA={'h':1}
if CS: EXTRA={'s':1,'ʃ':1,'f':1,'x':1,'ɦ':1,'h':1}
def synth(t,**kw):
    """Piper clips utterance-initial fricatives to ~20-40 ms. Repeating the first phoneme restores a natural onset."""
    out=[]
    for sent in voice.phonemize(t):
        sent=list(sent)
        if sent and sent[0] in EXTRA: sent=[sent[0]]*EXTRA[sent[0]]+sent
        a=np.asarray(voice.phoneme_ids_to_audio(voice.phonemes_to_ids(sent),SynthesisConfig(**kw))).flatten()
        if a.dtype!=np.int16: a=(np.clip(a,-1,1)*32767).astype(np.int16)
        out+=[a,np.zeros(int(22050*0.25),dtype=np.int16)]
    a=np.concatenate(out[:-1]); buf=io.BytesIO()
    with wave.open(buf,'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(22050); w.writeframes(a.tobytes())
    return buf.getvalue()
def soft_only(k):
    if HU or CS: return False
    if len(k.split())>2 or not re.search('ś|ć|ź|si|ci|zi',k): return False
    r=re.sub('dzi|dź|si|ci|zi|ś|ć|ź','',k)
    return not re.search('[szcż]',r)
def score(wav):
    """mean spectral centroid (Hz) of loud unvoiced frication frames x their share; soft sibilants should sit high"""
    w=wave.open(io.BytesIO(wav)); a=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)
    N=256; fr=[a[i:i+N] for i in range(0,len(a)-N,128)]
    if not fr: return 0
    f=np.fft.rfftfreq(N,1/22050); cs=[]; emax=max(float((x**2).sum()) for x in fr)+1
    for x in fr:
        sp=np.abs(np.fft.rfft(x*np.hanning(N)))**2; e=sp.sum()
        if e<emax*0.01: continue
        if sp[f>2000].sum()/e>0.7: cs.append((sp*f).sum()/e)
    if len(cs)<3: return 0
    return float(np.mean(cs))+min(len(cs),12)*40
for i,(k,t) in enumerate(zip(L['keys'],L['text'])):
    if i%nparts!=part: continue
    h=hashlib.md5(k.encode()).hexdigest()[:12]
    t=re.sub(r'\b('+'|'.join(SAY)+r')\b',lambda m:SAY[m.group(1).lower()],t,flags=re.I)
    if t[-1] not in '.!?': t=t+'.'
    for d,ls in (('n',1.1),('s',2.0)):
        f=f'{out}/{d}/{h}.ogg'
        if os.path.exists(f) and os.path.getsize(f)>200: continue
        if soft_only(k):
            cands=[synth(t,length_scale=ls,noise_scale=ns,noise_w_scale=nw) for ns,nw in ((0.667,0.8),(0.667,0.8),(0.5,0.8),(0.8,0.9),(0.4,0.6),(0.667,1.0))]
            sc=[score(c) for c in cands]; wav=cands[int(np.argmax(sc))]
            print('SOFT',d,k,[round(x) for x in sc],flush=True)
        else: wav=synth(t,length_scale=ls)
        subprocess.run(['ffmpeg','-loglevel','error','-y','-i','pipe:0','-af','adelay=160,apad=pad_dur=0.15','-c:a','libopus','-b:a','32k',f+'.tmp.ogg'],input=wav,check=True)
        os.replace(f+'.tmp.ogg',f)
print('done',part)
