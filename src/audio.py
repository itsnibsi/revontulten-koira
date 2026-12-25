import re,json,wave,sys; import numpy as np, functools; sys.path.insert(0,'src'); from lines import LINES
SR=48000; rng=np.random.default_rng(5); PART=sys.argv[1]; src=open('src/shots.py',encoding='utf8').read(); T={}; L=[]; t=0
for m in re.finditer(r"@shot\('(\d+)',([\d.]+),[^\n]*",src):
    T[m[1]]=t; L+=[(a,t+float(b)) for a,b in re.findall(r"\('([aulh]\d+)',([\d.]+)\)",m[0])]; t+=round(float(m[2])*24)/24
END=t; N=int((END+2.5)*SR); json.dump(dict(T=T,L=L,END=END),open('audio/time.json','w')); assert len(L)==len(LINES),(len(L),len(LINES))
def bus(): return np.zeros((2,N),'f4')
mus,sfx,vox=bus(),bus(),bus()
def put(b,x,t,g=1.,pan=0.):
    i=int(t*SR); 
    if i<0: x=x[-i:]; i=0
    n=min(len(x),N-i)
    if n>0: b[0,i:i+n]+=x[:n]*g*np.sqrt((1-pan)/2)*1.2; b[1,i:i+n]+=x[:n]*g*np.sqrt((1+pan)/2)*1.2
import subprocess
def rec(p,a=0,d=None,ch=1):
    c=['ffmpeg','-v','error','-ss',str(a)]+(['-t',str(d)] if d else [])+['-i',p,'-ac',str(ch),'-ar',str(SR),'-f','f32le','-']
    y=np.frombuffer(subprocess.run(c,capture_output=True,check=True).stdout,'<f4').astype('f8'); y=y.reshape(-1,ch).T if ch>1 else y
    return y/max(1e-6,np.abs(y).max())
def tt(d): return np.arange(int(d*SR))/SR
def env(n,a,r): e=np.ones(n); a=max(1,min(n,int(a*SR))); r=max(1,min(n,int(r*SR))); e[:a]*=np.linspace(0,1,a)**1.5; e[-r:]*=np.linspace(1,0,r)**1.5; return e
def filt(x,lo=0,hi=24000,s=1.): M=1<<int(np.ceil(np.log2(len(x)+64))); X=np.fft.rfft(x,M); f=np.fft.rfftfreq(M,1/SR); X*=1/(1+(f/hi)**(4*s)); X*=1/(1+(lo/np.maximum(f,1e-3))**(4*s)) if lo else 1; return np.fft.irfft(X,M)[:len(x)]
def noise(d,lo,hi): x=filt(rng.standard_normal(int(d*SR)),lo,hi); return x/np.abs(x).max()
f=lambda m:440*2**((m-69)/12)
def nn(s): k={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}[s[0]]; i=1; 
def note(s): k={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}[s[0]]; k+=s.count('#')-s.count('b'); return 12*(int(s[-1])+1)+k
TW=2*np.pi*np.arange(4097)/4096
def harm(m,d,H,vib=.004,det=(0,),at=.1,rel=.3,bright=None):
    x=tt(d); y=np.zeros(len(x)); H=[(k,a) for k,a in enumerate(H,1) if f(m)*k<15000]
    if bright is None: tabs=[(sum(a*np.sin(k*TW) for k,a in H),1.)]
    else: tabs=[(sum(a*np.sin(k*TW) for k,a in H if lo<=k<hi),np.minimum(1,x/(bright*(lo+hi)/2))) for lo,hi in((1,3),(3,6),(6,15)) if any(lo<=k<hi for k,a in H)]
    for q in det:
        ph=(np.cumsum(f(m)*2**(q/1200)*(1+vib*np.sin(2*np.pi*(5.1+q*.02)*x+q)*np.minimum(1,x/.5)))/SR+rng.random())%1*4096; i=ph.astype('i4'); fr=ph-i
        for tab,g in tabs: y+=(tab[i]*(1-fr)+tab[i+1]*fr)*g
    return y/len(det)**.5*env(len(x),at,rel)
@functools.lru_cache(None)
def strings(m,d,at=.18): return harm(m,d+.35,[.8/k**1.35 for k in range(1,15)],.004,(-9,-3,4,10),at,.4)*.16
@functools.lru_cache(None)
def brass(m,d): return harm(m,d+.12,[1/k**.95 for k in range(1,14)],.002,(-4,3),.04,.16,.018)*.15
@functools.lru_cache(None)
def flute(m,d): x=harm(m,d+.1,[1,.32,.12,.04],.006,(0,),.06,.15)*.2; return x+noise(d+.1,1500,6000)[:len(x)]*.008*env(len(x),.05,.1)
@functools.lru_cache(None)
def choir(m,d,at=.5): F=lambda h:np.exp(-((h-620)/260)**2)+.6*np.exp(-((h-1050)/250)**2)+.18*np.exp(-((h-2700)/500)**2)+.08; return harm(m,d+.6,[F(f(m)*k)/k**.35 for k in range(1,22)],.006,(-12,-5,3,9),at,.7)*.13
@functools.lru_cache(None)
def piano(m,d=2.5,v=1.):
    x=tt(d); y=sum(np.exp(-x*(1.1+.55*k)*(f(m)/300)**.4)*np.sin(2*np.pi*f(m)*k*np.sqrt(1+.0004*k*k)*x)/k**1.25*(.6+.4*v) for k in range(1,11)); y[:200]*=np.linspace(0,1,200); return (y*env(len(x),.001,.2)+np.r_[noise(.02,300,3000)*.05,np.zeros(max(0,len(x)-960))][:len(x)])*.24*v
@functools.lru_cache(None)
def cel(m,d=2.): x=tt(d); return (np.sin(2*np.pi*f(m)*x)*np.exp(-2.2*x)+.35*np.sin(2*np.pi*f(m)*4*x)*np.exp(-6*x)+.1*np.sin(2*np.pi*f(m)*9.2*x)*np.exp(-14*x))*.17
@functools.lru_cache(None)
def taiko(v=1.,p=62): x=tt(1.3); return (np.sin(2*np.pi*np.cumsum(p*(1+1.4*np.exp(-x*32)))/SR)*np.exp(-x*4.2)+noise(1.3,80,1800)*np.exp(-x*38)*.6)*.62*v
@functools.lru_cache(None)
def low(m,d,at=1.): return harm(m,d,[1,.55,.3,.2,.12,.08],.001,(-6,5),at,1.2)*.2
mel=[('A4',2),('D5',1),('E5',2),('F#5',1),('B4',3),('A4',3),('G4',2),('B4',1),('D5',2),('E5',1),('F#5',3),('E5',3),('A5',2),('F#5',1),('E5',2),('D5',1),('B4',2),('D5',1),('A4',3),('G4',1),('A4',1),('B4',1),('E5',2),('C#5',1),('D5',6)]
CH={'D':'D3 A3 D4 F#4','G':'G2 B3 D4 G4','Em':'E3 G3 B3 E4','A':'A2 A3 C#4 E4','F#m':'F#2 A3 C#4 F#4','Bm':'B2 B3 D4 F#4','Dm':'D3 A3 D4 F4','Bb':'Bb2 Bb3 D4 F4','Gm':'G2 Bb3 D4 G4','C':'C3 G3 C4 E4','F':'F2 A3 C4 F4','Am':'A2 A3 C4 E4','E':'E3 G#3 B3 E4','Eb':'Eb3 G3 Bb3 Eb4'}
ch=lambda c:[note(x) for x in CH[c].split()]
prog=['D','D','G','D','Em','G','D','A','D','F#m','G','D','Em','A','D','D']
def theme(t0,bt,ins,tr=0,g=1.,beats=48,pan=.0,start=0):
    b=0
    for n,d in mel:
        if start<=b<start+beats: put(mus,ins(note(n)+tr,d*bt),t0+(b-start)*bt,g,pan)
        b+=d
# ================= dialogue + mix
def rev(b,sec,wet,hi=6500):
    n=int(sec*SR); e=np.exp(-np.arange(n)/SR*6.2/sec); o=b.copy(); M=1<<int(np.ceil(np.log2(N+n)))
    for c in(0,1): ir=filt(rng.standard_normal(n),180,hi)*e; ir/=np.sqrt((ir**2).sum()); o[c]+=(np.fft.irfft(np.fft.rfft(b[c],M)*np.fft.rfft(ir,M),M)[:N]*wet).astype('f4')
    return o
if PART=='mus':
    # --- act 1: waltz
    bt=.545; z=T['01']+.7
    for i in range(11):
        c=ch(prog[i]); a=z+i*3*bt; put(mus,piano(c[0],2.6,.75),a,.8,-.2)
        for j in(1,2):
            for m in c[1:]: put(mus,piano(m,1.4,.45),a+j*bt+rng.random()*.01,.5,-.1)
        for m in c[1:3]: put(mus,strings(m,3*bt,.5),a,.26+.02*i,.35)
    theme(z,bt,flute,12,.85,33,.15); theme(z,bt,lambda m,d:piano(m,d+1.2,.8),0,.6,33,-.15)
    # title swell
    z=T['06']
    for i,(c,d) in enumerate([('Bm',2.3),('G',2.3),('Em',2.6)]):
        a=z+.3+sum((2.3,2.3,2.6)[:i])
        for m in ch(c): put(mus,strings(m,d),a,.55+.12*i,-.3); put(mus,choir(m+12,d),a,.4+.16*i,.3)
        put(mus,low(ch(c)[0]-12,d+.4,.4),a,.7)
    for i in range(22): put(mus,cel(note(['B5','D6','F#6','E6','A6'][i%5]),2.2),z+1.6+i*.24,.28+.01*i,np.sin(i)*.7)
    # night wonder
    z=T['07']+.3
    for i,n in enumerate(['E5','A5','B5','G#5','E5','F#5','B5','C#6']): put(mus,cel(note(n),2.8),z+i*.56,.6,np.sin(i*2)*.5)
    for m in('E3','B3','F#4'): put(mus,strings(note(m),8.4,1.6),z,.38)
    # dread
    z=T['08']+1.
    for i,m in enumerate(['C5','C#5','D5','F#5','G5']): put(mus,strings(note(m),4.8,2.6),z+i*.4,.2,(-1)**i*.6)
    z=T['09']
    put(mus,low(note('D1')+12,9.2,1.),z,1.3); put(mus,low(note('Eb2'),8.6,3),z+.5,.8)
    for i in range(8): put(mus,taiko(.35+.08*i,50),z+i*1.02,.8); put(mus,taiko(.2+.05*i,50),z+i*1.02+.23,.7)
    x=tt(5.4); put(mus,np.sin(2*np.pi*np.cumsum(110*2**(x/5.4*2.2))/SR)*.05*(x/5.4)**2+noise(5.4,300,5000)*.10*(x/5.4)**3,T['10'],1)
    for m in('D2','D3','A3','Bb3','Eb4'): put(mus,brass(note(m),2.6),T['10']+2.7,.75,.2); put(mus,choir(note(m)+12,2.6,.1),T['10']+2.7,.45,-.3)
    put(mus,taiko(1.5,46),T['10']+2.7,1.2)
    # --- abduction + chase
    def drive(a,b,q,chords,g,perc=1.,ost=True):
        n=int((b-a)/q); 
        for i in range(n):
            s=a+i*q; c=ch(chords[(i//16)%len(chords)]); 
            if ost: put(mus,strings(c[[0,2,1,2,3,2,1,2][i%8]]+12,q*.75,.015),s,.62*g,-.4+.1*(i%8)); put(mus,strings(c[[0,0,1,0,0,2,0,1][i%8]],q*.7,.015),s,.7*g,.35)
            if i%16==0:
                for m in c: put(mus,brass(m-12,q*5),s,.5*g,.25)
                put(mus,low(c[0]-12,q*16,.05),s,.8*g)
            if perc and i%8 in(0,3,6): put(mus,taiko(perc*(1 if i%8==0 else .65),58 if i%16<8 else 66),s,.9*g,-.2+.2*(i%3))
            if perc>.8 and i%2: put(mus,noise(.05,5000,12000)*np.exp(-tt(.05)*70),s,.07*g,.5)
    drive(T['11']+.35,T['13'],.125,['Dm','Bb','Gm','A'],.8,.75); 
    for m in('D3','F4','A4','D5'): put(mus,strings(note(m),T['15']-T['13']-1.4,.9),T['13']+.1,.4)
    for i,n in enumerate(['A4','D5','E5','F5']): put(mus,piano(note(n),2.4,.8),T['14']+.2+i*.62,.85)
    drive(T['15'],T['18']+2.4,.1045,['Dm','Dm','Bb','C','Dm','Gm','Bb','A'],1.,1.1)
    mm={'F#5':'F5','B4':'Bb4','C#5':'C5'}; b=0; bt=.33
    for n,d in mel:
        if b<42: q=note(mm.get(n,n)); put(mus,brass(q-12,d*bt),T['15']+1.6+b*bt,1.05,.1); put(mus,strings(q,d*bt,.05),T['15']+1.6+b*bt,.9,-.2)
        b+=d
    for m in('D4','A4','E5','G#5','D6'): put(mus,choir(note(m),2.6,1.4),T['18']+.3,.55)
    # --- inside
    z=T['19']; d=T['21']-z
    put(mus,low(note('C2'),d+1,1.5),z,1.); put(mus,low(note('F#2'),d,3.),z,.5)
    for i in range(int(d/.95)): put(mus,taiko(.33,44),z+i*.95,.75); put(mus,taiko(.22,44),z+i*.95+.2,.7)
    for i,n in enumerate(['C6','F#5','B5','F5','C6','Eb6']): put(mus,cel(note(n),3),z+.6+i*1.4,.42,(-1)**i*.7)
    for i,n in enumerate(['A4','D5','E5','F#5']): put(mus,cel(note(n)+12,2.4),T['20']+1.9+i*.5,.45)
    z=T['21']; put(mus,taiko(1.5,40),z+.6,1.3)
    for m in('C2','G2','Db3','G3','Ab3'): put(mus,brass(note(m),2.4),z+.6,.55); put(mus,choir(note(m)+(12 if m[-1]=='3' else 0),T['24']-z-1,1.5),z+.8,.42,.3)
    for i in range(int((T['24']-z-1.2)/.62)): put(mus,strings(note('C2')+12*(i%4==3)+(1 if i%8>5 else 0),.2,.01),z+1.4+i*.62,.95)
    z=T['24']; put(mus,low(note('D2'),8.3,.6),z,.8)
    for i,(n,q) in enumerate([('A4',0),('D5',1.2),('E5',1.8),('F5',2.4),('Bb4',3.9),('A4',5.1),('G4',6.2),('A4',7.2)]): put(mus,piano(note(n),3.2,.75),z+.4+q,.95)
    for c,q in(('Dm',0),('Bb',3.6),('Gm',5.7)):
        for m in ch(c): put(mus,strings(m,2.9,.8),z+.4+q,.3)
    z=T['26']; d=T['29']-z
    for i in range(int(d/.31)): put(mus,strings(note('D3')+[0,0,1,0,3,0,1,0][i%8],.18,.01),z+i*.31,.3+.75*i*.31/d,.1); 
    for i in range(int(d/1.24)): put(mus,taiko(.4+.5*i*1.24/d,50),z+i*1.24,.9)
    for i,n in enumerate(['D3','A3','D4','E4','F#4','A4','D5']): put(mus,strings(note(n),T['29']+2.5-T['27']-i*.45,1.6),T['27']+i*.45,.3); 
    # transformation -> flight
    z=T['29']; x=tt(2.7); put(mus,noise(2.7,400,9000)*(x/2.7)**3*.22,z,1); 
    for i in range(18): put(mus,taiko(.3+.05*i,60),z+2.7*(1-(1-i/18)**1.5),.8)
    z=T['29']+2.75; put(mus,taiko(1.8,42),z,1.5); BT=.40; dur=T['35']-z-.4; prog2=['D','D','G','D','Em','G','D','A','D','F#m','G','D','Em','A','D','D','Bm','G','D','A']
    nb=int(dur/(3*BT))
    for i in range(nb):
        a=z+i*3*BT; c=ch(prog2[i%len(prog2)])
        for m in c: put(mus,strings(m+12,3*BT,.08),a,.5,-.35); put(mus,choir(m+12,3*BT,.2),a,.42,.3); put(mus,brass(m,3*BT*.9),a,.36,.2)
        put(mus,low(c[0]-12,3*BT,.05),a,1.); put(mus,taiko(1.,56),a,.95); put(mus,taiko(.55,68),a+2*BT,.8); put(mus,taiko(.4,72),a+2.5*BT,.7)
        for j in range(6): put(mus,cel(c[1+j%3]+24,1.),a+j*BT/2,.22,np.sin(j*2)*.7)
    tb=min(48,nb*3); theme(z,BT,strings,12,1.25,tb,-.1); theme(z,BT,brass,0,1.2,tb,.1); theme(z,BT,flute,24,.5,tb,.3)
    if nb>16: theme(z+48*BT,BT,strings,12,1.25,(nb-16)*3,-.1); theme(z+48*BT,BT,brass,0,1.2,(nb-16)*3)
    put(mus,taiko(1.8,40),T['34']+1.1,1.4)
    # --- dawn
    bt=.62; z=T['35']+.3
    for i in range(7):
        a=z+i*3*bt
        if a>T['38']-.6: break
        c=ch(prog[8+i]); put(mus,piano(c[0],2.8,.6),a,.75)
        for j in(1,2):
            for m in c[1:]: put(mus,piano(m,1.5,.35),a+j*bt,.42)
    theme(z,bt,lambda m,d:piano(m,d+1.4,.8),0,.8,int((T['38']-z-.6)/bt),-.1,24); theme(z,bt,flute,0,.5,int((T['38']-z-.6)/bt),.2,24)
    z=T['38']; put(mus,low(note('D2'),8.4,1.5),z+.7,.55)
    for i,n in enumerate(['A5','D6','E6','G#6','F6','D6']): put(mus,cel(note(n),2.8),z+.9+i*.8,.45,(-1)**i*.5)
    z=T['39']
    for i,(c,d) in enumerate([('G',1.7),('A',1.7),('D',5.2)]):
        a=z-.2+i*1.7
        for m in ch(c): put(mus,strings(m+12,d,.4),a,.5,-.3); put(mus,choir(m+12,d,.6),a,.36,.3); put(mus,piano(m,d+1,.7),a,.6)
        put(mus,low(ch(c)[0]-12,d,.3),a,.7)
    for i,(n,q) in enumerate([('B4',0),('D5',.85),('E5',1.7),('C#5',2.55),('D5',3.4),('A5',4.1),('D6',4.8)]): put(mus,flute(note(n)+(12 if i<5 else 0),.95 if i<5 else 1.6),z-.2+q,.6); put(mus,piano(note(n),3,.8),z-.2+q,.8)

    np.save('audio/mus.npy',rev(mus,2.6,.42)); print('mus ok'); sys.exit()
if PART=='score':
    # cue, start, end, gain  (each cue is cut to the scene and cross-faded)
    P=json.load(open('audio/picks.json')) if __import__('os').path.exists('audio/picks.json') else {}
    Q=[('1_meadow',0,T['06']+1.2,.8),('2_stars',T['06'],T['09']+.6,.85),('3_abduction',T['09'],T['13']+1.5,1.),('4_chase',T['13']+.6,T['19']+.6,1.),('5_ship',T['19'],T['25']+1,.8),('6_betrayal',T['25'],T['29']+.7,.85),('7_transform',T['29']+.2,T['31']+.8,1.),('8_flight',T['31'],T['35']+1,1.),('9_dawn',T['35'],T['38']+.8,.8),('10_secret',T['38'],END+2.3,.9)]
    HIT={'3_abduction':T['11']+.35,'4_chase':T['17']+1.79,'7_transform':T['302']+.9,'8_flight':T['33']}   # the picture's big moments
    for c,a,b,g in Q:
        y=rec(f'ai/music/{c}_{P.get(c,11)}.flac',0,None,2); n=int((b-a)*SR); w=SR//10; e=20*np.log10(np.sqrt((y.mean(0)[:y.shape[1]//w*w].reshape(-1,w)**2).mean(1))+1e-5)
        live=len(e)-int(np.argmax(e[::-1]>e.max()-22)); st=int(np.argmax(e>e.max()-30)); off=st/10; spare=max(0,live/10-off-(b-a))   # skip the silence at both ends
        if c in HIT and spare>.3:   # slide the cue so its strongest rise lands on the hit
            k=np.arange(st,int((off+spare)*10)+1); at=lambda o:int(o+(HIT[c]-a)*10); up=[e[at(o):at(o)+15].mean()-e[max(0,at(o)-15):at(o)].mean() if at(o)+15<live and at(o)>5 else -99 for o in k]; off=k[int(np.argmax(up))]/10; print('   hit rise dB',round(float(max(up)),1))
        y=y[:,int(off*SR):int(min(live/10,off+b-a)*SR)]; gap=n-y.shape[1]
        if gap>SR*.4:                                            # too short: go round once more in the middle, joined where the two places sound most alike
            xf=int(1.0*SR); G_=y.mean(0)[::16]; best=(9e9,0); X=xf//16; g_=gap//16
            for m_ in range(int(len(G_)*.35),int(len(G_)*.8)-X,60):
                if m_-g_<0: continue
                p,q_=G_[m_:m_+X],G_[m_-g_:m_-g_+X]; e_=float(((p-q_)**2).sum()/((p**2).sum()+(q_**2).sum()+1e-9)); best=min(best,(e_,m_*16))
            m_=best[1]; w_=np.sqrt(np.linspace(0,1,xf)); y=np.concatenate([y[:,:m_],y[:,m_:m_+xf]*w_[::-1]+y[:,m_-gap:m_-gap+xf]*w_,y[:,m_-gap+xf:]],1); print('   joined at',round(m_/SR,1),'likeness',round(1-best[0],2))
        print(c,'need',round(b-a,1),'have',round(y.shape[1]/SR,1),'from',round(float(off),1))
        rms=np.sqrt((y**2).mean())+1e-9; y=y*(.13/rms); en=env(y.shape[1],.05 if c=='1_meadow' else .5,1.1); i=int(a*SR); k=min(y.shape[1],N-i); mus[:,i:i+k]+=(y*en)[:,:k]*g
    # the run for her life: the music falls away to one held note, and comes crashing back when she leaps; and again for the palm on the glass
    for a,b,lo in((T['15']+.2,T['17']+1.72,.05),(T['30']+1.15,T['302']+.55,.22)):
        g=np.ones(N); i,j=int(a*SR),int(b*SR); k=int(.9*SR); g[i:i+k]=np.linspace(1,lo,k)**1.; g[i+k:j]=lo; k=int(.10*SR); g[j:j+k]=np.linspace(lo,1,k); mus*=g
    for m,q in((74,.16),(62,.13),(81,.05)): d=T['17']+1.8-T['15']-.6; y=strings(m,d,2.2); put(mus,y/np.abs(y).max()*np.linspace(.55,1,len(y)),T['15']+.6,q,(m-70)*.03)
    np.save('audio/mus.npy',np.tanh(mus)); print('score ok'); sys.exit()
if PART=='sfx':
    D='ai/sfx/dog/dog.mp3'; C='ai/sfx/creature/x/'; BK=[rec(D,a,b-a) for a,b in((.18,.57),(.69,1.0),(1.5,1.78),(5.88,6.08),(6.29,6.78),(17.27,17.49),(18.06,18.28),(18.96,19.37))]
    WD=rec('ai/sfx/wind/whoosh.ogg'); FO=rec('ai/sfx/forest/forest.mp3',0,None,2)
    def bed(a,b,g):
        n=int((b-a)*SR); y=np.tile(FO,(1,n//FO.shape[1]+1))[:,:n]*env(n,1.,1.); i=int(a*SR); k=min(n,N-i); sfx[:,i:i+k]+=y[:,:k]*g
    # ================= effects
    def wind(a,b,g,lo=150,hi=900): d=b-a; x=tt(d); put(sfx,noise(d,lo,hi)*(.6+.4*np.sin(x*.9+1)*np.sin(x*.37))*env(len(x),.6,.6),a,g,.2); put(sfx,noise(d,lo,hi)*(.6+.4*np.sin(x*.7))*env(len(x),.6,.6),a,g,-.4)
    wind(0,T['07'],.05); wind(T['07'],T['10'],.035); wind(T['10'],T['19'],.13); wind(T['31'],T['35'],.24,200,1600); wind(T['35'],END,.04)
    def bird(a):
        for k in range(rng.integers(2,6)): x=tt(.11); put(sfx,np.sin(2*np.pi*np.cumsum(rng.uniform(2600,4200)+900*np.sin(x*rng.uniform(40,90)))/SR)*env(len(x),.01,.05),a+k*.15,.035,rng.uniform(-.8,.8))
    bed(0,T['07'],.30); bed(T['35'],END,.30)
    def cricket(a,b):
        x=tt(b-a); put(sfx,np.sin(2*np.pi*4300*x)*(np.sin(2*np.pi*27*x)>0)*(np.sin(2*np.pi*1.1*x)>.1)*env(len(x),1,1.),a,.012,.6)
    cricket(T['06']+3,T['08']+2.4)
    def bark(a,g=.6,p=1.,pan=0): y=BK[int(a*7.3)%len(BK)]; put(sfx,y*env(len(y),.004,.05),a,g*1.15,pan)
    def pant(a,b,g=.05):
        k=0
        while a<b: x=tt(.13); put(sfx,noise(.13,900 if k%2 else 1500,4200)*np.sin(np.pi*x/.13)**2,a,g); a+=.19; k+=1
    def steps(a,b,r,g=.2):
        while a<b:
            for o in(0,.05,.17,.22): x=tt(.09); put(sfx,noise(.09,60,900)*np.exp(-x*45),a+o,g*rng.uniform(.7,1.1),rng.uniform(-.3,.3))
            a+=1/r
    def whoosh(a,d,g,lo=200,hi=3000):   # recorded gust, cut to length
        n=int(d*SR); o=int((a*.37%1)*max(1,len(WD)-n)); y=WD[o:o+n] if n<len(WD) else np.tile(WD,n//len(WD)+1)[:n]; y=filt(y,lo*.5,hi*1.6); y=y/np.abs(y).max(); put(sfx,y*np.sin(np.pi*np.arange(n)/n)**1.3,a,g*1.2)
    def boom(a,g=1.): x=tt(3.); put(sfx,np.tanh((np.sin(2*np.pi*np.cumsum(38+70*np.exp(-x*9))/SR)*np.exp(-x*1.6)*1.6+noise(3.,30,700)*np.exp(-x*2.4)*1.3)),a,g)
    def hum(a,b,g,p=55): x=tt(b-a); y=sum(np.sin(2*np.pi*p*k*(1+.002*np.sin(x*3+k))*x+k)/k for k in(1,1.5,2,3.01,4.5)); put(sfx,y*(1+.35*np.sin(2*np.pi*6.5*x))*env(len(x),.25,.4)*.25,a,g); put(sfx,np.sin(2*np.pi*p*16*x+3*np.sin(2*np.pi*.8*x))*env(len(x),.4,.4)*.03,a,g,.4)
    def spark(a,d,n,g=.1): 
        for _ in range(n): put(sfx,cel(rng.integers(86,108),.8),a+rng.random()*d,g*rng.uniform(.4,1.),rng.uniform(-.9,.9))
    bark(T['01']+2.2,.35,1.15,.3); bark(T['01']+2.55,.3,1.2,.3); whoosh(T['02']+.9,.45,.25); steps(T['02']+1.4,T['03'],2.3); whoosh(T['03']+.2,1.6,.12); pant(T['05']+.2,T['05']+3.2); 
    spark(T['06']+1.5,5,40,.12); whoosh(T['07']+.4,2.2,.14,1500,9000); spark(T['07']+.5,2,16,.2); put(sfx,cel(98,3),T['08']+.2,.7)
    x=tt(2.9); gr=np.sign(np.sin(2*np.pi*np.cumsum(62+7*np.sin(x*9))/SR))*(.6+.4*noise(2.9,2,40)); put(sfx,filt(gr,90,900)*env(len(x),.4,.3),T['09']+.05,.42); put(sfx,cel(93,2),T['09']+1.8,.35)
    hum(T['10']+.8,T['11'],.55,41); whoosh(T['10']+.5,4.5,.45,40,500); boom(T['11']+.35,.8); hum(T['11']+.35,T['13'],.6); hum(T['13'],T['14'],.22)
    for o in(1.3,1.75,2.6,3.0,3.9,4.2): bark(T['11']+o,.62,1.,.4)
    bark(T['12']+.35,.6); bark(T['12']+.8,.65); whoosh(T['12']+1.,.9,.35); put(sfx,noise(.25,60,600)*np.exp(-tt(.25)*22),T['12']+2.8,.6); boom(T['13']+.3,.25)
    steps(T['15'],T['17']+1.6,2.3,.55); pant(T['15'],T['17']+1.5,.22); hum(T['15'],T['17'],.12,41); boom(T['17']+1.79,.8)
    for i in range(int((T['17']+1.6-T['15'])/.62)):
        for o,v in((0,.55),(.16,.4)): x=tt(.3); put(sfx,np.sin(2*np.pi*52*x)*np.exp(-x*16),T['15']+i*.62+o,v)
    hum(T['16'],T['18'],.4)
    for o in np.arange(.5,4.8,.62): whoosh(T['15']+o,.28,.16,500,5000)
    whoosh(T['17']+1.2,2.6,.4); hum(T['18'],T['19'],.75,62); whoosh(T['18'],3,.4,400,7000); bark(T['16']+1.7,.5)
    hum(T['19'],T['29'],.12,48); hum(T['20'],T['28'],.07,96)
    for i in range(18): put(sfx,noise(.03,1800,6000)*np.exp(-tt(.03)*160),T['19']+.2+i*.27,.10,.1)
    for o in(.7,1.0,1.2): bark(T['20']+o,.35,1.25,-.2)
    boom(T['21']+.5,.5)
    for o,nm in((T['21']+2.2,'weird_01'),(T['22']+1.5,'burble_01'),(T['23']+.8,'weird_05'),(T['26']+.6,'burble_02'),(T['28']+.5,'monster_04')): y=rec(C+nm+'.ogg'); y=filt(y,120,2600); put(sfx,y/np.abs(y).max()*env(len(y),.08,.3),o,.16,rng.uniform(-.6,.6))

    for i in range(13): put(sfx,noise(.03,1800,6000)*np.exp(-tt(.03)*160),T['26']+.1+i*.27,.13)
    spark(T['27']+1.4,3,26,.13); hum(T['27']+1.2,T['29']+2.7,.4,110); boom(T['29']+2.75,1.1)
    # caught, dragged, breaking free, the charge, the glass
    z=T['281']
    def creak(a,d,g,p=70):   # old wood bending
        x=tt(d); ck=np.zeros(len(x)); q=0.
        while q<d-.02: i_=int(q*SR); m_=np.arange(min(900,len(x)-i_))/SR; ck[i_:i_+len(m_)]+=np.sin(2*np.pi*rng.uniform(260,520)*m_)*np.exp(-m_*150)*rng.uniform(.4,1.); q+=1/(p*(.35+.65*abs(np.sin(q*2.3+a))))
        put(sfx,(ck+.35*noise(d,120,700)*np.abs(np.sin(x*5+a)))*env(len(x),.08,.25),a,g,rng.uniform(-.4,.4))
    def snap(a,g): x=tt(.4); put(sfx,(noise(.4,300,6000)*np.exp(-x*38)+.7*np.sin(2*np.pi*150*x)*np.exp(-x*20)),a,g,rng.uniform(-.6,.6))
    boom(z+.05,.6); creak(z+.05,1.3,.55,95); creak(z+1.2,T['282']-z-1.2,.40,48); creak(T['29']+.1,2.6,.38,40)
    for o in(.25,.5,.75,1.05,1.2): snap(z+o,.45)
    gw=lambda a,d,g: (lambda x:put(sfx,filt(np.sign(np.sin(2*np.pi*np.cumsum(58+9*np.sin(x*11))/SR))*(.6+.4*noise(d,2,40)),90,1000)*env(len(x),.15,.3),a,g))(tt(d))
    gw(z+1.1,2.6,.42); hum(z+.95,T['29']+2.7,.30,73); bark(z+.95,.7)
    for i in range(12): x=tt(.16); put(sfx,noise(.16,1500,5200)*np.exp(-x*20),z+1.6+i*.19,.12,rng.uniform(-.3,.3))   # claws on the floor
    z=T['282']; w=wave.open('vo/a5.wav'); y=np.frombuffer(w.readframes(w.getnframes()),'<i2')/32768.; y=y[:int(.95*len(y)/2)]; put(sfx,filt(y*env(len(y),.01,.12),180,1300),z+.5,1.0)
    for i in range(9): x=tt(.25); put(sfx,(np.sin(2*np.pi*105*x)+.4*noise(.25,150,900))*np.exp(-x*22),z+.14+i*.2856,.55,(-1)**i*.2)
    z=T['29']+2.72
    for i in range(9): snap(z+i*.045,.75)
    whoosh(z,1.2,.4,1500,9000)
    z=T['291']; steps(z,z+2.4,3.6,.55); bark(z+.15,.8,.8)
    for o in(.5,1.1,1.65): boom(z+o,.45); whoosh(z+o-.15,.6,.5,300,4000)
    for o,nm in((.55,'burble_02'),(1.15,'monster_04'),(1.7,'burble_01')): y=rec(C+nm+'.ogg'); y=filt(y,120,3200); put(sfx,y/np.abs(y).max()*env(len(y),.02,.3),z+o,.30,rng.uniform(-.6,.6))
    for i in range(8): snap(z+(-6.9+1.75*i+10.2)/8.6-.35,.35); snap(z+(-6.9+1.75*i+10.2)/8.6,.55)
    z=T['303']; creak(z+.1,1.6,.5,80); creak(z+2.0,1.4,.25,30); hum(z,z+3.8,.35,49); y=filt(rec(C+'monster_04.ogg'),80,1600); put(sfx,y/np.abs(y).max()*env(len(y),.05,.4),z+.45,.40)
    z=T['30']; steps(z,z+.9,3.6,.6); boom(z+.95,1.); put(sfx,noise(.5,1800,12000)*np.exp(-tt(.5)*11),z+.95,.5); gw(z+1.5,1.3,.30)
    for k in range(9): put(sfx,noise(.05,2500,12000)*np.exp(-tt(.05)*90),z+1.05+rng.random()*.6,.25,rng.uniform(-.5,.5))
    z=T['301']; pant(z+.4,z+1.9,.12)
    for k in range(22): put(sfx,noise(.05,2500,12000)*np.exp(-tt(.05)*90),z+2.1+1.3*(rng.random()**.6),.30,rng.uniform(-.6,.6))
    steps(T['302'],T['302']+.3,3.6,.5); whoosh(T['302']+.25,.7,.5,300,5000); whoosh(T['29']+1.,1.75,.6,300,8000); spark(T['29']+2.7,2.4,60,.16)
    how=rec(C+'howl.ogg'); put(sfx,how*env(len(how),.02,.2),T['29']+3.1,.55)
    g0=T['302']+.9; put(sfx,noise(1.2,2500,14000)*np.exp(-tt(1.2)*5),g0,.55); spark(g0,1.1,50,.2); boom(g0,.5)
    z=T['304']; [put(sfx,cel(p,1.6),z+a,.34) for p,a in((86,.85),(90,1.10),(93,1.35))]; creak(z+1.95,.5,.10,90)   # a small secret goodbye
    boom(T['31']+.9,1.1); hum(T['31'],T['31']+.9,.6,82); whoosh(T['32'],5,.35,300,2500); steps(T['33'],T['34'],1.5,.12); spark(T['33'],5.4,70,.13)
    x=tt(1.1); put(sfx,np.sin(2*np.pi*np.cumsum(90+900*(x/1.1)**3)/SR)*(x/1.1)*.4,T['34'],.6); boom(T['34']+1.1,1.2); spark(T['34']+1.2,3,60,.15)
    pant(T['36']+.1,T['36']+1.2); steps(T['37']+.6,T['37']+2.6,2.2,.16); bark(T['37']+2.5,.4,1.15); 
    for a,b in((T['38']+1.4,T['38']+5.3),): x=tt(b-a); put(sfx,noise(b-a,900,5000)*(.5+.5*noise(b-a,1,18))*env(len(x),.05,.2),a,.06)
    put(sfx,cel(98,1.5),T['38']+.9,.5); put(sfx,cel(103,1.5),T['38']+1.1,.5); put(sfx,cel(91,1.6),T['38']+8.5,.4)

    np.save('audio/sfx.npy',rev(sfx,1.7,.22)); print('sfx ok'); sys.exit()
inside=(T['19'],T['31']); vin=bus(); duck=np.zeros(N,'f4')
G=dict(a=1.,u=1.,h=1.05,l=1.1)
def dialogue(i):
    """a dialogue chain: rumble out, mud down, presence up, soft compression, de-ess; level kept, so lip sync and balance stay"""
    w=wave.open(f'vo/{i}.wav'); y=np.frombuffer(w.readframes(w.getnframes()),'<i2')/32768; lo,mud,pr=dict(a=(130,380,3600),u=(75,240,2800),h=(85,260,3000),l=(60,220,2500))[i[0]]
    z=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-f','f32le','-ar',str(SR),'-ac','1','-i','-','-af',f'highpass=f={lo},equalizer=f={mud}:t=q:w=1.1:g=-2.5,equalizer=f={pr}:t=q:w=.9:g=2.2,treble=g=1.5:f=9000,acompressor=threshold=.09:ratio=2.6:attack=6:release=110:knee=4,deesser=i=.25','-f','f32le','-'],input=y.astype('<f4').tobytes(),capture_output=True,check=True).stdout,'<f4').astype('f8')
    z=np.pad(z,(0,max(0,len(y)-len(z))))[:len(y)]; act=lambda q:np.sqrt((q[np.abs(q)>np.abs(q).max()*.05]**2).mean()); return z*act(y)/act(z)
for i,a in L:
    y=dialogue(i); g=G[i[0]]*{'l5':.6,'l3':1.2,'a5':1.25,'u2':1.1}.get(i,1); put(vin if inside[0]<=a<inside[1] or i[0]=='h' and i!='h7' else vox,y,a,g*1.25,dict(a=-.1,u=.1,h=0,l=.0)[i[0]]); s=int(a*SR); duck[max(0,s-7000):s+len(y)+7000]=dict(a5=1.55,u2=1.3).get(i,1)   # the scream has to beat the beam
k=np.hanning(9600); k/=k.sum(); M=1<<int(np.ceil(np.log2(N+9600))); duck=np.fft.irfft(np.fft.rfft(duck,M)*np.fft.rfft(k,M),M)[4800:4800+N]
norm=lambda b,p:b/np.percentile(np.abs(b),99.7)*p
m=norm(np.load('audio/mus.npy'),.42)*(1-.62*duck); s=norm(np.load('audio/sfx.npy'),.42)*(1-.45*duck); v=rev(vox,.7,.07)+rev(vin,1.3,.15,4500)
mix=np.tanh((m+s+v*1.15)*.95); fo=np.ones(N); q=int(2.2*SR); fo[-q:]=np.linspace(1,0,q)**1.4; mix*=fo
w=wave.open('audio/mix.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(mix.T,-1,1)*32000).astype('<i2').tobytes()); w.close()
r=lambda b,a,c:round(float(20*np.log10(np.sqrt((b[:,int(a*SR):int(c*SR)]**2).mean())+1e-9)),1); print('END',round(END,2)); [print(n,'mus',r(m,T[a],T[b]),'sfx',r(s,T[a],T[b]),'vox',r(v,T[a],T[b]),'mix',r(mix,T[a],T[b])) for n,a,b in(('dusk','01','06'),('chase','15','18'),('ship','21','26'),('flight','31','35'),('dawn','35','38'))]
