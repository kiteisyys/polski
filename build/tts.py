import json, sys, os, wave, io, subprocess
from piper import PiperVoice, SynthesisConfig
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
part,nparts=int(sys.argv[1]),int(sys.argv[2])
L=json.load(open(ROOT+'/build/audio_list.json'))
voice=PiperVoice.load('/home/claude/dl/gosia/vits-piper-pl_PL-gosia-medium/pl_PL-gosia-medium.onnx')
out='/home/claude/audio'; os.makedirs(out+'/n',exist_ok=True); os.makedirs(out+'/s',exist_ok=True)
import hashlib
for i,(k,t) in enumerate(zip(L['keys'],L['text'])):
    if i%nparts!=part: continue
    h=hashlib.md5(k.encode()).hexdigest()[:12]
    if t[-1] not in '.!?': t=t+'.'
    for d,ls in (('n',1.0),('s',2.0)):
        f=f'{out}/{d}/{h}.ogg'
        if os.path.exists(f) and os.path.getsize(f)>200: continue
        buf=io.BytesIO()
        with wave.open(buf,'wb') as w: voice.synthesize_wav(t,w,syn_config=SynthesisConfig(length_scale=ls))
        subprocess.run(['ffmpeg','-loglevel','error','-y','-i','pipe:0','-af','apad=pad_dur=0.12','-c:a','libopus','-b:a','32k',f+'.tmp.ogg'],input=buf.getvalue(),check=True)
        os.replace(f+'.tmp.ogg',f)
print('done',part)
