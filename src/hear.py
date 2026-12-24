"""pronunciation check: Whisper writes down what it hears; compare with the script. hear.py file=text|file..."""
import sys,os,glob,re,json; sys.path.insert(0,'src'); os.environ['HF_HUB_OFFLINE']='1'
import torch,librosa; from transformers import WhisperForConditionalGeneration as W,WhisperProcessor as P
from lines import LINES; X={l[0]:l[2] for l in LINES}; d='ai/models/whisper'; dev=os.environ.get('DEV','cuda'); dt=torch.float16 if dev=='cuda' else torch.float32
def norm(s): return re.sub(r'\s+',' ',re.sub(r'[^a-zåäö ]','',s.lower().replace('-',' '))).strip()
def cer(a,b):
    p=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        q=[i]
        for j,y in enumerate(b,1): q.append(min(p[j]+1,q[-1]+1,p[j-1]+(x!=y)))
        p=q
    return p[-1]/max(1,len(a))
if __name__=='__main__':
    m=W.from_pretrained(d,dtype=dt,low_cpu_mem_usage=True).to(dev).eval(); pr=P.from_pretrained(d); R=json.load(open('ai/hear.json',encoding='utf8')) if os.path.exists('ai/hear.json') else {}
    for f in sorted(x for a in sys.argv[1:] for x in glob.glob(a)):
        f=f.replace('\\','/'); k=f+str(os.path.getmtime(f)); want=json.load(open('ai/reftext.json',encoding='utf8')).get(os.path.basename(f).split('_')[0],'') if 'ref3' in f else X[os.path.basename(f).split('_')[0]]
        if k not in R:
            y,_=librosa.load(f,sr=16000); x=pr(y,sampling_rate=16000,return_tensors='pt').input_features.to(dev,dt)
            with torch.no_grad(): o=m.generate(x,language='fi',task='transcribe',max_new_tokens=120)
            R[k]=pr.batch_decode(o,skip_special_tokens=True)[0].strip()
        print('HEAR',f.split('/',1)[1].ljust(20),f'errors {100*cer(norm(want),norm(R[k])):3.0f}%  "{R[k]}"',flush=True)
    json.dump(R,open('ai/hear.json','w',encoding='utf8'),ensure_ascii=False)
