"""ai/act takes -> vo/<id>.wav: trim, choose the best-fitting take, level. pick.py [id=take ...]"""
import sys,glob,json,subprocess,wave,re,numpy as np; sys.path.insert(0,'src'); from lines import LINES
force=dict(a.split('=') for a in sys.argv[1:]); src=open('src/shots.py',encoding='utf8').read(); L=[]; E={}; t=0
for m in re.finditer(r"@shot\('(\d+)',([\d.]+),[^\n]*",src):
    n=round(float(m[2])*24)/24
    for a,b in re.findall(r"\('([aulh]\d+)',([\d.]+)\)",m[0]): L.append((a,t+float(b))); E[a]=t+n
    t+=n
slot={a:min(E[a]+.25,(L[k+1][1] if k+1<len(L) else 1e9))-s for k,(a,s) in enumerate(L)}
def rd(f): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-af','highpass=f=70,aresample=48000','-ac','1','-f','f32le','-'],capture_output=True,check=True).stdout,'<f4').copy()
def trim(y):
    w=480; e=np.sqrt((y[:len(y)//w*w].reshape(-1,w)**2).mean(1)); on=np.nonzero(e>e.max()*.035)[0]; a=max(0,on[0]-4)*w; b=min(len(y),(on[-1]+14)*w); y=y[a:b].copy(); k=min(len(y)//4,2400); y[:240]*=np.linspace(0,1,240); y[-k:]*=np.linspace(1,0,k); return y
import os
H=json.load(open('ai/hear.json',encoding='utf8')); norm=lambda s:re.sub(r'\s+','',re.sub(r'[^a-zåäö]','',s.lower()))
def cer(a,b):
    p=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        q=[i]
        for j,y in enumerate(b,1): q.append(min(p[j]+1,q[-1]+1,p[j-1]+(x!=y)))
        p=q
    return p[-1]/max(1,len(a))
D={}; bad=[]; ch={}
for i,who,fi,en,_ in LINES:
    T=[]
    for f in sorted(glob.glob(f'ai/alt/{i}_b*.wav' if i in('h7','h2','h3','l3') or i[0]=='a' and i!='a8' else f'ai/take/{i}_*.wav')):
        y=trim(rd(f)); d=len(y)/48000; want=.35+len(fi)*(.075 if who in('aino',) else .085); g=f.replace('\\','/'); h=H.get(g+str(os.path.getmtime(f))); e=1 if h is None else cer(norm(fi),norm(h)); T.append((6*e+.7*abs(np.log(d/want))+4*max(0,d-slot[i]),d,f,y,e))
    if not T: bad.append(i); continue
    c=next(x for x in T if x[2].endswith(f'_{force[i]}.wav')) if i in force else min(T,key=lambda x:x[0]); _,d,f,y,e=c; ch[i]=[f.replace('\\','/'),round(e,2)]; sp=1.
    if d>slot[i]:
        sp=min(1.18,d/slot[i]); y=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-f','f32le','-ar','48000','-ac','1','-i','-','-af',f'atempo={sp:.3f}','-f','f32le','-'],input=y.astype('<f4').tobytes(),capture_output=True,check=True).stdout,'<f4').copy()
    a=np.abs(y); r=np.sqrt((y[a>a.max()*.05]**2).mean()); y=np.tanh(y*(.16/r)*1.0)*.95; w=wave.open(f'vo/{i}.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes((np.clip(y,-1,1)*32000).astype('<i2').tobytes()); w.close(); D[i]=len(y)/48000
    print(i.ljust(4),'take',f[-6:-4],f'misheard {100*e:.0f}%',f'{D[i]:.2f}s of {slot[i]:.2f}s slot',f'speed x{sp:.2f}' if sp>1 else '','TOO LONG' if D[i]>slot[i]+.05 else '','| takes',[(round(x[1],2),round(x[4],2)) for x in T])
json.dump(ch,open('ai/chosen.json','w'))
if not bad: json.dump(D,open('vo/dur.json','w')); print('ALL LINES READY')
else: print('missing',bad)
