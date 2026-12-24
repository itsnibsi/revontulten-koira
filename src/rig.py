"""Real character rigs: one skin over a skeleton, world-planted feet, leg IK, gaits, follow-through.

A shot is first played through once to learn where a character goes (track); bake() then solves the whole
performance; during rendering pose() only shows the solved frame."""
import ghib,lib,hashlib,os; from mathutils import Euler as Euler_; from lib import *; from ghib import *
R=Matrix.Rotation; I3=Matrix.Identity(3)
rx=lambda a:R(a,3,'X'); ry=lambda a:R(a,3,'Y'); rz=lambda a:R(a,3,'Z')
clamp=lambda x,a=0.,b=1.:max(a,min(b,x)); smooth=lambda u:(lambda x:x*x*(3-2*x))(clamp(u)); mixf=lambda a,b,u:a+(b-a)*u
PAD=36; DT=1/24.
# ------------------------------------------------ skin
def sd(kind,p,V_):
    if kind=='e':
        c,r=p; q=(V_-np.array(c))/np.array(r); k0=np.linalg.norm(q,axis=1); k1=np.linalg.norm(q/np.array(r),axis=1)+1e-9; return k0*(k0-1)/k1
    a,b,r=p; a,b=np.array(a),np.array(b); d=b-a; u=np.clip(((V_-a)@d)/(d@d),0,1); return np.linalg.norm(V_-a-u[:,None]*d,axis=1)-r*(1-.8*u)
def limb(a,b,r0,r1,bone,n=6): return [(tuple(mixf(x,y,i/(n-1)) for x,y in zip(a,b)),(mixf(r0,r1,i/(n-1)),)*3,bone) for i in range(n)]
def skin(name,balls,spikes,bones,m,parent,vox=.009,it=3,sig=.02,inkw=1.,side=None):
    """balls (centre,radii,bone), spikes (a,b,r,bone[,bend]); bones {name:(head,tail)} -> skinned mesh + armature"""
    f_='cache/skin'+hashlib.md5(repr((balls,spikes,vox,it)).encode()).hexdigest()+'.npz'
    if os.path.exists(f_): z=np.load(f_); v,f=z['v'],z['f']
    else:
        v,f=ghib.cached(repr(('sk',balls,spikes,vox,it)),lambda:ghib.sculpt_(name,[b[:2] for b in balls],[(s[0],s[1],s[2],s[4] if len(s)>4 else (0,0,0)) for s in spikes],None,None,vox,it)); np.savez(f_,v=v,f=f)
    B=list(bones); W=np.zeros((len(v),len(B)))
    for k,P in(('e',balls),('s',spikes)):
        for p in P:
            b=p[2] if k=='e' else p[3]; d=sd(k,p[:2] if k=='e' else p[:3],v)
            if b[-2:] in('.L','.R'): d=d+np.maximum(0,(v[:,0] if b[-1]=='L' else -v[:,0])-.004)*6     # a leg never drags the other one
            j=B.index(b); W[:,j]=np.maximum(W[:,j],np.exp(-np.maximum(d,-.03)/sig))
    o4=np.argsort(-W,axis=1)[:,:4]; T=np.zeros_like(W); np.put_along_axis(T,o4,np.take_along_axis(W,o4,1),1); T[T<T.max(1,keepdims=True)*.02]=0; W=T/T.sum(1,keepdims=True)
    o=npmesh(name,v,f,m); o.parent=parent
    for j,b in enumerate(B):
        g=o.vertex_groups.new(name=b); w=np.round(W[:,j]*50)/50
        for q in np.unique(w):
            if q>0: g.add(np.nonzero(w==q)[0].tolist(),float(q),'REPLACE')
    return o
def armature(name,bones,parent):
    ad=D.armatures.new(name); ao=link(D.objects.new(name,ad),parent); vl=bpy.context.view_layer; vl.objects.active=ao; bpy.ops.object.mode_set(mode='EDIT')
    for b,(h,t) in bones.items(): e=ad.edit_bones.new(b); e.head=h; e.tail=t
    bpy.ops.object.mode_set(mode='OBJECT'); ao.hide_viewport=False; return ao
class Skel:
    """bones solved here, in character space: rotation Q away from rest and the new place p of the bone's head"""
    def __init__(s,name,bones,parent):
        s.b={k:(Vector(a),Vector(b)) for k,(a,b) in bones.items()}; s.o=armature(name,s.b,parent); s.rest={k:s.o.data.bones[k].matrix_local.copy() for k in s.b}; s.inv={k:m.inverted() for k,m in s.rest.items()}
    def show(s,P):
        for k,(Q,p) in P.items():
            d=Matrix.Translation(p)@Q.to_4x4()@Matrix.Translation(-s.b[k][0]); s.o.pose.bones[k].matrix_basis=s.inv[k]@d@s.rest[k]
def frame(d,side):
    d=d.normalized(); n=(side-d*side.dot(d)).normalized(); return Matrix((n,d,n.cross(d))).transposed()
def aim(rest,new,side,side0=Vector((1,0,0))): return frame(new,side)@frame(rest,side0).transposed()
def two(A,C,a,b,pole):
    """elbow/knee of a two-bone chain"""
    d=C-A; L=clamp(d.length,abs(a-b)*1.02+1e-4,(a+b)*.9995); u=d.normalized(); x=(a*a-b*b+L*L)/(2*L); h=max(0,a*a-x*x)**.5; p=(pole-u*pole.dot(u)).normalized(); return A+u*x+p*h
def spring(x,f=3.,z=.5,x0=None):
    """follow a signal like a damped spring: gives ease, overshoot and settle"""
    x=np.asarray(x,float); y=np.array(x[0] if x0 is None else x0,float); v=np.zeros_like(y); w=2*pi*f; out=[]; n=8; h=DT/n
    for q in x:
        for _ in range(n): v=v+h*(w*w*(q-y)-2*z*w*v); y=y+h*v
        out.append(y.copy())
    return np.array(out)
def blur(x,s):
    x=np.asarray(x,float); k=np.exp(-.5*(np.arange(-int(3*s)-1,int(3*s)+2)/max(s,1e-3))**2); k/=k.sum(); n=len(k)//2; y=np.concatenate([np.repeat(x[:1],n,0),x,np.repeat(x[-1:],n,0)]); return np.stack([np.convolve(c,k,'valid') for c in y.reshape(len(y),-1).T],1).reshape(x.shape)
class Track:
    slow=1.
    def reset(s): s.raw=[]; s.play=None; s.live=False
    def log(s,**k): r=s.root; s.raw.append(dict(k,loc=r.location.copy(),rot=r.rotation_euler.copy(),sc=r.scale.x))
def ground(x,y,z):
    g=h1(x,y); return g if abs(g-z)<.35 else z
# ------------------------------------------------ dog
sL=[(-1,'.L'),(1,'.R')]
DB={'pelvis':((0,.215,.50),(0,.31,.52)),'loin':((0,.215,.50),(0,.06,.515)),'rib':((0,.06,.515),(0,-.10,.515)),'chest':((0,-.10,.515),(0,-.24,.53)),'neck1':((0,-.24,.53),(0,-.31,.615)),'neck2':((0,-.31,.615),(0,-.37,.70))}
for x,n in sL:
    DB['scap'+n]=((x*.05,-.165,.565),(x*.078,-.25,.405)); DB['hum'+n]=((x*.078,-.25,.405),(x*.08,-.158,.285)); DB['rad'+n]=((x*.08,-.158,.285),(x*.074,-.185,.09)); DB['mcp'+n]=((x*.074,-.185,.09),(x*.074,-.212,.024)); DB['paw'+n]=((x*.074,-.212,.024),(x*.074,-.27,.014))
    DB['fem'+n]=((x*.068,.205,.455),(x*.088,.115,.300)); DB['tib'+n]=((x*.088,.115,.300),(x*.078,.275,.155)); DB['mtt'+n]=((x*.078,.275,.155),(x*.078,.222,.024)); DB['toe'+n]=((x*.078,.222,.024),(x*.078,.164,.014))
TC=[Vector((0,.30+.10*sin(a*1.15)+.03,.53+.16*(1-cos(a*.95))*.62)) for a in np.linspace(0,2.9,11)]; TC[0]=Vector((0,.29,.525))
for i in range(5): DB['tail%d'%i]=(tuple(TC[i*2]),tuple(TC[i*2+2]))
G3=lambda k:Vector(DB[k][0]); G4=lambda k:Vector(DB[k][1]); SEG={k:G4(k)-G3(k) for k in DB}
def dogskin(m,parent):
    B=[((0,-.165,.455),(.112,.135,.135),'chest'),((0,-.03,.465),(.112,.15,.118),'rib'),((0,.10,.49),(.092,.12,.088),'loin'),((0,.215,.485),(.104,.115,.10),'pelvis'),((0,-.245,.515),(.092,.09,.105),'chest'),((0,-.285,.59),(.103,.092,.092),'neck1'),((0,-.33,.665),(.101,.092,.088),'neck2')]; S=[]
    for x,n in sL:
        B+=[((x*.07,-.205,.47),(.05,.075,.10),'scap'+n),((x*.076,-.215,.36),(.042,.055,.07),'hum'+n)]+limb((x*.08,-.17,.31),(x*.076,-.183,.12),.034,.0235,'rad'+n)+limb((x*.074,-.185,.095),(x*.074,-.205,.04),.026,.028,'mcp'+n,4)+[((x*.074,-.228,.026),(.036,.044,.026),'paw'+n)]+[((x*.074+j*.0165,-.262+abs(j)*.008,.019),(.0125,.02,.017),'paw'+n) for j in(-1.35,-.45,.45,1.35)]
        B+=[((x*.078,.195,.40),(.05,.082,.105),'fem'+n),((x*.086,.15,.335),(.041,.056,.06),'fem'+n)]+limb((x*.087,.125,.295),(x*.079,.262,.172),.040,.0215,'tib'+n)+[((x*.078,.279,.163),(.019,.02,.024),'mtt'+n)]+limb((x*.078,.270,.145),(x*.078,.23,.045),.0215,.026,'mtt'+n,5)+[((x*.078,.205,.026),(.035,.044,.025),'toe'+n)]+[((x*.078+j*.0160,.170+abs(j)*.008,.019),(.0122,.02,.0165),'toe'+n) for j in(-1.35,-.45,.45,1.35)]
        S+=[((x*.085,.235-.02*j,.41-.045*j),(x*.092,.325-.015*j,.325-.045*j),.034,'fem'+n) for j in(0,1,2)]+[((x*.079,-.165,.29-.05*j),(x*.079,-.120,.225-.05*j),.018,'rad'+n) for j in(0,1)]
    for i in range(9): x=(i-4)/4; S.append(((x*.085,-.255,.46),(x*.115,-.300+.085*abs(x),.325-.05*(1-abs(x))+.03*(i%2)),.05,'chest',(0,-.022,0)))
    for i in range(7): x=(i-3)/3; S.append(((x*.075,-.30,.545),(x*.120,-.350+.085*abs(x),.415+.025*(i%2)),.048,'neck1',(0,-.016,0)))
    for a in np.linspace(-2.5,2.5,11): S.append(((.070*sin(a),-.325-.045*cos(a),.685),(.128*sin(a),-.302-.098*cos(a),.628+.022*cos(a)),.034,'neck2'))
    for i in range(6): y=-.10+i*.055; S+=[((x*.05,y,.40+.012*i),(x*.066,y+.055,.315+.02*i),.036,'rib' if i<3 else 'loin') for x in(-1,1)]
    for i in range(6): y=-.17+i*.075; S.append(((0,y,.555),(0,y+.10,.612),.042,'chest' if i<1 else 'rib' if i<3 else 'loin' if i<4 else 'pelvis'))
    for x in(-1,1): S+=[((x*.07,.25,.47),(x*.095,.355,.375),.05,'pelvis')]
    # the original plume: few, large locks (three to a joint), hung on the new bones
    PL=[Vector((0,.33+.10*sin(a*1.15),.53+.16*(1-cos(a*.95))*.62)) for a in np.linspace(0,2.9,8)]
    for i in range(1,8):
        c=PL[i]; b='tail%d'%min(4,int(i/7*5)); B.append((tuple(c),(.042,.050,.050),b)); o=(c-Vector((0,.32,.66))).normalized(); fw=(PL[min(i+1,7)]-PL[i-1])*.45
        for x in(-.5,0,.5): S.append((tuple(c),tuple(c+(o+Vector((x*.8,0,0))).normalized()*(.10+.012*i)+fw),.045,b))
    B.append(((0,.275,.515),(.05,.05,.05),'pelvis')); key=lambda P:[tuple(tuple(round(float(q),4) for q in y) if hasattr(y,'__len__') and not isinstance(y,str) else y for y in p) for p in P]
    return skin('dogskin',key(B),key(S),DB,m,parent,.0085,2)
# gait: touchdown phase of [front L, front R, hind L, hind R], swing height
GAIT={'walk':((.25,.75,0,.5),.075),'trot':((0,.5,.5,0),.115),'gallop':((.60,.47,0,.12),.15)}
GR=lambda g,v:dict(walk=.42+.25*v,trot=.60+.25*v,gallop=1.2+.285*v)[g]
LEG=[('.L',True),('.R',True),('.L',False),('.R',False)]
HOME=[Vector((-.074,-.218,.024)),Vector((.074,-.218,.024)),Vector((-.080,.215,.024)),Vector((.080,.215,.024))]
class Dog(ghib.Dog,Track):
    def __init__(s):
        a=set(D.objects); ghib.Dog.__init__(s); s.reset()          # head, ears, collar and light come from the first model
        for o in list(D.objects):
            if o not in a and o.type=='MESH' and o.name.split('.')[0] in('dogbody','dogneck','dogup','doglo','dogtail'): ghib.OUT[:]=[x for x in ghib.OUT if x[0]!=o]; D.objects.remove(o)
        s.sk=Skel('dogarm',DB,s.root); s.mesh=dogskin(s.W,s.root); m=s.mesh.modifiers.new('arm','ARMATURE'); m.object=s.sk.o; m.use_deform_preserve_volume=True; ink(s.mesh)
        s.body.parent=s.root; s.neck.parent=s.root; s.head.parent=s.root; s.body.rotation_mode=s.neck.rotation_mode=s.head.rotation_mode='QUATERNION'
        c=next(o for o in s.neck.children if o.name.startswith('collar')); c.location=(0,.004,.050); c.rotation_euler=(.62,0,0); c.scale=(.95,.95,1.25); s.medal.location=(0,-.114,-.038); s.medal.rotation_euler=(pi/2-.12,0,0); s.medal.scale=(1.05,)*3
        s.show(s.solve([dict(mode='stand',t=0,mouth=0,look=(0,0,0),amp=1,wag=0,blink=False,brow=0,loc=Vector(),rot=Euler_(),sc=1.)]*3)[1])
    def pose(s,mode,t,mouth=0,look=(0,0,0),amp=1,wag=.4,blink=False,brow=0):
        s.log(mode=mode,t=t,mouth=mouth,look=look,amp=amp,wag=wag,blink=blink,brow=brow)
        if s.play is not None and s.live:
            s.show(s.play[min(s.cur,len(s.play)-1)]); mouth=mouth*(.72+.38*sin(t*2*pi*2.3)) if mode=='run' and mouth>.1 else mouth; s.jaw.rotation_euler=(.04+min(1,mouth)*.36,0,0); ghib.Dog.face(s,mouth,blink,brow)
    def bake(s): s.play=s.solve(s.raw); s.raw=[]
    def show(s,F):
        s.bones=F['B']; s.sk.show(F['B']);
        for e,(Q,p) in((s.body,F['body']),(s.neck,F['neck']),(s.head,F['head'])): e.location=p; e.rotation_quaternion=Q.to_quaternion()
        for e,x,k in((s.earL,-1,0),(s.earR,1,1)): a=F['ear'][k]; e.rotation_euler=(-a,x*(.25+abs(a)*.3),0)
    # -------------------------------------------- the performance
    def solve(s,raw):
        n0=len(raw); N=n0+2*PAD; g=lambda f:raw[clamp(f-PAD,0,n0-1)]; idx=[int(clamp(f-PAD,0,n0-1)) for f in range(N)]; A=[raw[i] for i in idx]
        L=np.array([a['loc'][:] for a in A]); E=np.unwrap(np.array([a['rot'][:] for a in A]),axis=0); K=np.array([a['sc'] for a in A])
        if n0>2:                                                       # the character was already moving before the cut
            va=(L[PAD+1]-L[PAD]); vb=L[PAD+n0-1]-L[PAD+n0-2]
            for i in range(PAD): L[i]=L[PAD]+va*(i-PAD); L[N-1-i]=L[PAD+n0-1]+vb*(PAD-i)
        mode=[a['mode'] for a in A]; v2=np.gradient(L,axis=0)/DT/K[:,None]; SL=s.slow; sp=blur(np.hypot(v2[:,0],v2[:,1]),2)/SL; vz=blur(v2[:,2],1.5)/SL; T_=np.array([a['t'] for a in A]); rate=np.ones(N)
        if n0>2: rate[PAD:PAD+n0]=np.gradient(T_[PAD:PAD+n0])/DT; rate[:PAD]=rate[PAD]; rate[PAD+n0:]=rate[PAD+n0-1]
        air=[m=='run' and not(1.<=sp[i]<=11) for i,m in enumerate(mode)]; gait=[]
        for i,m in enumerate(mode): gait.append('air' if air[i] else ('trot' if sp[i]<3 else 'gallop') if m=='run' else 'walk' if m=='walk' and sp[i]>.12 else 'stand' if m=='walk' else m)
        kinds=sorted(set(gait)); wt={k:blur(np.array([float(x==k) for x in gait]),2.2) for k in kinds}
        M=[Matrix.LocRotScale(Vector(L[i]),Euler_(E[i]).to_quaternion(),Vector((K[i],)*3)) for i in range(N)]; Mi=[m.inverted() for m in M]
        amp=blur([a['amp'] for a in A],1.5)
        # phase
        ph={}
        for k in kinds:
            if k in GAIT: fr=SL*np.array([sp[i]/GR(k,max(sp[i],.3)) for i in range(N)])
            elif k=='air': fr=1.75*np.abs(rate)
            else: continue
            ph[k]=np.concatenate([[0],np.cumsum(fr[1:])*DT])
        # feet, character space
        FT={}; s.touch=[]
        for k in kinds:
            if k in GAIT: FT[k]=s.locomote(k,ph[k],sp,M,Mi,L,K,N)
            elif k=='air': FT[k]=s.treadmill(ph[k],N)
            elif k in('stand','crouch'): FT[k]=s.stepper(k,M,Mi,L,K,N)
        s.touch=[] if not FT else s.touch
        out=[]; look=spring([a['look'] for a in A],3.2,.75); wagA=blur([a['wag'] for a in A],3)
        body=[]
        for i in range(N):
            C=dict(z=0.,y=0.,x=0.,pel=0.,loin=0.,rib=0.,chest=0.,yaw=0.,roll=0.,neck=0.,tail=0.,ear=0.,hy=0.,curl=0.); t=(i-PAD)*DT+T_[PAD]*0
            for k in kinds:
                w=wt[k][i]
                if w>1e-3:
                    for a,b in s.state(k,ph[k][i] if k in ph else 0,i*DT,vz[i],amp[i],sp[i]).items(): C[a]+=w*b
            body.append(C)
        fr_=blur(np.array([max(0,min(1,(a['brow']-.5)*2)) for a in A]),2.5); jp=np.zeros(N)            # ears go back in anger or fear; a dip before every jump
        for i in range(1,N):
            if mode[i]=='leap' and mode[i-1]!='leap': jp+=np.exp(-.5*((np.arange(N)-i+3.5)/1.9)**2)
        for i,C in enumerate(body): C['ear']-=.62*fr_[i]*sum(wt[k][i] for k in kinds if k in('stand','crouch','walk')); q=min(1,jp[i]); C['z']-=.060*q; C['chest']+=.10*q; C['neck']-=.10*q; C['pel']+=.12*q
        keys=list(body[0]); X=np.array([[b[k] for k in keys] for b in body])
        zc=X[:,keys.index('z')]*1; acc=np.gradient(np.gradient(blur(L[:,2]/K+zc,1)))/(DT*SL)**2; acc=np.clip(acc,-25,25); earv=spring(X[:,keys.index('ear')]-.018*acc,3.4*SL,.32); tl=spring(X[:,keys.index('tail')]+.004*acc,1.9*SL,.55); yawv=np.gradient(blur(E[:,2],2))/DT; tyaw=spring(-.16*np.clip(yawv,-5,5),2.,.45)
        for i in range(PAD,PAD+n0):
            C=body[i]; F=[None]*4; tt_=i*DT
            for j in range(4):
                p=Vector(); sw=0.; pit=0.; al=0.; yw=0.
                for k in kinds:
                    w=wt[k][i]
                    if w<1e-3: continue
                    q=FT[k][j][i] if k in FT else s.keyed(k,j,tt_,vz[i],amp[i]); p+=q[0]*w; sw+=q[1]*w; pit+=q[2]*w; al+=(q[3] if len(q)>3 else 0)*w; yw+=(q[4] if len(q)>4 else 0)*w
                F[j]=(p,sw,pit,al,yw)
            lag=lambda arr,d:float(np.interp(i-d*24/SL,np.arange(N),arr)); out.append(s.frame(C,F,look[i],(earv[i],earv[max(0,i-1)]),[lag(tl,.05*m) for m in range(5)],[lag(tyaw,.05*m)+lag(wagA,.0)*sin((tt_-.045*m)*13)*(.22+.08*m) for m in range(5)],C['curl'],tt_,sum(wt[k][i] for k in kinds if k=='sit')))
        return out
    def locomote(s,g,ph,sp,M,Mi,L,K,N):
        off,lift=GAIT[g]; res=[]; fi=np.arange(N)
        for j in range(4):
            v_=np.maximum(sp,.3); LL=np.array([GR(g,v) for v in v_]); duty=np.clip({'walk':.43,'trot':.42,'gallop':.47}[g]/LL,.16,.62); du=float(np.median(duty)); r=[]; cache={}
            def plant(n):
                if n not in cache:
                    mid=float(np.interp(n+off[j]+du/2,ph,fi)); a=int(clamp(int(mid),0,N-2)); u=mid-a; h=HOME[j].copy(); h.x*=(.55 if g=='gallop' else .8);
                    if g=='gallop': h.y+=(-.03 if j<2 else -.05)
                    P=(M[a]@h).lerp(M[a+1]@h,u); hz=(L[a][2]*(1-u)+L[a+1][2]*u); P.z=ground(P.x,P.y,hz)+.024*K[a]; cache[n]=P; s.touch.append((float(np.interp(n+off[j],ph,fi))-PAD,P.copy()))
                return cache[n]
            for i in range(N):
                x=ph[i]-off[j]; n=math.floor(x); f=x-n
                if f<du:
                    u=f/du; P=plant(n); hl=smooth((u-.62)/.38); r.append((Mi[i]@P+Vector((0,0,.018*hl)),0.,.75*hl,.30*hl if j>1 else 0.))
                else:
                    u=(f-du)/(1-du); e=.45*u+.55*smooth(u); P=plant(n).lerp(plant(n+1),e); w=sin(pi*u); up=lift*(1. if j<2 else .85)*sin(pi*u**.85); r.append((Mi[i]@P+Vector((0,0,up+.018*(1-u)**2)),w,1.1*w*(1-u)+.75*(1-u)**3-.25*smooth((u-.6)/.4)*(1-smooth((u-.9)/.1)),.30*(1-u)**2 if j>1 else 0.))
            res.append(r)
        return res
    def treadmill(s,ph,N):
        """galloping on air: no ground to hold, long soft reach"""
        off,_=GAIT['gallop']; res=[]; du=.30; S_=.46
        for j in range(4):
            r=[]
            for i in range(N):
                f=(ph[i]-off[j])%1; h=HOME[j].copy(); h.y+=(-.03 if j<2 else -.05); h.x*=.7
                if f<du: u=f/du; h.y+=S_*(u-.5); r.append((h,0.,.6*smooth((u-.6)/.4),0.))
                else: u=(f-du)/(1-du); e=.35*u+.65*smooth(u); h.y+=S_*(.5-e); h.z+=.13*sin(pi*u**.85); w=sin(pi*u); r.append((h,w,1.0*w*(1-u)+.6*(1-u)**3,0.))
            res.append(r)
        return res
    def stepper(s,k,M,Mi,L,K,N):
        """standing: paws stay where they are; when the body leaves them, diagonal pairs step after it"""
        home=[h.copy() for h in HOME]
        if k=='crouch':
            for j,h in enumerate(home): h.x*=1.28; h.y+=(-.045 if j<2 else .0)
        def tgt(j,i): P=M[i]@home[j]; P.z=ground(P.x,P.y,L[i][2])+.024*K[i]; return P
        P=[tgt(j,0) for j in range(4)]; st=[None]*4; res=[[] for _ in range(4)]; turn=0
        for i in range(N):
            e=[(tgt(j,i)-P[j]).length/K[i] for j in range(4)]
            if all(x is None for x in st):
                pair=max(((0,3),(1,2)),key=lambda q:e[q[0]]+e[q[1]])
                if max(e[pair[0]],e[pair[1]])>.075:
                    for j in pair: st[j]=(i,P[j].copy(),min(N-1,i+7))
            for j in range(4):
                if st[j]:
                    a,p0,b=st[j]; u=(i-a+1)/4.
                    if u>=1: P[j]=tgt(j,b if False else i); st[j]=None; res[j].append((Mi[i]@P[j],0.,0.,0.))
                    else: q=p0.lerp(tgt(j,i),smooth(u)); q.z+=.07*K[i]*sin(pi*u); res[j].append((Mi[i]@q,.7*sin(pi*u),.6*sin(pi*u),0.))
                else: res[j].append((Mi[i]@P[j],0.,0.,0.))
        return res
    def keyed(s,k,j,t,vz,amp):
        x=-1 if j%2==0 else 1; fr=j<2; h=HOME[j].copy()
        if k=='sit': return (Vector((x*.070,-.185,.024)),0.,0.,0.,x*.12) if fr else (Vector((x*.118,.020,.022)),0.,0.,1.22,x*.35)
        if k=='leap':
            d=smooth(.5-vz*.22)                                      # 0 pushing off, 1 coming down
            if fr: a=Vector((x*.05,-.30-.07*(x>0),.24+.05*(x>0))); b=Vector((x*.055,-.42+.05*(x>0),.13)); return (a.lerp(b,d),mixf(.75,.05,d),mixf(1.1,-.35,d),0.)
            a=Vector((x*.07,.56-.05*(x>0),.17)); b=Vector((x*.085,.27-.05*(x>0),.235)); return (a.lerp(b,d),mixf(0,.8,d),mixf(1.35,.5,d),mixf(.5,.1,d))
        if k=='float':
            q=t*1.9+(0,1.7,3.1,4.6)[j]; h+=Vector((0,(-.05 if fr else .10)+.075*sin(q),.10+.045*cos(q*1.1))); return (h,.45+.2*sin(q),.9,0.)
        return (h,0.,0.,0.)
    def state(s,k,p,t,vz,amp,sp):
        c=lambda a:cos(2*pi*(p-a));
        if k=='walk': return dict(z=-.012+.007*cos(4*pi*(p-.12)),yaw=.055*sin(2*pi*p),roll=.035*sin(2*pi*(p-.1)),pel=.03*sin(2*pi*p),x=.010*sin(2*pi*(p-.05)),neck=.16+.05*cos(4*pi*(p-.05)),tail=-.05+.04*sin(4*pi*p),ear=0.)
        if k=='trot': return dict(z=-.008+.020*cos(4*pi*(p-.43)),yaw=.03*sin(2*pi*p),roll=.02*sin(2*pi*p),neck=.12+.03*cos(4*pi*(p-.3)),tail=-.10,ear=-.12)
        if k in('gallop','air'):
            a=1. if k=='gallop' else .8; F=c(.89)*a; pt=.095*c(.62)*a
            return dict(z=-.022+.022*cos(4*pi*(p-.39))*a,y=-.02*F,pel=-.40*F+pt,loin=-.27*F+pt,rib=.02*F+pt,chest=.20*F+pt,neck=.42-.18*F-pt*1.5,tail=-.34+.10*c(.62),curl=.16,ear=-.55)
        if k=='sit': b=.006*sin(t*3.); return dict(pel=-1.02,loin=-.98,rib=-.90+b,chest=-.62+b*2,neck=-.12+b,z=9,tail=1.05,ear=0.)
        if k=='crouch': b=.005*sin(t*7); return dict(z=-.085+b,pel=.02,loin=.06,rib=.10,chest=.13,neck=.52,tail=-.35,curl=.15,ear=-.55)
        if k=='leap': d=smooth(.5-vz*.22); return dict(pel=mixf(.20,-.42,d),loin=mixf(.10,-.24,d),rib=mixf(-.04,.04,d),chest=mixf(-.14,.16,d),neck=mixf(.20,.34,d),tail=mixf(-.50,-.10,d),curl=.25,ear=mixf(-.65,-.2,d))
        if k=='float': return dict(pel=-.16+.07*sin(t*1.3),loin=-.09+.05*sin(t*1.3+.4),rib=.03*sin(t*1.3+.8),chest=.08+.05*sin(t*1.3+1.2),yaw=.07*sin(t*.9),neck=.05+.06*sin(t*1.1),tail=-.35+.15*sin(t*1.6),curl=.4,ear=-.2+.12*sin(t*2.1))
        b=.5+.5*sin(t*2.6); return dict(z=.002*b,rib=-.006*b,chest=-.01*b,neck=.012*b,x=.006*sin(t*.8),roll=.008*sin(t*.8),yaw=.01*sin(t*.55),tail=0.,ear=0.)
    def frame(s,C,F,look,ear,tp,tw,curl,t,sit):
        B={}; yw=C['yaw']; ro=C['roll']; q=lambda p,y=0,r=0:rz(y)@rx(p)@ry(r)
        Qp,Ql,Qr,Qc=q(C['pel'],-yw,-ro),q(C['loin'],-yw*.4,-ro*.4),q(C['rib'],yw*.3,ro*.3),q(C['chest'],yw,ro); z=C['z'] if sit<.001 else (C['z']-9*sit)
        def chain(Qp,Ql,Qr,Qc,dz):
            rib=G3('rib')+Vector((C['x'],C['y'],dz)); p0=rib-Ql@SEG['loin']
            if sit>.001: ps=Vector((0,.165,.205)); rs=ps+Ql@SEG['loin']; rib=rib.lerp(rs,sit); p0=rib-Ql@SEG['loin']
            ch=rib+Qr@SEG['rib']; n1=ch+Qc@SEG['chest']; return rib,p0,ch,n1
        for it_ in range(4):                                            # come down until every planted paw is within reach
            rib,p0,ch,n1=chain(Qp,Ql,Qr,Qc,z); over=0.
            for j,(n,fr) in enumerate(LEG):
                w=1-F[j][1]
                if fr: r=ch+Qc@(G4('scap'+n)-G3('chest')); lim=.432
                else: r=p0+Qp@(G3('fem'+n)-G3('pelvis')); lim=.505
                d=F[j][0]-r; h=max(0,lim*lim-d.x**2-d.y**2)**.5; over=max(over,(-d.z-h)*w)
            if over<=.001 or sit>.5: break
            z-=min(.05,over)
        B['loin']=(Ql,p0); B['pelvis']=(Qp,p0); B['rib']=(Qr,rib); B['chest']=(Qc,ch)
        # head keeps level; the neck carries it there
        nk=C['neck']; cb=C['chest']; Qh=rz(look[2])@rx(look[0]+cb*.18+(0 if sit<.5 else .06))@ry(look[1]); Qn1=rz(look[2]*.22+yw)@rx(cb*.55+nk*.8+look[0]*.25); Qn2=rz(look[2]*.55)@rx(cb*.30+nk*.6+look[0]*.45)@ry(look[1]*.4)
        n2=n1+Qn1@SEG['neck1']; hd_=n2+Qn2@SEG['neck2']; B['neck1']=(Qn1,n1); B['neck2']=(Qn2,n2)
        sd_p=Qp@Vector((1,0,0)); sd_c=Qc@Vector((1,0,0))
        for j,(n,fr) in enumerate(LEG):
            T,sw,pit,al,yaw=F[j]; toe='paw' if fr else 'toe'; x=-1 if n=='.L' else 1
            if fr:
                top=ch+Qc@(G3('scap'+n)-G3('chest')); d=T-top; ang=math.atan2(d.y,-d.z)-math.atan2(G3('paw'+n).y-G3('scap'+n).y,G3('scap'+n).z-G3('paw'+n).z); Qs=Qc@rx(clamp(ang*.42-C['chest']*.35,-.55,.5)+.10*sw); sh=top+Qs@SEG['scap'+n]
                m=SEG['mcp'+n].length; l2=SEG['hum'+n].length; l3=SEG['rad'+n].length; lean=math.atan2(-(T-sh).y,-(T-sh).z)                   # forearm line decides the wrist
                for it_ in range(7):
                    fold=.22+.10*lean+1.45*sw-(.55-.09*it_)*0; k_=(1-it_/6)*1.; a=mixf(-lean*.9,fold,k_); wr=T+Vector((0,cos(1.5708-a)*m,sin(1.5708-a)*m)) if True else T
                    if (wr-sh).length<(l2+l3)*.992: break
                if (wr-sh).length>(l2+l3)*.999: wr=sh+(wr-sh).normalized()*(l2+l3)*.999
                eb=two(sh,wr,l2,l3,Vector((0,1,.12))); T2=wr+(T-wr).normalized()*m; side=sd_c
                B['scap'+n]=(Qs,top); B['hum'+n]=(aim(SEG['hum'+n],eb-sh,side),sh); B['rad'+n]=(aim(SEG['rad'+n],wr-eb,side),eb); B['mcp'+n]=(aim(SEG['mcp'+n],T2-wr,side),wr); B[toe+n]=(rz(yaw)@rx(pit*.9),T2)
            else:
                hp=p0+Qp@(G3('fem'+n)-G3('pelvis')); m=SEG['mtt'+n].length; l1=SEG['fem'+n].length; l2=SEG['tib'+n].length; d=T-hp; back=math.atan2(d.y,-d.z); a0=.38+.62*back*(1 if back>0 else .35)*(0 if sit>.5 else 1)+al+.50*sw+max(0,.36-d.length)*2.2*(1-sit)
                if sit>.5: a0=1.36
                for it_ in range(8):
                    a=mixf(a0,-back*.95,it_/7) ; hk=T+Vector((0,sin(a)*m,cos(a)*m))
                    if (hk-hp).length<(l1+l2)*.99: break
                if (hk-hp).length>(l1+l2)*.999: hk=hp+(hk-hp).normalized()*(l1+l2)*.999
                kn=two(hp,hk,l1,l2,Vector((x*(.22+.25*sit),-1,.25))); T2=hk+(T-hk).normalized()*m; side=sd_p
                B['fem'+n]=(aim(SEG['fem'+n],kn-hp,side),hp); B['tib'+n]=(aim(SEG['tib'+n],hk-kn,side),kn); B['mtt'+n]=(aim(SEG['mtt'+n],T2-hk,side),hk); B[toe+n]=(rz(yaw)@rx(pit*.9),T2)
        p=p0+Qp@(G3('tail0')-G3('pelvis')); Q=rz(-yw*.5)@rx(C['pel']*(1 if sit>.5 else .35))
        for i in range(5): Q=Q@rz(tw[i])@rx(tp[i]*(.42 if i==0 else .145)-curl*.30*(i>0)); B['tail%d'%i]=(Q,p); p=p+Q@SEG['tail%d'%i]
        return dict(B=B,body=(Qr,rib+Qr@(Vector((0,0,.44))-G3('rib'))),neck=(Qn1,n1+Qn1@(Vector((0,-.3,.56))-G3('neck1'))),head=(Qh,hd_),ear=ear)

def perform(s_,chars,fn,n,ride=False):
    """play the shot silently to learn every path, then solve; a rider is learnt again on top of the solved dog"""
    def play(cs):
        for k in chars: k.raw=[]
        for f in range(n):
            for k in chars: k.cur=f
            fn(f/24,f/24,f/n)
        for c in cs:
            if len(c.raw)==n: c.bake(); c.live=True
            elif c.raw: raise RuntimeError(f'{s_}: posed {len(c.raw)} times in {n} frames')
    for c in chars: c.reset()
    if ride: play(chars[:1]); play(chars[1:])
    else: play(chars)
