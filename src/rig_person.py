"""Aino and Ukki on a human skeleton."""
import ghib,lib,rig; from lib import *; from ghib import *; from rig import *; from mathutils import Euler
def bind(o,wf,arm,it=0):
    """skin an existing mesh: wf(x,y,z)->{bone:weight}; it = rounds of weight smoothing over the surface"""
    me=o.data; nv=len(me.vertices); P=np.empty(nv*3,'f'); me.vertices.foreach_get('co',P); R_=[wf(*map(float,p)) for p in P.reshape(-1,3)]; B=sorted({b for r in R_ for b in r}); W=np.array([[r.get(b,0.) for b in B] for r in R_])
    if it:
        E=np.empty(len(me.edges)*2,'i'); me.edges.foreach_get('vertices',E); a,b=E.reshape(-1,2).T; dg=np.bincount(np.r_[a,b],minlength=nv)[:,None]+1e-9
        for _ in range(it): S=np.zeros_like(W); np.add.at(S,a,W[b]); np.add.at(S,b,W[a]); W=.4*W+.6*S/dg
    W/=W.sum(1,keepdims=True)
    for j,b in enumerate(B):
        g=o.vertex_groups.new(name=b); w=np.round(W[:,j]*100)/100
        for q in np.unique(w):
            if q>0: g.add(np.nonzero(w==q)[0].tolist(),float(q),'REPLACE')
    m=o.modifiers.new('arm','ARMATURE'); m.object=arm; m.use_deform_preserve_volume=True; o.modifiers.move(len(o.modifiers)-1,0)
def toroot(o,root):
    """bake an object's place into its mesh, in character space"""
    bpy.context.view_layer.update(); M=root.matrix_world.inverted()@o.matrix_world; o.data.transform(M); o.parent=root; o.matrix_basis=Matrix(); o.matrix_parent_inverse=Matrix()
class Person(ghib.Person,Track):
    def __init__(s,kind):
        a0=set(D.objects); ghib.Person.__init__(s,kind); s.reset(); H=s.H; k=s.k; h=H['hip']; w=H['w']; A=H['arm']; g=H['leg']; sh=H['sh']-.02; lr=.042 if k else .078; ar=.036 if k else .056; ank=h-2*g+g*.36; hx=w*.55; s.ank=ank
        new=[o for o in D.objects if o not in a0]; nm=lambda o:o.name.split('.')[0]; bpy.context.view_layer.update()
        T=[o for o in new if o.type=='MESH' and nm(o) in('ua','elb','shd','la','ul','kn','ll')]; coatm=next(o for o in new if nm(o)==kind+'torso').data.materials[0]; pant=next(o for o in new if o.type=='MESH' and nm(o)=='ul').data.materials[0]
        new=[o for o in new if o not in T]
        for o in T: ghib.OUT[:]=[x for x in ghib.OUT if x[0]!=o]; D.objects.remove(o)
        z1,z2=mixf(h,H['sh'],.22),mixf(h,H['sh'],.56); s.rd={}                                              # rest: arms held out so sleeves do not melt into the coat
        B={'pelvis':((0,0,h),(0,0,z1)),'spine':((0,0,z1),(0,0,z2)),'chest':((0,0,z2),(0,0,H['sh'])),'skirt':((0,0,h+.05),(0,0,h-.06))}
        for x,n in sL:
            d=Vector((x*.80,0,-.60)); p=Vector((x*w,0,sh)); B['uarm'+n]=(tuple(p),tuple(p+d*A)); B['farm'+n]=(tuple(p+d*A),tuple(p+d*A*2)); s.rd[n]=d; q=Vector((x*hx,0,h)); B['thigh'+n]=(tuple(q),(x*hx,0,h-g)); B['shin'+n]=((x*hx,0,h-g),(x*hx,.006,ank)); B['foot'+n]=((x*hx,.006,ank),(x*hx,-lr*1.4,h-2*g+.005))
        s.B=B; s.sk=Skel(kind+'arm',B,s.root); s.ball=Vector((0,-lr*1.35,h-2*g+.004))
        # coat: torso and sleeves in one skin
        tor=next(o for o in new if nm(o)==kind+'torso'); toroot(tor,s.root); vs=[v.co.copy() for v in tor.data.vertices]; fs=[tuple(p.vertices) for p in tor.data.polygons if p.material_index==0]
        def make():
            V_=[Vector((v.x,v.y*.84,v.z)) if False else v for v in vs]; F_=list(fs); parts=[]
            for x,n in sL:
                a,b=map(Vector,B['uarm'+n]); c=Vector(B['farm'+n][1]); d=s.rd[n]; parts.append(tube('t',[a-d*ar*1.2,a-d*ar*.9,a,a.lerp(b,.5),b,b.lerp(c,.45),b.lerp(c,.82),b.lerp(c,.9),b.lerp(c,.905)],[ar*.2,ar*.9,ar*1.12,ar*1.05,ar*1.04,ar*1.12,ar*1.36,ar*1.36,.001],None,None,20))
            for o in parts: j=len(V_); V_=V_+[v.co.copy() for v in o.data.vertices]; F_=F_+[tuple(i+j for i in p.vertices) for p in o.data.polygons]; D.objects.remove(o)
            o=mesh(kind+'coat',V_,F_,None); r=o.modifiers.new('r','REMESH'); r.mode='VOXEL'; r.voxel_size=.0065 if k else .010; q=o.modifiers.new('s','SMOOTH'); q.iterations=3; q.factor=.5; me=D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data=me; return o
        v,f=ghib.cached(repr(('coat',kind,3)),make); ct=npmesh(kind+'coat',v,f,coatm); ct.parent=s.root; ghib.OUT[:]=[x for x in ghib.OUT if x[0]!=tor]; new.remove(tor); D.objects.remove(tor)
        def tw(x,y,z):
            ax=abs(x); n='.L' if x<0 else '.R'; a=Vector(B['uarm'+n][0]); d=s.rd[n]; P_=Vector((x,y,z)); u=(P_-a).dot(d); off=(P_-a-d*u).length; r={}
            arm=smooth((u+ar*.2)/(ar*1.9))*(1-smooth((off-ar*1.55)/(ar*.9)))
            if z>=h: t1=smooth((z-z1+.03)/.09) ; t2=smooth((z-z2+.045)/.10); r={'pelvis':1-t1,'spine':t1*(1-t2),'chest':t2}
            else:
                q=smooth((h+.02-z)/(.11 if k else .16)); side=smooth(.5+x/(hx*2.4)); fr=smooth(.5-y/(w*1.6)); tq=q*(.52+.36*fr); r={'pelvis':1-q*.96,'skirt':q*.96-tq,'thigh.R':tq*side,'thigh.L':tq*(1-side)}
            if arm>0: e=smooth((u-A+ar*.75)/(ar*1.5)); r={b:c*(1-arm) for b,c in r.items()}; r['uarm'+n]=arm*(1-e); r['farm'+n]=arm*e
            return r
        bind(ct,tw,s.sk.o,8); ink(ct); s.coat=ct
        for o in new:
            if o.type=='MESH' and nm(o) in('seam','btn'): toroot(o,s.root); bind(o,lambda x,y,z:tw(0,y,z),s.sk.o)
        # trousers and boots
        P=[((0,0,h-.0),(w*.80,lr*1.5,lr*1.15),'pelvis')]
        for x,n in sL: P+=limb((x*hx,0,h-.01),(x*hx,0,h-g),lr*1.16,lr*1.0,'thigh'+n,7)+limb((x*hx,0,h-g),(x*hx,.004,ank-.01),lr*1.0,lr*.88,'shin'+n,7)
        P=[tuple(tuple(round(float(q),4) for q in y) if not isinstance(y,str) else y for y in p) for p in P]; BB={b:B[b] for b in('pelvis','thigh.L','thigh.R','shin.L','shin.R')}
        tr=skin(kind+'trousers',P,[],BB,pant,s.root,.0075 if k else .012,3,lr*.42); m=tr.modifiers.new('arm','ARMATURE'); m.object=s.sk.o; m.use_deform_preserve_volume=True; ink(tr)
        for o in [o for o in new if nm(o)=='boot']:
            x=(D.objects.get(o.name).matrix_world.translation-s.root.matrix_world.translation).x; n='.L' if x<0 else '.R'; toroot(o,s.root); bind(o,lambda x_,y,z,n=n:(lambda q:{'shin'+n:q,'foot'+n:1-q})(smooth((z-ank+.012)/(g*.34))),s.sk.o)
        s.hands=[o for o in new if nm(o)=='hand']; ar=.036 if s.k else .056; z0=-s.H['arm']-ar*.55
        for o in s.hands:                                            # fingers that open and close
            o.shape_key_add(name='open'); key=o.shape_key_add(name='grip'); key.slider_max=1.
            for v,q in zip(o.data.vertices,key.data):
                c=z0-v.co.z
                if c>0: an=2.3*min(1.1,c/(ar*1.05)); e=max(an,1e-4); q.co=(v.co.x*(1-.10*min(1,an)),v.co.y*cos(an)-c*(1-cos(an))/e,z0-c*sin(an)/e+v.co.y*sin(an))
        for q in(s.body,s.neck,s.head): q.parent=s.root; q.rotation_mode='QUATERNION'
        for u,l,x in s.arms: l.parent=s.root; l.rotation_mode='QUATERNION'
        # hair swings behind the head
        s.hk=None
        if k:
            r=H['r']; hb={'h0':((0,0,0),(0,0,.05)),'h1':((0,.02,r*.1),(0,.02,-r*.6))}; s.hk=Skel('hairarm',hb,s.head); bind(s.hair,lambda x,y,z:(lambda q:{'h1':q,'h0':1-q})(smooth((r*.12-z)/(r*1.15))*smooth((y+r*.75)/(r*.6))),s.hk.o)
        s.show(s.solve([dict(mode='stand',t=0,look=(0,0,0),arms=None,loc=Vector(),rot=Euler(),sc=1.,wind=.6)]*3)[1])
    def pose(s,mode,t,mouth=0,look=(0,0,0),blink=False,brow=0,gaze=(0,0),arms=None,wind=.6,smile=.3,grip=None):
        s.log(mode=mode,t=t,look=look,arms=arms,wind=wind,mouth=mouth,grip=grip)
        if s.play is not None and s.live:
            s.show(s.play[min(s.cur,len(s.play)-1)]); smile=-1 if brow>.6 else smile; s.art(mouth,blink,brow,gaze,smile)
            if s.k: s.tailr.wave(t,wind)
    def bake(s): s.play=s.solve(s.raw); s.raw=[]
    def show(s,F):
        s.sk.show(F['B'])
        for e,(Q,p) in((s.body,F['body']),(s.neck,F['neck']),(s.head,F['head'])): e.location=p; e.rotation_quaternion=Q.to_quaternion()
        for (u,l,x),(Q,p,dr),ho in zip(s.arms,F['farm'],s.hands): l.location=p; l.rotation_quaternion=Q.to_quaternion(); Rw=rx(dr[0])@ry(dr[1]); w=Vector((0,0,-s.H['arm']*.92)); ho.rotation_euler=Rw.to_euler(); ho.location=w-Rw@w; ho.data.shape_keys.key_blocks['grip'].value=clamp(F['grip'],0,1)
        if s.hk: a,b=F['hair']; s.hk.show({'h0':(I3,Vector((0,0,0))),'h1':(rx(a)@ry(b),s.hk.b['h1'][0])})
    def solve(s,raw):
        H=s.H; h=H['hip']; hx=H['w']*.55; g=H['leg']; n0=len(raw); N=n0+2*PAD; A=[raw[int(clamp(f-PAD,0,n0-1))] for f in range(N)]; ks=h/.40
        L=np.array([a['loc'][:] for a in A]); E=np.unwrap(np.array([a['rot'][:] for a in A]),axis=0); K=np.array([a['sc'] for a in A])
        if n0>2:
            va=L[PAD+1]-L[PAD]; vb=L[PAD+n0-1]-L[PAD+n0-2]
            for i in range(PAD): L[i]=L[PAD]+va*(i-PAD); L[N-1-i]=L[PAD+n0-1]+vb*(PAD-i)
        v2=np.gradient(L,axis=0)/DT; sp=blur(np.hypot(v2[:,0],v2[:,1]),2)/ks; mode=[a['mode'] for a in A]; gait=['stand' if m=='run' and sp[i]<.25 else 'walk' if m=='run' and sp[i]<1.1 else m for i,m in enumerate(mode)]; kinds=sorted(set(gait)); wt={k:blur(np.array([float(x==k) for x in gait]),2.4) for k in kinds}
        M=[Matrix.LocRotScale(Vector(L[i]),Euler(E[i]).to_quaternion(),Vector((K[i],)*3)) for i in range(N)]; Mi=[m.inverted() for m in M]
        SL=lambda k,v:(.40+.55*v) if k=='walk' else (.70+.34*v); ph={}; FT={}
        for k in kinds:
            if k in('run','walk'): ph[k]=np.concatenate([[0],np.cumsum([sp[i]/SL(k,max(sp[i],.3)) for i in range(1,N)])*DT]); FT[k]=s.steps(k,ph[k],sp,SL,M,Mi,L,N,ks)
            elif k=='stand': FT[k]=s.stepper(M,Mi,L,N,ks)
        base=np.zeros((N,2,3)); lean=np.zeros(N); zb=np.zeros(N); yw=np.zeros(N); side=np.zeros(N)
        for i in range(N):
            t=(i-PAD)*DT if n0>3 else 0; T_=A[i]['t']
            for k in kinds:
                w=wt[k][i]
                if w<1e-3: continue
                p=ph[k][i] if k in ph else 0; S=sin(2*pi*(p-.05)); ar=[(0,.14,-.18),(0,.14,-.18)]
                if k=='run': a=.95; ar=[(-.1+S*a,.16,-1.45+.35*S),(-.1-S*a,.16,-1.45-.35*S)]; lean[i]+=w*(.17+.03*cos(4*pi*p)); zb[i]+=w*(-.018+.026*cos(4*pi*(p-.42)))*ks; yw[i]+=w*.20*S
                elif k=='walk': a=.45; ar=[(S*a,.13,-.28),(-S*a,.13,-.28)]; lean[i]+=w*.04; zb[i]+=w*(-.006+.008*cos(4*pi*(p-.30)))*ks; yw[i]+=w*.10*S
                elif k=='sit': ar=[(.35,.25,-.1)]*2; lean[i]+=w*(-.10+.012*sin(t*2.2))
                elif k=='float': ar=[(-2.3+.3*sin(T_*3),-.55,-.3),(-2.0+.3*sin(T_*2.7+1),-.75,-.4)]; lean[i]+=w*.12*sin(T_*2); side[i]+=w*.06*sin(T_*1.6)
                elif k=='ride': ar=[(-.95,.15,-.35)]*2; lean[i]+=w*(.34+.05*sin(T_*11))
                else: b=sin(t*2.4); lean[i]+=w*.010*b; zb[i]+=w*(-.004+.0015*b)*ks; side[i]+=w*.022*sin(t*.75); ar=[(.02*b,.15+.012*b,-.22),(.02*b,.15+.012*b,-.22)]
                base[i]+=w*np.array(ar)
        given=blur(np.array([1. if a['arms'] is not None else 0. for a in A]),2.); G_=np.array([a['arms'] if a['arms'] is not None else base[i] for i,a in enumerate(A)],float); arm=base*(1-given[:,None,None])+G_*given[:,None,None]
        run_=sum((wt[k] for k in kinds if k in('run','walk')),np.zeros(N)); sa=spring(arm.reshape(N,-1),3.0,.58).reshape(N,2,3); arm=sa*(1-run_[:,None,None])+arm*run_[:,None,None]
        look=spring([a['look'] for a in A],2.8,.62); lookc=spring([a['look'] for a in A],1.6,.9); da=np.gradient(arm,axis=0)/DT; tilt=np.gradient(blur(look[:,2],1))/DT
        up=blur(L[:,2]+zb,1); acc=np.clip(np.gradient(np.gradient(up))/DT**2,-20,20); fw=np.gradient(blur(sp,2))/DT; hp=spring(np.c_[-.55*look[:,0]-.020*acc-.05*np.clip(sp,0,3)-.02*np.clip(fw,-6,6),.07*np.clip(tilt,-6,6)],2.4,.30); sk=spring(np.c_[lean*.4+.012*acc-.05*np.clip(sp,0,3),side*0],2.0,.35)
        GP=dict(run=.80,walk=.45,stand=.30,float=.08,ride=1.,sit=.40); gp=blur(np.array([a['grip'] if a.get('grip') is not None else GP.get(m,.3) for a,m in zip(A,gait)]),2.2); br=np.zeros(N); mo=[a.get('mouth',0) for a in A]
        for i in range(8,N):                                         # a breath before she speaks
            if mo[i]>.12 and max(mo[i-8:i])<=.12: br+=np.exp(-.5*((np.arange(N)-i+4)/2.4)**2)
        lean=lean-.075*np.minimum(br,1); zb=zb+.008*np.minimum(br,1)*ks
        out=[]
        for i in range(PAD,PAD+n0):
            F=[]
            for j,(x,n) in enumerate(sL):
                p=Vector(); pit=0.; kp=Vector(); T_=A[i]['t']
                for k in kinds:
                    w=wt[k][i]
                    if w<1e-3: continue
                    if k in FT: q=FT[k][j][i]; pole=Vector((x*.10,-1,0))
                    elif k=='sit': q=(Vector((x*.085,-.292,s.ank+.0))*ks,-1.12); pole=Vector((x*.25,-.2,1))
                    else:
                        a,kn=((-.3+.35*sin(T_*3.4),.6),(.2+.35*sin(T_*3+2),.7))[j] if k=='float' else (-1.05,1.0); o_=.08 if k=='float' else .50; Q=Euler((a,-x*o_,0)).to_matrix(); hpz=Vector((x*hx,0,h if k!='sit' else .09)); kn_=hpz+Q@Vector((0,0,-g)); q=(kn_+Q@rx(kn)@Vector((0,0,-(h-g-s.ank))),a+kn+(.45 if k=='float' else .1)); pole=Q@Vector((0,-1,0))
                    p+=q[0]*w; pit+=q[1]*w; kp+=pole*w
                F.append((p,pit,kp))
            sit=sum(wt[k][i] for k in kinds if k=='sit'); s.gp=float(gp[i]); out.append(s.frame(i,F,lean[i],zb[i],yw[i],side[i],arm[i],[arm[max(0,i-1),j,2] for j in(0,1)],da[i],look[i],lookc[max(0,i-2)],hp[i],sk[i],sit,h,ks))
        return out
    def footpos(s,P,M,Mi,pit):                   # P: world place of the ball of the foot
        q=Mi@P; r=Vector((0,.006,s.ank))-s.ball; return q+rx(pit)@r
    def steps(s,k,ph,sp,SL,M,Mi,L,N,ks):
        fi=np.arange(N); du=float(np.clip((.40 if k=='walk' else .40)*1./np.median([SL(k,max(v,.3)) for v in sp]),.26,.62)); res=[]; hx=s.H['w']*.55
        for j,(x,n) in enumerate(sL):
            off=0. if j==0 else .5; r=[]; cache={}
            def plant(n_):
                if n_ not in cache: mid=float(np.interp(n_+off+du/2,ph,fi)); a=int(clamp(int(mid),0,N-2)); u=mid-a; hh=Vector((x*hx*.7,s.ball.y+(-.02),0)); P=(M[a]@hh).lerp(M[a+1]@hh,u); P.z=ground(P.x,P.y,L[a][2]*(1-u)+L[a+1][2]*u)+s.ball.z; cache[n_]=P
                return cache[n_]
            big=k=='run'
            for i in range(N):
                y=ph[i]-off; n_=math.floor(y); f=y-n_
                if f<du: u=f/du; pit=-.28*(1-smooth(u/.22))+(.95 if big else .75)*smooth((u-.55)/.45); r.append((s.footpos(plant(n_),M[i],Mi[i],pit),pit))
                else:
                    u=(f-du)/(1-du); P=plant(n_).lerp(plant(n_+1),.4*u+.6*smooth(u)); up=((.16 if big else .055)*sin(pi*u**.75)+.02*sin(pi*u))*ks; P=P+Vector((0,0,up)); pit=(.95 if big else .75)*(1-smooth(u/.8))+(.5 if big else 0)*sin(pi*u)*(1-u)-.28*smooth((u-.55)/.45); r.append((s.footpos(P,M[i],Mi[i],pit),pit))
            res.append(r)
        return res
    def stepper(s,M,Mi,L,N,ks):
        hx=s.H['w']*.55; tg=lambda j,i:(lambda P:Vector((P.x,P.y,ground(P.x,P.y,L[i][2])+s.ball.z)))(M[i]@Vector((sL[j][0]*hx*1.12,s.ball.y,0))); P=[tg(0,0),tg(1,0)]; st=None; res=[[],[]]
        for i in range(N):
            e=[(tg(j,i)-P[j]).length for j in(0,1)]; lift=L[i][2]-ground(L[i][0],L[i][1],L[i][2])
            if st is None and max(e)>.07*ks: j=0 if e[0]>e[1] else 1; st=(j,i,P[j].copy())
            for j in(0,1):
                if st and st[0]==j:
                    u=(i-st[1]+1)/6.
                    if u>=1: P[j]=tg(j,i); st=None; res[j].append((s.footpos(P[j],M[i],Mi[i],0),0.))
                    else: q=st[2].lerp(tg(j,i),smooth(u)); q.z+=.05*ks*sin(pi*u); pt=.45*sin(pi*u)*(1-u); res[j].append((s.footpos(q,M[i],Mi[i],pt),pt))
                else: res[j].append((s.footpos(P[j],M[i],Mi[i],0),0.))
        return res
    def frame(s,i,F,lean,z,yw,side,arm,el,da,look,lookc,hair,sk,sit,h,ks):
        B=s.B; V3=lambda k,j=0:Vector(B[k][j]); O={}; Lm={k:(V3(k,1)-V3(k)) for k in B}
        Qp=rz(yw*.45)@rx(lean*.45-(.0)*sit)@ry(side); Qs=rz(-yw*.1+lookc[2]*.08)@rx(lean*.8)@ry(side*.2); Qc=rz(-yw*.65+lookc[2]*.20)@rx(lean*1.1+lookc[0]*.08)@ry(-side*.7+lookc[1]*.12)
        p0=Vector((side*.35*ks,0,h+z)).lerp(Vector((0,0,.09*ks)),sit)
        for it_ in range(4):
            over=0.
            for j,(x,n) in enumerate(sL): r=p0+Qp@(V3('thigh'+n)-V3('pelvis')); d=F[j][0]-r; lim=(Lm['thigh'+n].length+Lm['shin'+n].length)*.997; hh=max(0,lim*lim-d.x**2-d.y**2)**.5; over=max(over,-d.z-hh) if d.length>lim and d.z<0 else over
            if over<1e-3 or sit>.5: break
            p0.z-=min(over,.05*ks)
        p1=p0+Qp@Lm['pelvis']; p2=p1+Qs@Lm['spine']; p3=p2+Qc@Lm['chest']; O.update(pelvis=(Qp,p0),spine=(Qs,p1),chest=(Qc,p2),skirt=(Qp@rx(clamp(sk[0],-.45,.35)),p0+Qp@(V3('skirt')-V3('pelvis'))))
        nk=Matrix((I3[0],I3[1],I3[2])); Qh=rz(look[2])@rx(look[0]+lean*.35)@ry(look[1]); Qn=rz(mixf(0,look[2],.45))@rx(lean*.7+look[0]*.4)@ry(look[1]*.4); np_=p3+Qc@Vector((0,0,.03)); hp_=np_+Qn@Vector((0,0,s.H['hz']-s.H['sh']-.03)); farm=[]
        for j,(x,n) in enumerate(sL):
            a,o,e=arm[j]; o=o+max(0,(.44 if s.k else .22)-o)*smooth((1.15-abs(a))/.6); shr=clamp((-a-1.2)*.10,0,.12); top=p2+Qc@(V3('uarm'+n)-V3('chest')+Vector((0,0,shr*.35*ks))); Qx=Qc@Euler((a,-x*o,0)).to_matrix(); hang=aim(s.rd[n],Vector((0,0,-1)),Vector((0,-1,0)),Vector((0,-1,0))); eb=top+Qx@Vector((0,0,-s.H['arm'])); Qf=Qx@rx(el[j]); O['uarm'+n]=(Qx@hang,top); O['farm'+n]=(Qf@hang,eb); farm.append((Qf,eb,(clamp(-.045*(da[j][2]+da[j][0]),-.55,.55),clamp(x*.05*da[j][1],-.4,.4))))
            T,pit,pole=F[j]; r=p0+Qp@(V3('thigh'+n)-V3('pelvis')); kn=two(r,T,Lm['thigh'+n].length,Lm['shin'+n].length,pole); d=T-r; mx=(Lm['thigh'+n].length+Lm['shin'+n].length)*.9995
            if d.length>mx: T=r+d.normalized()*mx
            sd_=pole.cross(T-r) if False else (T-r).cross(pole); sd_=sd_ if sd_.x>0 else -sd_
            if sd_.length<1e-4: sd_=Vector((1,0,0))
            O['thigh'+n]=(aim(Lm['thigh'+n],kn-r,sd_.normalized()),r); O['shin'+n]=(aim(Lm['shin'+n],T-kn,sd_.normalized()),kn); O['foot'+n]=(rz(x*.10*(1-sit))@rx(pit),T)
        return dict(B=O,body=(Qc,p2+Qc@(Vector((0,0,h))-V3('chest'))),neck=(Qn,np_),head=(Qh,hp_),farm=farm,grip=getattr(s,'gp',.3),hair=(clamp(hair[0],-.5,.5),clamp(hair[1],-.45,.45)))
