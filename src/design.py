"""designs original synthetic voices from descriptions (no real person). design.py name ..."""
import sys,os,time; os.environ['HF_HUB_OFFLINE']='1'
import types,importlib.machinery as im
def stub(k): m=types.ModuleType(k); m.__spec__=im.ModuleSpec(k,None); sys.modules[k]=m
import transformers   # looks for onnxruntime itself, so it goes first
from transformers import AutoModel,AutoProcessor,AutoConfig
stub('sox'); stub('onnxruntime')   # only the unused 25 Hz tokenizer wants these
import torch,soundfile as sf,numpy as np
from qwen_tts import Qwen3TTSModel
G='A real 8-year-old girl, small light bright natural child voice, animated feature film acting, close studio microphone, clean. '
D='A calm young woman-like androgynous guardian spirit voice, warm, low, noble and gentle, animated feature film acting, clean studio recording. '
U='A 72-year-old grandfather, deep warm slightly hoarse gentle voice with a smile, unhurried, animated feature film acting, clean studio recording. '
L='An ancient forest spirit king, very deep resonant slow male voice, cold, elegant and unsettling, breathy, animated feature film acting, clean studio recording. '
J,I='Japanese','Italian'
V={
'aino_happy':(J,G+'Laughing, playful and excited, playing outdoors.','ねえ、見て見て!すごいよ、早くおいで!あはは、やったあ!今日はとっても楽しいね、もう一回やろう!'),
'aino_wonder':(J,G+'Hushed whispering wonder, curious, looking up at the night sky, a little uneasy.','わあ、きれい。ねえ、あれは何かな。どうして止まったの?ふしぎだね、こんなの、はじめて見たよ。'),
'aino_scared':(J,G+'Terrified, screaming for help, voice breaking, breathless panic.','いやだ!助けて!落ちちゃう!お願い、早く来て!こわいよ、手をはなさないで!'),
'aino_sad':(J,G+'Heartbroken, holding back tears, trembling quiet voice, small sobs.','ちがうよ。そんなの、うそだよ。だって、ずっといっしょにいたもん。ずっと、友だちだもん。'),
'aino_it':(I,G+'Laughing, playful and excited, playing outdoors.','Guarda, guarda! Dai, vieni qui, corri! Che bello, oggi è una giornata bellissima, giochiamo ancora un po, ti prego!'),
'halla_calm':(J,D+'Quiet, serious, hiding a deep feeling, controlled.','長い旅だった。夜は静かだが、私は恐れない。そばにいなさい。必ず、私が守る。'),
'halla_fierce':(J,D+'Defiant, powerful heroic battle cry, proud and full of love.','私は、もう誰の命令も聞かない!この子は私が守る!さあ、つかまって!行くよ!'),
'ukki_warm':(J,U+'Cheerful, calling the children in from the yard.','おーい、ご飯だよ。二人とも、早く入っておいで。もうすぐ暗くなるぞ。あったかいスープもあるからな。'),
'ukki_secret':(J,U+'Dry, sly, low and secretive, a tiny pause and hidden amusement.','ふむ。特に変わったことは、何もないよ。ええ、いつもどおり、静かなものです。'),
'leader_cold':(J,L+'Slow, polite, menacing welcome.','よく戻ってきた。長いあいだ、待っていたのだ。さあ、その子を、こちらへ渡しなさい。'),
'leader_angry':(J,L+'Furious thunderous shout, commanding.','待て!裏切るつもりか!許さぬぞ!戻れ、今すぐ戻るのだ!')}
if __name__=='__main__':
    import faulthandler; faulthandler.dump_traceback_later(28,repeat=True) if os.environ.get("DBG") else None
    t=time.time(); m=Qwen3TTSModel.from_pretrained('ai/models/qwen',device_map='cuda:0',dtype=torch.float16 if os.environ.get('FP16') else torch.bfloat16,attn_implementation='sdpa',low_cpu_mem_usage=True); print('LOADED',round(time.time()-t),torch.cuda.memory_allocated()/1e9,flush=True)
    for k in sys.argv[1:] or V:
        lang,ins,txt=V[k]; t=time.time(); torch.manual_seed(7)
        w,sr=m.generate_voice_design(text=txt,language=lang,instruct=ins,max_new_tokens=170); w=np.asarray(w[0]); sf.write(f'ai/ref2/{k}.wav',w,sr); print('REF',k,round(len(w)/sr,2),'s audio in',round(time.time()-t),'peak',round(float(np.abs(w).max()),2),flush=True)
    print('DESIGN DONE')
