"""Finnish voices with VoxCPM2. vox.py design [name..] | vox.py lines N [id..]
design: original voices made from descriptions, speaking Finnish -> ai/ref3/<who>_<k>.wav
lines: each line in the chosen voice (ai/ref3/<who>.wav) with acting directions -> ai/take/<id>_v<k>.wav"""
import sys,os,json,time,glob; sys.path.insert(0,'src'); os.environ['HF_HUB_OFFLINE']='1'
import torch,numpy as np,soundfile as sf
from safetensors.torch import load_file
from voxcpm.model import voxcpm2 as M
from lines import LINES
torch.backends.cudnn.benchmark=False
WHO={
'aino':('An 8-year-old Finnish girl, small bright natural child voice, lively and warm','Halla, tule tänne! Katso, tuolla järvellä on kaksi joutsenta. Ukki sanoi, että huomenna mennään yhdessä metsään poimimaan mustikoita.'),
'ukki':('A 72-year-old Finnish grandfather, deep warm slightly hoarse voice, unhurried and kind','Istu tähän tulen ääreen, niin kerron sinulle vanhan tarinan. Siihen aikaan talvet olivat pitkiä, ja revontulet loimusivat joka yö.'),
'halla':('A calm adult Finnish woman, low noble gentle voice, quiet strength','Olen kulkenut pitkän matkan tähtien halki. Yö on hiljainen, mutta en pelkää. Pysy lähelläni, niin mikään ei satuta sinua.'),
'leader':('A very old man with an extremely deep, slow, resonant, cold and elegant voice, unsettling','Olemme odottaneet sinua kauan. Laivamme on hiljainen, ja tähdet ovat kaukana. Kukaan ei lähde täältä ilman minun lupaani.')}
ACT={'a1':'shouting happily, laughing, playful','a2':'calling back cheerfully','a3':'whispering in wonder','a4':'puzzled, quiet, uneasy','a5':'terrified, screaming for help','a6':'relieved and overjoyed','a7':'confused and worried','a8':'heartbroken, close to tears, quiet','a9':'panicked, screaming','a10':'curious and tender',
'u1':'calling loudly from the doorway, warm','u2':'shouting in alarm','u3':'calling warmly, cheerful','u4':'dry, low and secretive','h1':'cold, flat, controlled','h2':'calm, dangerous','h3':'warm, proud, resolute','h4':'defiant battle cry, powerful','h5':'urgent, shouting','h6':'soft and reassuring','h7':'deadpan',
'l1':'slow, polite, menacing','l2':'slow, commanding, cold','l3':'slow, suspicious','l4':'furious, shouting','l5':'slow, quiet, cold'}
def load(d='ai/models/vox',dev='cuda',dt='float16'):
    c=M.VoxCPMConfig.model_validate_json(open(d+'/config.json',encoding='utf8').read()); c.dtype=dt; c.max_length=1024; tk=M.LlamaTokenizerFast.from_pretrained(d); ac=getattr(c,'audio_vae_config',None)
    M.pick_runtime_dtype=lambda dev,x:dt
    va=M.AudioVAEV2(config=ac) if ac else M.AudioVAEV2(); old=torch.get_default_dtype()
    torch.set_default_dtype(torch.float16)
    with torch.device(dev): m=M.VoxCPM2Model(c,tk,va,None,device=dev)
    torch.set_default_dtype(old); m=m.to(dev).to(getattr(torch,dt)); m.audio_vae=m.audio_vae.to(torch.float32); seen=set()
    for f in sorted(glob.glob(d+'/model-*.safetensors')):
        s=load_file(f,device='cpu'); u=m.load_state_dict(s,strict=False); assert not u.unexpected_keys,u.unexpected_keys[:4]; seen|=set(s); del s
    v=torch.load(d+'/audiovae.pth',map_location='cpu',weights_only=True); v=v.get('state_dict',v); m.audio_vae.load_state_dict(v,strict=False); miss=[k for k in m.state_dict() if k not in seen and not k.startswith('audio_vae')]; print('not in file:',miss[:6],len(miss))
    return m.eval()
def say(m,text,f,seed,ref=None,cfg=2.0,steps=10):
    t=time.time(); torch.manual_seed(seed); from voxcpm.core import VoxCPM
    p=VoxCPM.__new__(VoxCPM); p.tts_model=m; p.text_normalizer=None; p.denoiser=None
    w=p.generate(text=text,reference_wav_path=ref,cfg_value=cfg,inference_timesteps=steps,max_len=260,retry_badcase=False); w=np.asarray(w).squeeze(); sr=getattr(m,'sample_rate',48000); sf.write(f,w,sr); print('VOX',os.path.basename(f),round(len(w)/sr,2),'s audio in',round(time.time()-t,1),'peak',round(float(np.abs(w).max()),2),flush=True)
if __name__=='__main__':
    t=time.time(); m=load(dt=os.environ.get('DT','float16')); print('LOADED',round(time.time()-t),round(torch.cuda.memory_allocated()/1e9,2),flush=True); os.makedirs('ai/ref3',exist_ok=True); os.makedirs('ai/take',exist_ok=True); X={l[0]:l for l in LINES}
    if sys.argv[1]=='design':
        for who in sys.argv[2:] or WHO:
            for k in range(3): say(m,f'({WHO[who][0]}){WHO[who][1]}',f'ai/ref3/{who}_{k}.wav',20+k)
    else:
        for i in sys.argv[3:] or list(X):
            for k in range(int(sys.argv[2])):
                f=f'ai/take/{i}_v{k}.wav'
                if not os.path.exists(f): say(m,f'({ACT[i]}){X[i][2]}',f,40+k,f'ai/ref3/{X[i][1]}.wav')
    print('VOX DONE')
