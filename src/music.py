"""score cues with ACE-Step 1.5 turbo. music.py seeds cue ..."""
import sys,os,glob,time,json,shutil
os.environ.update(ACESTEP_CHECKPOINTS_DIR=os.path.abspath('ai/models/ace'),HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
sys.path.insert(0,glob.glob('ai/acecode/*/')[0])
import torch,transformers
o=transformers.AutoModel.from_pretrained.__func__
def fp(cls,*a,**k):
    k.pop('torch_dtype',None); k['dtype']=torch.float16; k['low_cpu_mem_usage']=True; return o(cls,*a,**k)
transformers.AutoModel.from_pretrained=classmethod(fp)
from acestep.handler import AceStepHandler
from acestep.inference import GenerationParams,GenerationConfig,generate_music
import gc
clean=lambda:(gc.collect(),torch.cuda.empty_cache())
_pre=AceStepHandler._vram_preflight_check
AceStepHandler._vram_preflight_check=lambda s,*a,**k:(clean(),print('  mem',round(torch.cuda.memory_allocated()/1e9,2),flush=True),None)[2]   # the card is small: free the cache, then let the run itself decide
AceStepHandler._ensure_models_present=lambda s,**k:None
B='cinematic orchestral film score, live symphony orchestra, warm analog 1980s recording, instrumental, '
CUES={ # seconds, bpm, key, description
'1_meadow':(34,104,'G Major',B+'playful pastoral summer theme, solo flute and clarinet melody, pizzicato strings, warm piano, light and joyful, animated family film'),
'2_stars':(22,72,'D Major',B+'sense of wonder under the night sky, celesta and harp arpeggios, soft high strings, tender piano melody swelling to a noble main theme'),
'3_abduction':(28,80,'D Minor',B+'dark suspense, low tremolo strings, ominous cellos and basses, eerie wordless female choir, rising tension, ending with a massive brass and timpani hit'),
'4_chase':(32,152,'D Minor',B+'urgent chase, driving taiko drums, fast staccato strings ostinato, bold french horns heroic melody, relentless energy'),
'5_ship':(50,60,'C Minor',B+'mysterious eerie suspense, glass harmonica, bowed vibraphone, sparse low piano notes, whispering choir, cold and otherworldly, slow'),
'6_betrayal':(36,63,'A Minor',B+'heartbreaking, solo cello lament with quiet piano and strings, sorrowful, intimate, slowly turning to resolve'),
'7_transform':(36,140,'D Major',B+'triumphant awakening, building strings and snare roll, explosive full brass fanfare, epic choir, soaring heroic theme'),
'8_flight':(36,132,'D Major',B+'soaring flight above the clouds, sweeping violins melody, galloping strings, bright french horns, cymbal swells, exhilarating and free'),
'9_dawn':(22,80,'G Major',B+'peaceful sunrise after a long night, solo piano and flute, warm strings, gentle, nostalgic, hopeful'),
'10_secret':(28,96,'E Minor',B+'mischievous mysterious twist, plucked double bass, bassoon, light pizzicato, celesta, sly and comic, then a warm final orchestral cadence with harp glissando')}
seeds=[int(x) for x in sys.argv[1].split(',')]; want=sys.argv[2:] or list(CUES); out='ai/music'; os.makedirs(out,exist_ok=True); t=time.time(); h=AceStepHandler()
print(h.initialize_service(project_root=os.path.abspath('ai'),config_path='acestep-v15-turbo',device='cuda',use_flash_attention=False,offload_to_cpu=True,offload_dit_to_cpu=False)); print('LOADED',round(time.time()-t),'s',torch.cuda.memory_allocated()/1e9,flush=True)
for c in want:
    d,bpm,key,cap=CUES[c]
    for s in seeds:
        if os.path.exists(f'{out}/{c}_{s}.wav'): continue
        clean(); t=time.time(); r=generate_music(h,None,GenerationParams(caption=cap,lyrics='[Instrumental]',instrumental=True,bpm=bpm,keyscale=key,timesignature='4',duration=float(d),inference_steps=8,shift=3.0,seed=s,thinking=False,use_cot_metas=False,use_cot_caption=False,use_cot_language=False),GenerationConfig(batch_size=1,use_random_seed=False,seeds=[s],audio_format='wav'),save_dir='ai/tmp/m')
        if not r.success: print('FAIL',c,str(r.error)[:600],flush=True); continue
        shutil.copy(r.audios[0]['path'],f'{out}/{c}_{s}.wav'); print('CUE',c,s,round(time.time()-t),'s',flush=True)
print('MUSIC DONE',flush=True)
