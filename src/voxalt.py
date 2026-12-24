"""other ways to perform a line without an accent: b = continue from the Finnish sample itself, p = plain, no acting note"""
import sys; sys.path.insert(0,'src'); from vox import *
import json
def cont(m,who,text,f,seed,style=''):
    from voxcpm.core import VoxCPM; t=time.time(); torch.manual_seed(seed); p=VoxCPM.__new__(VoxCPM); p.tts_model=m; p.text_normalizer=None; p.denoiser=None; r=f'ai/ref3/{who}.wav'
    w=np.asarray(p.generate(text=style+text,prompt_wav_path=r,prompt_text=json.load(open('ai/reftext.json',encoding='utf8'))[who],reference_wav_path=r,cfg_value=2.0,inference_timesteps=10,max_len=100,retry_badcase=False)).squeeze(); sf.write(f,w,48000); print('VOX',f,round(len(w)/48000,2),round(time.time()-t,1),flush=True)
m=load(); print('LOADED',flush=True); X={l[0]:l for l in LINES}; os.makedirs('ai/alt',exist_ok=True); SH={'a1':'Halla! Ota kiinni!','a5':'Halla! Auta!'}
for i in sys.argv[1:]:
    for k in range(3): cont(m,X[i][1],X[i][2],f'ai/alt/{i}_b{k}.wav',70+k)
    for k in range(3): say(m,X[i][2],f'ai/alt/{i}_p{k}.wav',80+k,f'ai/ref3/{X[i][1]}.wav')
print('VOX DONE')
