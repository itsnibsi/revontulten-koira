import math
import ghib,lib,rig; from lib import *; from ghib import *; from rig import Dog,rx,rz; from rig_person import Person; from rig_alien import Alien
sm=lambda u,a=0,b=1:(lambda x:x*x*(3-2*x))(max(0,min(1,(u-a)/(b-a))))
lp=lambda a,b,u:a+(b-a)*u
def L3(a,b,u): return tuple(lp(x,y,u) for x,y in zip(a,b))
hd=lambda dx,dy:math.atan2(dx,-dy)
W={}; G={}
ENV={}
def envl(i):
    if i not in ENV:
        w=wave.open(f'vo/{i}.wav'); a=np.frombuffer(w.readframes(w.getnframes()),'<i2')/32768; h=4000; a=a[:len(a)//h*h].reshape(-1,h); e=np.sqrt((a**2).mean(1)); ENV[i]=np.clip(e/(e.max()*.75+1e-6),0,1)
    return ENV[i]
CUR={'lines':[]}
def talk(pref,t):
    for i,o in CUR['lines']:
        if i[0]==pref:
            k=int((t-o)*12)
            if 0<=k<len(envl(i)): return float(envl(i)[k])
    return 0
def grp(name,fn,*a,**k):
    b=set(D.objects); t_=__import__('time').time(); r=fn(*a,**k); print('B',name,round(__import__('time').time()-t_,1),flush=True); G[name]=[o for o in D.objects if o not in b]; return r
IZ=2000
def interior():
    dk=mat('iwall','#5b7a8c',.45,.18,.9,metal=.55,bump=.45); br=mat('ibrass','#e0a448',.3,.25,2,metal=.9); lib.IG=gl=glow('iglow','#4fe6d2',5); lib.IW=gw=glow('iwarm','#ffa14a',7); r=empty('int'); r.location=(0,0,IZ)
    fl=mat('ifloor','#33475e',.13,.2,.7,metal=.6); lathe('fl',[(0,0),(13.5,0)],fl,r,96)
    for q in(2.6,5.2,9.4): lathe('fr',[(q,.012),(q+.07,.02),(q+.14,.012)],gl,r,96)
    lathe('wl',[(13,0),(13,1.3),(12.6,1.5)],dk,r,64); lathe('wt',[(12.5,1.5),(12.6,1.62),(12.7,1.5)],br,r,64)
    for i in range(16):
        a=(i+.5)*pi/8; p=[(13*cos(b)**.7,9*sin(b)) for b in np.linspace(0,1.5,14)]; tube('rib',[(q*cos(a),q*sin(a),z) for q,z in p],[.42-.018*k for k in range(14)],dk,r,8); tube('ribg',[((q-.42)*cos(a),(q-.42)*sin(a),z-.1) for q,z in p[1:11]],[.045]*10,gw if i%4==0 else gl,r,6)
        for h in(4.2,6.7): 
            pass
    for k in(4,8,11): q,z=13*cos(np.linspace(0,1.5,14)[k])**.7,9*sin(np.linspace(0,1.5,14)[k]); lathe('hoop',[(q-.2,z-.2),(q+.15,z),(q-.2,z+.2)],dk,r,64)
    rr=random.Random(5)
    for i in range(26):
        a=rr.uniform(0,6.28); q=rr.uniform(5.5,11); zt=rr.uniform(4.2,6.6); tube('chain',[(q*cos(a),q*sin(a),9),(q*cos(a),q*sin(a),zt)],[.015]*2,br,r,5); lathe('lant',[(.02,.32),(.16,.2),(.2,0),(.14,-.2),(.03,-.28)],gw if i%3 else gl,r,12,(q*cos(a),q*sin(a),zt-.3)).scale=(.7,.7,.7)
    p=empty('pod',r,(0,5,0)); lathe('podb',[(1.7,0),(1.6,.25),(1.2,.35),(1.05,.6),(.95,.62),(0,.62)],br,p,64); lathe('podr',[(1.12,.3),(1.2,.36),(1.12,.42)],gl,p,64); lathe('podt',[(1.0,3),(1.15,3.1),(.9,3.7),(.3,4.1),(.2,9)],br,p,64)
    m,n,out=newmat('glass'); lw=n('ShaderNodeLayerWeight',Blend=.25); e=n('ShaderNodeEmission',Color=(.3,1,.9,1),Strength=n.math('MULTIPLY_ADD',lw.outputs['Facing'],.9,.03)); n.set(out.inputs[0],n('ShaderNodeAddShader',i0=e,i1=n('ShaderNodeBsdfTransparent'))); m.surface_render_method='BLENDED'; m.use_backface_culling=True
    W['glass']=lathe('glass',[(.92,.6),(.95,1.8),(.92,3.05)],m,p,48); W['glass'].visible_shadow=False
    lib.IL=[]
    for loc,c,en,sz in(((0,4.0,IZ+2.85),(.45,1,.9),70,.4),((-5,-1,IZ+5),(1,.62,.3),700,1.2),((6,2,IZ+4.5),(.2,.75,1),600,1.2),((0,-9,IZ+3.5),(.2,1,.8),420,.8),((0,3.2,IZ+.7),(.4,1,.9),35,.3)):
        l=D.lights.new('il','POINT'); l.color=c; l.energy=en; l.shadow_soft_size=.06; o=link(D.objects.new('il',l)); o.location=loc; lib.IL.append(l)
    l=D.lights.new('key','POINT'); l.color=(1,.84,.66); l.energy=0; l.shadow_soft_size=.4; l.use_shadow=False; W['key']=link(D.objects.new('key',l))
def corridor():
    r=empty('cor'); r.location=(60,0,IZ); dk=D.materials['iwall']; fl=D.materials['ifloor']; mesh('cf',[(-3,-12,0),(3,-12,0),(3,22,0),(-3,22,0)],[(0,1,2,3)],fl,r)
    for i in range(20):
        y=-10+i*1.6; tube('arch',[(2.1*cos(a)*(1.05 if sin(a)<.5 else 1),y,2.0*sin(a)*1.35-.1) for a in np.linspace(-.05,pi+.05,17)],[.3]*17,dk,r,8)
        if i%2: tube('archg',[(1.78*cos(a),y+.35,1.7*sin(a)*1.35) for a in np.linspace(.1,pi-.1,15)],[.03]*15,lib.IG if i%4==1 else lib.IW,r,6)
    lathe('cshell',[(2.5,-12),(2.5,22)],dk,r,24).rotation_euler=(-pi/2,0,0)
    ball('cend',(0,20,1.5),(1.4,.1,1.6),lib.IG,r)
    for y,c,e in((-3,(1,.6,.3),14),(4,(.3,1,.9),90),(13,(.3,1,.9),260)): l=D.lights.new('cl','POINT'); l.color=c; l.energy=e; l.shadow_soft_size=.3; o=link(D.objects.new('cl',l)); o.location=(60,y,IZ+2.2)
def build():
    clear(); ghib.tintgroup(); lib.world(); camera(); W['z']=h1(0,0); m=cloudmat()
    grp('land',terrain); grp('cot',lambda:W.__setitem__('cott',cottage(-15,13,.5)))
    def cl():
        for i,(x,z,s) in enumerate([(-300,120,105),(130,150,130),(430,105,95),(-560,150,130),(-90,95,55),(330,230,70)]): W['c%d'%i]=cloud(x,620+i*12,z,s,i+1,m)
    grp('clouds',cl)
    def sea():
        rr=random.Random(4)
        for i in range(70):
            a=rr.uniform(0,6.28); q=rr.uniform(40,560); o=link(D.objects.new('sea',W['c%d'%(i%6)].data)); s=rr.uniform(22,55)*(1+q/400); o.scale=(s,s*.9,s*.6); o.location=(q*cos(a),q*sin(a),rr.uniform(95,112)-q*.02); o.rotation_euler=(0,0,rr.uniform(-.4,.4))
    grp('sea',sea)
    av=lambda x,y:(np.hypot(x+15,y-13)<4.4)|(np.hypot(x+13.2,y-9.8)<1.6); grp('gM',grass,0,2,16,110000,52,80000,1.,av); grp('gF',grass,2,-42,20,80000,60,60000,.75)
    K=grp('kinds',treekinds); rr=random.Random(11)
    P=[(rr.uniform(-75,75),rr.uniform(-24,27),rr.uniform(.7,1.25),rr.randrange(5)) for _ in range(190)]; grp('tM',forest,[p for p in P if abs(p[0])>17 and not(-25<p[0]<-5 and 0<p[1]<22)]+[(-21,18,1.2,0),(-9.5,20,1,2),(-22,9,1,3)],K)
    P=[(rr.uniform(-60,60),rr.uniform(-75,-47),rr.uniform(.8,1.3),rr.choice([0,1,2,0,1,3])) for _ in range(120)]+[(x,-38.9+rr.uniform(-.3,.3),1,rr.choice([3,4])) for x in range(-38,40,5)]; grp('tF',forest,P,K)
    grp('rocks',lambda:[rock(0,25.5,.2,(2.6,3.4,1.9),1),rock(-3,24,-.6,(1.7,1.5,1.2),2),rock(3.2,26,-1,(2,1.7,1.3),3),rock(-22,-46.4,.2,(1.2,1,.9),4),rock(9,-46,.1,(1.5,1,1.1),5)])
    grp('skyo',ghib.stars); grp('aurora',aurora); W['d']=grp('dog',Dog); W['a']=grp('aino',Person,'aino'); W['u']=grp('ukki',Person,'ukki'); W['s']=grp('ship',Ship)
    def al(): W['A']=[Alien(0,True),Alien(1),Alien(2)]
    grp('aliens',al); grp('int',interior); grp('cor',corridor)
    W['stick']=grp('stickg',tube,'stick',[(-.2,0,0),(0,.01,.012),(.2,0,0)],[.014,.016,.011],D.materials['bark']); W['star']=grp('starg',ball,'fstar',(0,0,0),1,glow('fstar','#dffff4',30)); W['trail']=grp('trailg',ball,'ftrail',(0,0,0),1,glow('ftrail','#9fffe0',5))
    W['m']=grp('motes',Motes,420,.009,'#7dffd8',10); W['fly']=grp('fly',Motes,90,.011,'#ffe08a',14); W['gl']=grp('shard',Motes,150,.05,'#a5fff0',2.5); W['big']=grp('bigm',Motes,900,.22,'#8dffd9',14)
    W['turf']=grp('turf',Motes,112,.020,'#6fa04a',.8); W['turf'].q=W['turf'].q*np.array([1.7,.8,.35])
    W['roots']=grp('cord',lambda:[Root(i) for i in range(8)]); W['crack']=grp('crack',Crack)
    W['fs']=grp('fscarf',Ribbon,'fscarf',.055,.75,W['a'].scarfm)
    def wave_(): W['shock']=lathe('shock',[(.93,-.015),(1,0),(.93,.015)],glow('shock','#b0ffe8',10),None,96)
    grp('shockg',wave_)
    def road():
        m,n,out=newmat('road'); T=n.time(); u=n('ShaderNodeAttribute',{'attribute_name':'u'}).outputs['Fac']; v=n('ShaderNodeAttribute',{'attribute_name':'v'}).outputs['Fac']; nz=n('ShaderNodeTexNoise',Vector=n('ShaderNodeCombineXYZ',X=n.math('MULTIPLY',v,7.0),Y=n.math('ADD',n.math('MULTIPLY',u,14.0),n.math('MULTIPLY',T,1.2)),Z=0.0),Scale=1.0,Detail=4.0); k=n.math('MULTIPLY',nz.outputs[0],n.math('MULTIPLY',n.math('MULTIPLY',v,n.math('SUBTRACT',1.0,v)),n.math('MULTIPLY',n.math('POWER',n.math('SUBTRACT',1.0,u),1.4),12.0)))
        n.set(out.inputs[0],n('ShaderNodeAddShader',i0=n('ShaderNodeEmission',Color=n.ramp(v,[(0,(.1,1,.4,1)),(.5,(.05,.8,1,1)),(1,(.7,.2,1,1))]),Strength=k),i1=n('ShaderNodeBsdfTransparent'))); m.surface_render_method='BLENDED'; a=np.arange(79); q=80; W['road']=npmesh('road',np.zeros((160,3)),np.c_[a,a+1,a+q+1,a+q],m,{'u':np.tile(np.linspace(0,1,80),2),'v':np.repeat([0.,1.],80)}); W['road'].visible_shadow=False
    grp('roadg',road)
    ghib.outlined(G['ship']+G['aliens'],1.1); ghib.outlined([o for o in G['cot'] if not o.name.startswith(('win','plk'))],.7); ghib.outlined(G['rocks'],1.); ghib.outlined(G['stickg'],1)
    # cheap: thinner far crowd not needed
GR=['skyo','land','cot','clouds','sea','gM','gF','tM','tF','rocks','aurora','dog','aino','ukki','ship','aliens','int','cor','stickg','starg','trailg','motes','turf','fly','cord','crack','shard','bigm','fscarf','shockg','roadg']
M=['land','cot','clouds','gM','tM','rocks','aurora']; F=['land','clouds','gF','tF','rocks','aurora']; I=['int']; C=['cor']; SK=['sea','clouds','aurora']
def stage(gs,s_=''):
    SKY['suno'].data.use_shadow=s_ not in('32','33')
    for o in G.get('tF',[]): o.visible_shadow=s_ not in('15','16')      # trees must not strobe over a running dog; her own shadow stays
    W['d'].slow=SLOWRUN if s_ in('15','16') else 1.
    ghib.SOFT[0]=int(s_ in('01','02','03','04','05','07','35','36','37'))
    for g in [g for g in GR if g in G]:
        for o in G[g]: o.hide_render=(g not in gs) if g!='skyo' else s_ in('01','02','03','04','05','35','36','37','38','39')
    for g,L in ghib.ARTG.items():
        for o in L: o.hide_render=g not in gs
    for o in G.get('kinds',[]): o.hide_render=True
    W['a'].tear.hide_render=True; 
    if 'int' in G: W['glass'].hide_render='int' not in gs; W['key'].data.energy=0
    W['u'].medal.scale=(0,0,0); W['d'].aura(0); W['d'].root.scale=(1,)*3; W['a'].scarfon(True) if 'aino' in gs else 0
    SKY['fillo'].rotation_euler=SKY.setdefault('fr0',SKY['fillo'].rotation_euler.copy())
    inn='int' in gs or 'cor' in gs; palette('ship' if inn else 'space' if 'sea' in gs else 'night')
    if inn: SKY['sun'].energy=0; SKY['fill'].energy=.12
    SKY['aur'].outputs[0].default_value=0 if inn else 1.4
def moon(az,el):
    e,a=radians(el),radians(az); SKY['suno'].rotation_euler=Vector((sin(a)*cos(e),cos(a)*cos(e),sin(e))).to_track_quat('Z','Y').to_euler()
def seaz(dz):
    for o in G['sea']:
        if 'z0' not in o: o['z0']=o.location.z
        o.location.z=o['z0']+dz
def road(path):
    P=[Vector(p) for p in path]; a=[]; b=[]
    for i,p in enumerate(P):
        d=(P[min(i+1,79)]-P[max(i-1,0)]).normalized(); s=d.cross(Vector((0,0,1))).normalized()*(1.5+2.0*i/79); a.append(p-s); b.append(p+s)
    W['road'].data.vertices.foreach_set('co',np.array(a+b,'f').ravel()); W['road'].data.update()
def flies(t,cx=0,cy=3,r=9):
    q=W['fly'].rnd; x=cx+(q[:,0]-.5)*2*r+.5*np.sin(t*.7+q[:,3]*9); y=cy+(q[:,1]-.5)*2*r+.4*np.cos(t*.6+q[:,2]*9); W['fly'].put(np.c_[x,y,H(x,y)+.25+q[:,2]*1.3+.15*np.sin(t+q[:,3]*20)],.4+.8*np.maximum(0,np.sin(t*2+q[:,3]*30)))
def swirl(c,t,r=1.2,h=2.5,k=1.,sp=3):
    q=W['m'].rnd; u=(q[:,0]+t*.45*(.5+q[:,1]))%1; a=q[:,2]*6.28+t*sp+u*5; rr=r*(.35+.8*q[:,3])*(1-.4*u); W['m'].put(np.c_[c[0]+rr*np.cos(a),c[1]+rr*np.sin(a),c[2]+u*h],k*(1-u)*1.3*(.4+q[:,1]))
class Root:
    """a living root: two strands twisted together, bark, leaves and glowing buds; grows, coils, strains, withers"""
    def __init__(s,i,n=96,k=7):
        s.n,s.k,s.i=n,k,i; A=D.materials; bark=A.get('rbark') or mat('rbark','#7a5a3c',.8,.2,9); leaf=A.get('rleaf') or flat('rleaf','#7fae5a'); bud=A.get('rbud') or glow('rbud','#ffb14a',7)
        F=np.array([(a*k+b,a*k+(b+1)%k,(a+1)*k+(b+1)%k,(a+1)*k+b) for a in range(n-1) for b in range(k)]); s.o=[npmesh('root%d_%d'%(i,q),np.zeros((n*k,3)),F,bark) for q in(0,1)]
        rr=np.random.default_rng(i+40); s.nl=22; s.lu=np.sort(rr.uniform(.12,.97,s.nl)); s.la=rr.uniform(0,6.28,s.nl); s.ls=rr.uniform(.7,1.25,s.nl); L=np.arange(s.nl)[:,None]*6; s.l=npmesh('rleaf%d'%i,np.zeros((s.nl*6,3)),np.concatenate([L+[0,1,2,3],L+[0,3,4,5]]),leaf)
        s.nb=7; s.bu=np.linspace(.2,.93,s.nb); B=[(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)]; s.b=npmesh('rbuds%d'%i,np.zeros((s.nb*6,3)),np.concatenate([np.array(B)+q*6 for q in range(s.nb)]),bud)
        for o in s.o: ink(o,1.)
        ink(s.l,.7); s.kn=blurn(rr.uniform(.72,1.35,n),1.2)
    def all(s): return s.o+[s.l,s.b]
    def off(s):
        for o in s.all(): o.data.vertices.foreach_set('co',np.zeros(len(o.data.vertices)*3,'f')); o.data.update()
    def draw(s,P,r=.04,k=1.,tip=.22,leaf=1.,t=0.):
        """P control points from the ground to the tip; k how much of it has grown"""
        if k<=.02: return s.off()
        P=np.array([tuple(p) for p in P],float); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; u=np.linspace(0,1,s.n)
        Q=np.stack([np.interp(np.linspace(0,L[-1],240),L,P[:,j]) for j in range(3)],1)
        for _ in range(3): Q[1:-1]=Q[1:-1]*.4+.3*(Q[:-2]+Q[2:])
        Q=np.stack([np.interp(u*k*239,np.arange(240),Q[:,j]) for j in range(3)],1); O=Q[0].copy(); Q=Q-O
        d=np.gradient(Q,axis=0); d/=np.linalg.norm(d,axis=1,keepdims=True)+1e-9; a=np.cross(d,[.13,.21,.97]); a/=np.linalg.norm(a,axis=1,keepdims=True)+1e-9; b=np.cross(d,a); R=r*(1-(1-tip)*u**1.3)*s.kn*np.minimum(1,(1-u)*14+.05); w=np.arange(s.k)/s.k*6.283; tw=u*k*L[-1]*7+s.i
        for q,o in enumerate(s.o):
            g=tw+q*3.1416; m=(.42,.62)[q]; rr=R*(1.,.62)[q]; C=Q+(a*np.cos(g)[:,None]+b*np.sin(g)[:,None])*(R*m)[:,None]; o.location=O; o.data.vertices.foreach_set('co',(C[:,None]+rr[:,None,None]*(np.cos(w)[None,:,None]*a[:,None]+np.sin(w)[None,:,None]*b[:,None])).astype('f').ravel()); o.data.update()
        at=lambda x,v:np.stack([np.interp(x,u,v[:,j]) for j in range(3)],1); x=s.lu; p=at(x,Q); D_,A_,B_=at(x,d),at(x,a),at(x,b); n=A_*np.cos(s.la)[:,None]+B_*np.sin(s.la)[:,None]; RR=np.interp(x,u,R)[:,None]; z=np.clip((1-x)*k*L[-1]/.25,0,1)*s.ls*leaf*(.085+r*.7); z=z[:,None]; f=n*.8+D_*.55+np.array([0,0,.10])*np.sin(t*5+s.la)[:,None]; f/=np.linalg.norm(f,axis=1,keepdims=True); sd=np.cross(f,D_); sd/=np.linalg.norm(sd,axis=1,keepdims=True)+1e-9; p0=p+n*RR*.9
        V=np.stack([p0,p0+f*z*.35+sd*z*.26,p0+f*z*.75+sd*z*.18,p0+f*z,p0+f*z*.75-sd*z*.18,p0+f*z*.35-sd*z*.26],1); s.l.location=O; s.l.data.vertices.foreach_set('co',V.astype('f').ravel()); s.l.data.update()
        x=s.bu; p=at(x,Q); n=at(x,a)*np.cos(x*40)[:,None]+at(x,b)*np.sin(x*40)[:,None]; RR=np.interp(x,u,R)[:,None]; q=np.array([(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1.3),(0,0,-1.3)])*(.016+r*.22)*min(1,leaf); s.b.location=O; s.b.data.vertices.foreach_set('co',((p+n*RR*1.5)[:,None]+q[None]).astype('f').ravel()); s.b.data.update()
def blurn(x,sg): k=np.exp(-.5*(np.arange(-4,5)/sg)**2); return np.convolve(np.pad(x,4,'edge'),k/k.sum(),'valid')
def coil(c,ax,r,turns,ph=1.57,step=.42):
    """points winding round an axis"""
    ax=Vector(ax).normalized(); e=ax.cross(Vector((0,0,1))); e=e.normalized() if e.length>.05 else Vector((1,0,0)); f=ax.cross(e).normalized(); n=max(3,int(16*turns)); return [Vector(c)+r*(e*cos(x)+f*sin(x))+ax*(step*r*((x-ph)/6.283-turns/2)) for x in np.linspace(ph,ph+6.283*turns,n)]
def crawl(a,b,i,n=9):
    """a root breaking the floor on its way from a to b"""
    a,b=Vector(a),Vector(b); sd=(b-a).cross(Vector((0,0,1))).normalized(); return [a.lerp(b,u)+sd*.22*sin(u*7+i*2.3)*sin(pi*u)+Vector((0,0,.035+.05*sin(u*13+i))) for u in np.linspace(0,1,n)]
def leaves(c,t,v=3.,k=2.6,up=3.):
    """a burst of torn leaves and splinters"""
    q=W['turf'].rnd; a=q[:,0]*6.28; h=max(0,t); rr=v*(.2+q[:,1])*(1-math.exp(-1.8*h))/1.8; W['turf'].put(np.c_[c[0]+np.cos(a)*rr+.15*np.sin(h*6+a*3),c[1]+np.sin(a)*rr,np.maximum(IZ+.02,c[2]+up*(q[:,2]-.15)*(1-math.exp(-2.2*h))-1.1*h*h)],k*(.4+q[:,3])*(t>0)*max(0,1-h/2.6))
class Crack:
    """cracks in the glass tube, growing from the point that was hit"""
    def __init__(s,z=1.84):
        rr=random.Random(3); G_=[]
        for i in range(13):
            a=i/13*6.28+rr.uniform(-.2,.2); x=y=0.; L=0.
            for j in range(rr.randint(5,9)):
                l=rr.uniform(.09,.20); b=a+rr.uniform(-.5,.5); X,Y=x+l*cos(b),y+l*sin(b); G_.append((L,x,y,X,Y,.0055*(1-j/12)))
                if rr.random()<.55: c=b+rr.choice((-1,1))*rr.uniform(.5,1.1); m=rr.uniform(.07,.19); G_.append((L+l,X,Y,X+m*cos(c),Y+m*sin(c),.0028))
                x,y=X,Y; L+=l
        s.g=np.array(G_); s.z=z; n=len(G_); s.o=npmesh('crack',np.zeros((n*4,3)),np.arange(n*4).reshape(n,4),glow('crack','#f4fffb',9)); s.o.visible_shadow=False
    def draw(s,R):
        g=s.g; k=np.clip((R-g[:,0])/.15,0,1); X=g[:,1]+(g[:,3]-g[:,1])*k; Y=g[:,2]+(g[:,4]-g[:,2])*k; d=np.c_[X-g[:,1],Y-g[:,2]]; l=np.linalg.norm(d,axis=1)+1e-9; w=np.where(k>0,g[:,5],0); nx,ny=-d[:,1]/l*w,d[:,0]/l*w
        Q=np.stack([np.c_[g[:,1]+nx,g[:,2]+ny],np.c_[X+nx,Y+ny],np.c_[X-nx,Y-ny],np.c_[g[:,1]-nx,g[:,2]-ny]],1).reshape(-1,2); a=-1.5708+Q[:,0]/.965; z=np.clip(Q[:,1],-1.3,1.05); s.o.data.vertices.foreach_set('co',np.c_[.965*np.cos(a),5+.965*np.sin(a),IZ+s.z+z].astype('f').ravel()); s.o.data.update()
def neckw(up=.0):
    d=W['d']; M_=Matrix.LocRotScale(d.root.location,d.root.rotation_euler,d.root.scale); return M_@(d.neck.location+Vector((0,0,up))),M_@Vector((0,.12,.47)),d.root.scale.x
def shards(c,t,v=4.,k=1.,up=2.5):
    g=W['gl'].rnd; a=g[:,0]*6.28; h=max(0,t); r=v*(.25+g[:,1])*h; W['gl'].put(np.c_[c[0]+np.cos(a)*r,c[1]+np.sin(a)*r,np.maximum(IZ+.03,c[2]+(up*g[:,2]-.4)*h*1.6-4.5*h*h)],k*(.3+g[:,3])*(t>0)*max(0,1-h/1.6))
import os
SLOWRUN=float(os.environ.get('SLOW','1'))
def turf(t,sl=1.):
    """grass thrown up behind every landing paw"""
    q=W['turf'].rnd; n=len(q); p=np.full((n,3),-900.); k=np.zeros(n); ev=[e for e in getattr(W['d'],'touch',[]) if 0<=t-e[0]/24<.9/sl]
    for j,(f,P) in enumerate(ev[-n//14:]):
        a=slice(j*14,j*14+14); r=q[a]; h=(t-f/24)*sl; v=np.c_[-.5-1.9*r[:,0],(r[:,1]-.5)*1.5,1.0+1.7*r[:,2]]; p[a]=np.array(P)[None]+v*h+np.array([0,0,-4.9*h*h]); k[a]=(.5+r[:,3])*max(0,1-h/.75)
    W['turf'].put(p,k)
blinkf=lambda t,k=2.7:(t%k)<.1
def trim(used):
    """drop sets this pass does not film"""
    dead=[g for g in list(G) if g not in used and g in('land','cot','clouds','sea','gM','gF','tM','tF','rocks','aurora','int','cor','aliens','ship','kinds')]
    ids=set()
    for g in dead:
        for o in G.pop(g): ids.add(o.name)
    ghib.OUT[:]=[x for x in ghib.OUT if x[0].name not in ids]
    bpy.data.batch_remove([D.objects[n] for n in ids if n in D.objects]); bpy.data.batch_remove([m for m in D.meshes if m.users==0]); retime(); print('TRIM',dead,len(TIME),flush=True)
def retime():
    """look the time nodes up again: removing data can invalidate stored node handles"""
    T=[m.node_tree for m in D.materials if m.node_tree]+[w.node_tree for w in D.worlds if w.node_tree]+list(D.node_groups)
    TIME[:]=[n for t in T for n in t.nodes if n.label=='TIME' and len(n.outputs)]; assert TIME
S=[]
def shot(i,dur,gs,step=1,lines=(),**kw):
    def d(f): S.append(dict(id=i,dur=dur,gs=gs,step=step,lines=list(lines),fn=f,**kw)); return f
    return d
z0=h1(0,0); PX,PY=-13.45,10.2; PZ=h1(-15,13)+.37
# ================= ACT 1 dusk
@shot('01',5.5,M+['dog','aino','fly'])
def _(t,q,u):
    palette('day'); SKY['aur'].outputs[0].default_value=0; x=-5+q*2.2; y=2+sin(q)*.6; W['a'].at(x,y,h1(x,y),hd(1,.2)); W['a'].pose('run',q,look=(0,0,.2)); x2=x+2.2+sin(q*1.3)*.5; W['d'].at(x2,y+.5,h1(x2,y+.5),hd(1,.1)); W['d'].pose('run',q*.9,.5); flies(q)
    e=sm(u); look(L3((13,-17,z0+7.5),(7,-10,z0+1.3),e),L3((-6,16,6.5),(-3,8,z0+2.4),e),26,11)
@shot('02',3.6,M+['dog','aino','stickg'],1,[('a1',.25)])
def _(t,q,u):
    palette('day'); SKY['aur'].outputs[0].default_value=0; th=sm(q,.9,1.25); wind=sm(q,.2,.9)-th; wind=sm(q,.2,.8)*(1-sm(q,.95,1.2)); fol=sm(q,.92,1.14); rec=sm(q,1.65,2.3); tw=.75*wind-.55*fol*(1-rec); a=W['a']; a.at(.16*fol,-.05*fol,z0+.05*sin(pi*sm(q,.95,1.3)),.55-tw); a.root.rotation_euler=(.17*wind-.26*fol*(1-rec),.06*wind,.55-tw); a.pose('stand',q,talk('a',q),(-.12,0,.1+.6*tw),arms=[(-1.1*wind-.15+.5*fol*(1-rec),.35,-.4),(.9*wind-2.3*fol*(1-rec)-.65*rec+.05*sin(q*6)*rec,.30-.85*fol*(1-rec)+.2*rec,-1.3*wind-.1-.25*rec)],brow=0,smile=.7,grip=1-fol); f=max(0,q-1.2)
    bpy.context.view_layer.update(); hp=a.hands[1].matrix_world@Vector((0,0,-a.H['arm']*1.12)); W2=getattr(a,'thr',Vector((.35,-.5,z0+1.2))); a.thr=hp.copy() if f==0 else W2; hp0=a.thr; sx,sy,sz=(hp0.x+2.6*f,hp0.y+4.4*f,hp0.z+3.1*f-2.6*f*f) if f>0 else hp; W['stick'].location=(sx,sy,sz); W['stick'].rotation_euler=(f*9,.4,f*13)
    d=W['d']; g=max(0,q-1.35); x,y=.98+2.3*g*sm(g,0,.45),-.1+4.6*g*sm(g,0,.45); d.at(x,y,h1(x,y),lp(.9,hd(2.3,4.6),sm(q,1.15,1.45))); d.pose('run' if g>.05 else 'crouch',q,.5,(-.3,0,-.3*(1-sm(q,1.2,1.5))),wag=.8*(q<1.2)); e=sm(u,.30,.80); look((1.95+.25*u,-3.25,z0+.40),L3((-.05,-.05,z0+.96),(1.42,.40,z0+.92),e),32,3.5,roll=-.03+.04*e)
@shot('03',3.0,M+['dog','stickg','fly'])
def _(t,q,u):
    palette('day'); SKY['aur'].outputs[0].default_value=0; k=lp(-1,1,u); x,y=k*1.5,k*.5; zz=z0+.05+.95*(1-k*k); d=W['d']; d.at(x,y,zz,hd(1,.33),pitch=lp(-.35,.4,u)); d.pose('leap',q*.4,.9 if u<.52 else .25,(-.25*(1-u),0,0)); bpy.context.view_layer.update(); p=d.head.matrix_world@Vector((0,-.15,-.045)); f=max(0,.52-u); W['stick'].location=(p.x+f*2.2,p.y+f,p.z+f*1.4); W['stick'].rotation_euler=(f*15,f*6,1.15+f*12); flies(q*.4,0,1,4); look((1.7-.4*u,-2.7,z0+.45),(x*.75,y,zz+.45),38,2.8)
@shot('04',4.4,M+['ukki'],1,[('u1',.25)])
def _(t,q,u):
    palette('day'); SKY['aur'].outputs[0].default_value=0; a=W['u']; a.at(PX,PY,PZ,.62); a.pose('stand',q,talk('u',q),(-.05,0,.15),blinkf(q),.2,arms=[(-1.95,.10,-1.75),(-2.55+.1*sin(q*7),-.55,-.35+.2*sin(q*7))],grip=.1); look(L3((-9.15,6.7,PZ+.95),(-9.75,7.1,PZ+1.02),sm(u)),(PX+.55,PY+.25,PZ+1.30),46,3.5,roll=.02)
@shot('05',3.4,M+['dog','aino','stickg'],1,[('a2',.9)])
def _(t,q,u):
    palette('day'); SKY['aur'].outputs[0].default_value=0; a=W['a']; tl=talk('a',q); e=sm(q,.1,.5); a.at(0,0,z0,.15); a.pose('stand',q,tl,(-.12,.06,-.95*e),blinkf(q+.4),.5,arms=[(-2.5*e+.1*sin(q*9)*e,.2-.75*e,-.3),(-.4,.15,-.3)]); d=W['d']; d.at(.62,-.08,z0,-.15); d.pose('sit',q,.25,(0,.1*sin(q*2),.2+.2*sin(q*1.4)),wag=.7); bpy.context.view_layer.update(); p=d.head.matrix_world@Vector((0,-.15,-.045)); W['stick'].location=p; W['stick'].rotation_euler=(0,0,.05); look((.35+.1*u,-2.35,z0+.8),(.27,0,z0+.82),42,2.8)
@shot('06',7.0,M+['dog','aino'],title=1)
def _(t,q,u):
    f=sm(u,.0,.6); palette('dusk','night',f); SKY['aur'].outputs[0].default_value=2.2*sm(u,.35,.9); W['a'].at(-.35,0,z0,pi); W['a'].pose('sit',q); W['d'].at(.45,.0,z0,pi); W['d'].pose('sit',q); e=sm(u,0,.8); look((lp(-1.2,.0,e),-6.5,z0+1.2),(0,60,lp(4,29,e)),24,11,focus=8)
# ================= ACT 2 night
@shot('07',5.0,M+['dog','aino','starg','trailg','fly'],1,[('a3',1.6)])
def _(t,q,u):
    SKY['aur'].outputs[0].default_value=1.1; W['a'].at(-.35,0,z0,pi); pt=sm(q,1.2,1.7); W['a'].pose('sit',q,look=(-.25,0,.25-.35*pt),arms=[(-2.62*pt+.35*(1-pt),lp(.1,-.80,pt),-.08),(.35,.25,-.1)],grip=.55); W['d'].at(.45,0,z0,pi); W['d'].pose('sit',q,look=(-.2,0,.2*sin(q)),wag=.25); f=sm(q,.5,2.4)**.7; p=Vector(L3((-330,560,300),(40,560,128),f)); W['star'].location=p; W['star'].scale=(4.5,)*3; W['trail'].location=p+Vector((-36,0,16.5))*(1-f*.8); W['trail'].scale=(44*(1-f*.8)+1,1.8,1.8); W['trail'].rotation_euler=(0,.43,0); flies(q); look((.25,-3.5,z0+.72+.08*u),(-.35,20,z0+3.1),27,5,focus=4)
@shot('08',4.2,M+['aino','dog'],1,[('a4',1.3)])
def _(t,q,u):
    SKY['aur'].outputs[0].default_value=1.; a=W['a']; a.at(0,0,z0,.1); a.pose('sit',q,talk('a',q),(-.35,0,.1),blinkf(q,3.1),.55,(0,.5)); W['d'].at(.55,.12,z0,-.1); W['d'].pose('sit',q,0,(-.12*sm(q,2,2.6),0,.3-.3*sm(q,2,2.6)),wag=.0); SKY['sun'].energy=2.4+2.2*u; look((.3,-2.0+.2*u,z0+.5),(.24,0,z0+.72),38,2.5)
@shot('09',3.0,M+['dog'])
def _(t,q,u):
    d=W['d']; d.at(0,0,z0,.15); d.pose('crouch',q,.35+.3*abs(sin(q*22)),(.12,.03*sin(q*40),0),wag=0); g=sm(q,.8,2.4); d.light.color=(.5,1,.9); SKY['fill'].energy=.5+3.2*g; SKY['fill'].color=(.4,1,.85); setemit(d.star,2*max(0,sin((q-1.6)*3.4)) if q>1.6 else 0); look((-1.0+.1*u,-1.5+.2*u,z0+.50),(.02,-.3,z0+.58),55,6)
@shot('10',5.6,M+['aino','dog','ship'])
def _(t,q,u):
    e=sm(u,0,.9); s=W['s']; s.set(lp(16,0,e),lp(130,15,e),lp(70,16.5,e),q,.0); SKY['aur'].outputs[0].default_value=1.6; W['a'].at(-.4,0,z0,pi); W['a'].pose('stand',q,look=(-.5*e,0,0),wind=.6+.35*e); W['d'].at(.5,0,z0,pi); W['d'].pose('crouch',q,.5,(-.6*e,0,0),wag=0); look((.4,-4.6,z0+.35),(0,8,lp(9,9.5,e)),19,9,focus=5,roll=.05*u+.012*sin(t*31)*e)
@shot('11',4.6,M+['aino','dog','ship','motes'],1,[('a5',1.7)],flash=.35)
def _(t,q,u):
    on=1 if q>.35 else 0; SKY['fill'].color=(.62,1,.93); SKY['fillo'].rotation_euler=(1.15,0,-.15); SKY['fill'].energy=lp(.3,2.6,sm(q,.35,.7)); W['s'].set(0,0,15.5,q,on,16,2.7); up=sm(t,.7,4.6)*3.1; a=W['a']; a.at(-.3+.1*sin(q),0,z0+up,.1+q*.1); a.pose('float' if q>.7 else 'stand',q,talk('a',q),(.25,.1*sin(q*2),0),brow=.9,wind=.15); d=W['d']; jump=abs(sin(max(0,q-1.2)*4))*.45*(q>1.2); d.at(2.9,-.7,z0-.02+jump,-1.2); d.pose('stand' if q<1.2 else 'leap',q,.8*(sin(q*17)>.2),(-.55,0,0),amp=.4,wag=0); swirl((0,0,z0),q,2.0,6,on); look((1.3,-5.4,z0+.5+.3*u),(.5,0,z0+1.45+up*.42),25,5,roll=.012*sin(t*29))
@shot('12',3.2,M+['aino','dog','ship','motes'])
def _(t,q,u):
    SKY['fill'].color=(.62,1,.93); SKY['fillo'].rotation_euler=(1.15,0,-.5); SKY['fill'].energy=2.6; W['s'].set(0,0,17,q,1,17.5,2.7); a=W['a']; a.at(0,0,z0+1.9+q*.55,-1.2); a.pose('float',q,.5,(.55,0,0),brow=1,wind=.05); k=min(1,q/1.9); x=2.6*(1-k)+.62*k; d=W['d']; h_=4*k*(1-k)*.35+1.35*sm(k,0,.85); fall=max(0,q-1.95); d.at(x+fall*.5,-.3*(1-k),z0+h_-2.6*fall*fall if z0+h_-2.6*fall*fall>z0 else z0,-1.45,pitch=-.55*(1-fall)); d.pose('leap',q,.9 if q<1.9 else .15,(-.3,0,0)); swirl((0,0,z0),q,2.,6,1); look((-1.7,-5.6,z0+.7+.25*u),(.50,0,z0+2.05),26,4,roll=.02*sin(t*23)*u)
@shot('13',3.0,M+['ukki'],1,[('u2',.7)])
def _(t,q,u):
    a=W['u']; e=sm(q,0,.6); a.at(PX-.35*(1-e),PY+.5*(1-e),PZ,.62); a.pose('stand',q,talk('u',q),(-.35,0,.1),brow=1,arms=[(-.3,.2,-.6),(-1.7*e,.3,-.4)]); SKY['fill'].color=(.4,1,.88); SKY['fill'].energy=2.6+.8*sin(q*17); look(L3((-10.6,6.3,PZ+1.1),(-11.6,7.6,PZ+1.35),sm(u)),(PX+.05,PY,PZ+1.5),40,2.8,roll=-.05)
@shot('14',4.2,M+['dog','fscarf'])
def _(t,q,u):
    d=W['d']; d.at(.35,.1,z0,.3); up=sm(q,2.2,2.8); d.pose('stand',q,.05,(lp(.45,-.4,up),0,-.1),wag=0); land=sm(q,0,1.6); W['fs'].o.location=(-.05+.4*sin(q*3)*(1-land),-.62,z0+.95*(1-land)+.24); W['fs'].wave(q,lp(.8,1.2,land)); W['fs'].o.rotation_euler=(0,0,.9); setemit(d.star,9*up); SKY['fill'].energy=lp(1.8,.6,u); ct=sm(t,2.2,2.8); look((-.45,-2.7+.75*ct,z0+.42),(.22,-.2,z0+lp(.46,.62,ct)),38,2.8)
@shot('15',5.0,F+['dog','ship','turf'])
def _(t,q,u):
    for o in G['tF']:
        if o.location.y>-41 and o.location.z>-100: o.hide_render=True      # no trunks flashing past between camera and dog
    x=lambda s:-21+8.4*SLOWRUN*s; turf(t,SLOWRUN); d=W['d']; d.at(x(t),-42,h1(x(t),-42),hd(1,0)); d.pose('run',q,.45,wag=.1); setemit(d.star,5); moon(35,38); W['s'].set(x(t)+15,-62,19,t,.35,20,3.2,(.06,.1)); look((x(t)+1.0-.8*u,-35.9,h1(0,-42)+.6),(x(t)+.6,-42,h1(0,-42)+1.1),36,3.2,focus=6.2,roll=.01*sin(t*14))
@shot('16',3.6,F+['dog','ship','turf'])
def _(t,q,u):
    for o in G['tF']:
        if o.location.y>-41 and o.location.z>-100: o.hide_render=False
    x=lambda s:-14+8.0*SLOWRUN*s; turf(t,SLOWRUN); d=W['d']; d.at(x(t),-42,h1(x(t),-42),hd(1,0)); d.pose('run',q,.5,(-.1,0,0),wag=.1); setemit(d.star,7); moon(222,34); W['s'].set(x(t)+19,-41,11.5,t,.9,14,3,(0,-.12)); SKY['fill'].energy=.9; look((x(t)-2.3+.3*u,-43.5,h1(0,-42)+.34),(x(t)+3.0,-41.6,h1(0,-42)+1.45),24,3.5,focus=2.8,roll=.04+.015*sin(t*19))
@shot('17',4.4,M+['dog','ship'],flash=None)
def _(t,q,u):
    k=sm(u,0,.25)*.12+max(0,u-.12)*.98; y=lp(20,37.5,k); rt=2.0; zz=lp(h1(0,20),rt,sm(y,20,24.5)) if y<27 else rt+2.7*sin(min(1,(y-27)/10.5)*pi*.52)*1.6; d=W['d']; d.at(0,y,zz,pi,pitch=(-.35 if y>27 else 0)); d.pose('run' if y<27 else 'leap',q,.5,(-.2,0,0)); setemit(d.star,8); W['s'].set(0,39,17,q,1,21,3.6); SKY['aur'].outputs[0].default_value=2.4; pu=sm(u,.32,.75); look((8.5-1.5*u,22.5,1.6),(0,lp(lp(26,34,u),y+1.2,.6*pu),lp(lp(3.6,7,u),zz+1.6,.6*pu)),lp(27,41,pu),5,focus=11,roll=-.04)
@shot('18',3.0,M+['dog','ship','motes'])
def _(t,q,u):
    for o in G['tM']:
        if o.type=='MESH' and math.hypot(o.location.x,o.location.y-39)<9 and o.location.z>-100: o.hide_render=True   # no branch across the lens
    W['s'].set(0,39,17,q,1.0,21,3.6); d=W['d']; dz=3.5+2.1*t; d.at(0,39,dz,.9+t*.8,pitch=-.25+.2*sin(t*2),roll=.15*sin(t*1.7)); d.pose('float',q,.2,(-.3,0,0)); setemit(d.star,10); swirl((0,39,2),q,1.6,8.5,2,4); look((4.6-1.2*u,32.6,dz-1.7-.5*u),(0,39,dz+1.0+.9*u),30,5,focus=7.5,roll=.05-.1*u)
# ================= ACT 3 inside
c0=(60,0,IZ)
@shot('19',5.0,C+['dog'])
def _(t,q,u):
    y=-6+1.15*t; d=W['d']; d.at(60+.15*sin(t),y,IZ,pi); d.pose('walk',q,.05,(.1,0,.5*sin(q*1.3)),wag=0); setemit(d.star,1.5+1.5*sin(q*3)); d.light.energy=9+5*sin(q*3); look((60.95-.5*u,-6+1.15*t+2.75,IZ+.42+.12*u),(59.95,-6+1.15*t-.3,IZ+.72),25,3.2,focus=2.4)
@shot('20',4.6,I+['dog','aino','motes'],1,[('a6',1.5)])
def _(t,q,u):
    a=W['a']; a.at(0,5,IZ+.95+.05*sin(q*1.5),0); tl=talk('a',q); sm_=sm(q,1.2,1.7); a.pose('float',q*.3,tl,(.10,0,.0),blinkf(q) and q>3.6,lp(.8,.35,sm_),(0,-.5),smile=lp(-.3,.85,sm_),arms=[(-1.15,.42,-.35),(-1.15,.42,-.35)]); d=W['d']; y=lp(-1,2.75,sm(q,0,1.4)); d.at(.35,y,IZ,pi); d.pose('run' if q<1.3 else 'stand',q,.35,(-.45*sm(q,1.2,1.6),0,.1),wag=.9); swirl((0,5,IZ+.6),q,.8,2.3,.5,1); look(L3((2.9,-.9,IZ+1.0),(1.9,.35,IZ+1.15),sm(u)),(.12,4.0,IZ+1.12),27,4)
@shot('21',6.0,I+['dog','aliens'],1,[('l1',1.7)])
def _(t,q,u):
    A=W['A']; on=sm(q,.5,1.4); 
    for a,(x,y) in zip(A,((0,-5),(-2.7,-6),(2.7,-6))): a.at=None; a.root.location=(x,y,IZ); a.root.rotation_euler=(0,0,pi); a.pose(q,talk('l',q) if a is A[0] else 0)
    for a in A: setglow(a.gm,(4+talk('l',q)*18*(a is A[0]))*on)
    for l,e in zip(lib.IL,(70,700,600,420,35)): l.energy=e*lp(.12,1,on)
    d=W['d']; d.at(0,1.6,IZ,lp(pi,0,sm(q,.2,.8))); d.pose('stand',q,.05,(-.35*on,0,1.2*sm(q,3.3,4.0)),wag=0); look((1.75-.25*u,4.1-1.3*u,IZ+.5+.2*u),(.62,-3.6,IZ+1.82),21,5,focus=6)
@shot('22',4.0,I+['aino','motes'],1,[('a7',.35)])
def _(t,q,u):
    for l,e in zip(lib.IL,(70,700,600,420,35)): l.energy=e
    a=W['a']; a.at(0,5,IZ+.95,0); a.pose('float',q*.3,talk('a',q),(.2,.08*sin(q),-.15),blinkf(q,1.9),.9,(0,-.5),arms=[(-1.15,.42,-.35),(-1.15,.42,-.35)]); swirl((0,5,IZ+.6),q,.8,2.3,.4,1); look((.45-.2*u,2.9,IZ+1.75),(0,4.8,IZ+1.86),44,2.8)
@shot('23',6.2,I+['aliens'],1,[('l2',.4)])
def _(t,q,u):
    A=W['A']
    for a,(x,y) in zip(A,((0,-4.6),(-2.7,-6),(2.7,-6))): a.root.location=(x,y,IZ); a.root.rotation_euler=(0,0,pi); a.pose(q,talk('l',q) if a is A[0] else 0,raise_=.55*sm(q,2.6,3.8) if a is A[0] else 0)
    look(L3((-1.5,.1,IZ+.75),(-1.1,-.4,IZ+1.0),sm(u)),(.0,-4.6,IZ+lp(2.72,3.0,sm(u))),25,3.5,roll=.05)
@shot('24',4.2,I+['dog','aino'],1,[('h1',1.0)])
def _(t,q,u):
    a=W['a']; a.at(0,5,IZ+.95,0); a.pose('float',q*.3,0,(.3,0,0),False,.9,(0,-.6),arms=[(-1.15,.42,-.35),(-1.15,.42,-.35)]); d=W['d']; d.at(.0,2.0,IZ,0); d.pose('stand',q,talk('h',q),(.02,0,-.12),wag=0); setemit(d.star,2); W['key'].location=(-1.5,.7,IZ+1.0); W['key'].data.energy=26; look((-.42,.02+.2*u,IZ+.34),(.1,1.6,IZ+.62),31,3.2,focus=1.45)
@shot('25',4.2,I+['aino'],1,[('a8',.9)])
def _(t,q,u):
    a=W['a']; a.at(0,5,IZ+.95,0); a.pose('float',q*.2,talk('a',q),(.16,-.1,0),blinkf(q,2.2),1.0,(0,-.5),arms=[(-1.1,.42,-.4),(-1.1,.42,-.4)]); tr=max(0,q-1.2); r=.17; a.tear.hide_render=tr<=0; a.tear.location=(-r*.42,-r*(.93-.10*min(1,tr/2)),-r*(.36+.32*min(1,tr/2))); look((-.42,3.15+.2*u,IZ+1.62),(.085,4.8,IZ+1.885),66,2.5)
@shot('26',6.4,I+['dog','aliens'],1,[('h2',1.2),('l3',4.2)])
def _(t,q,u):
    A=W['A']
    for a,(x,y) in zip(A,((0,-4.6),(-2.7,-6),(-1.9,-7.4))): a.root.location=(x,y,IZ); a.root.rotation_euler=(0,0,pi); a.pose(q,talk('l',q) if a is A[0] else 0,.25*sm(q,4,4.6) if a is A[0] else 0)
    d=W['d']; y=lp(.55,-1.6,min(1,q/3.6)); d.at(0,y,IZ,0); d.pose('walk' if q<3.6 else 'stand',q,talk('h',q),(-.3,0,0),wag=0); setemit(d.star,2.5); W['key'].location=(2.0,y-1.1,IZ+1.3); W['key'].data.energy=48; look((5.2-.7*sm(u),lp(-1.5,-2.6,sm(u,0,.6)),IZ+.45),(0,lp(-2.1,-3.0,sm(u,0,.6)),IZ+2.02),16.5,5,focus=4.4)
@shot('27',4.6,I+['dog','motes'],1,[('h3',.6)])
def _(t,q,u):
    d=W['d']; d.at(0,-1.6,IZ,0); d.pose('stand',q,talk('h',q),(-.12,0,0),wag=0); g=sm(q,1.5,4.4); d.aura(.25*g); swirl((0,-1.7,IZ),q,.7,1.4,g,2); look((.15,-3.45+.3*u,IZ+.62),(0,-2,IZ+.655),45,2.4)
@shot('28',2.6,I+['aliens'],1,[('l4',.35)])
def _(t,q,u):
    A=W['A']
    for a,(x,y) in zip(A,((0,-4.6),(-2.7,-6),(2.7,-6))): a.root.location=(x,y,IZ); a.root.rotation_euler=(0,0,pi); a.pose(q,talk('l',q) if a is A[0] else 0,0,(1.5+.10*sin(q*11))*sm(q,.2,.6),sm(q,.1,.4))
    look((.5,-1.7-.4*u,IZ+2.3),(0,-4.6,IZ+3.62),21,3,roll=-.09)
def spirits(q,P,**k):
    for a,(x,y) in zip(W['A'],P): a.root.location=(x,y,IZ); a.root.rotation_euler=(0,0,pi); a.pose(q,0,0,k.get('up',1.1),1)
def bound(q,k=1.,shake=0.,y0=-1.9,taut=1.,cut=0.):
    """roots out of the floor: round her neck, waist and hind legs. cut 0..1: torn off, sinking back"""
    d=W['d']; n,w,sc=neckw(.03); M_=Matrix.LocRotScale(d.root.location,d.root.rotation_euler,d.root.scale); h=d.root.rotation_euler.z; fw=Vector((sin(h),-cos(h),0)); rd=random.Random(int(q*24)); jt=lambda:Vector((rd.uniform(-1,1),rd.uniform(-1,1),rd.uniform(-.5,1)))*shake
    lg=lambda b:M_@(Vector(d.bones[b][1]).lerp(Vector(d.bones['mtt'+b[-2:]][1]),.55)); Y=y0
    T=[(n,fw+Vector((0,0,.6)),.142*sc,2.1,(-.75,Y,.0),.052),(w,fw,.158*sc,2.0,(.85,Y-.25,.0),.050),(lg('tib.L'),(0,0,1),.052*sc,2.6,(-.42,Y+.10,0),.034),(lg('tib.R'),(0,0,1),.052*sc,2.6,(.45,Y+.05,0),.034),(M_@Vector((0,-.10,.47)),fw,.165*sc,1.7,(-1.15,Y-.55,0),.044)]
    for i,(R_,(c,ax,rr,tn,b,th)) in enumerate(zip(W['roots'],T)):
        b=Vector((b[0]*(1+.35*(sc-1)),b[1],IZ)); C=coil(c+jt(),ax,rr,tn,1.57+i*.9); mid=b.lerp(C[0],.5)+Vector((b.x*.25,0,.30*(1.2-taut)*sc)); P=crawl((b.x*1.7,-4.1,IZ),b,i)+[b+Vector((0,0,.12)),mid]+C
        kk=max(0,min(1,(k-.05*i)/(1-.05*4))); R_.draw(P[:len(P)-int(len(C)*min(1,cut*4))] if cut else P,th*(.75+.25*sc)*(1-.5*cut),kk*(1-cut)**1.5,.30,1-cut,q)
    for i,R_ in enumerate(W['roots'][5:]):                          # and some that found nothing to hold
        b=Vector(((-1.7,1.6,.1)[i],Y-(.2,.9,1.2)[i],IZ)); R_.draw(crawl((b.x*1.5,-4.3,IZ),b,i+5)+[b+Vector((.05*sin(q*2+i),0,.35)),b+Vector((.22*sin(q*2.3+i),.12,.75)),b+Vector((.40*sin(q*2.3+i-.5),.30,.90))],.036,max(0,k-.1)*(1-cut),.2,1-cut,q)
@shot('281',4.0,I+['dog','aliens','cord','turf','motes'],1)
def _(t,q,u):
    # caught: she turns for the child, the roots close, she digs in and is dragged back all the same
    k=.62*sm(q,.0,.7)+.38*sm(q,.7,1.25); spirits(q,((0,-4.8),(-2.5,-5.4),(2.5,-5.4)),up=lp(1.45,1.0,sm(q,.9,1.5))); d=W['d']; hv=max(0,sin((q-1.25)*4.4))**1.5*(q>1.25)*(1-sm(q,3.2,3.5)); yk=sm(q,3.25,3.5)      # hv: each lunge against the roots; yk: the yank that floors her
    y=lp(-1.6,.55,sm(q,.25,1.05))-lp(0,1.35,sm(q,1.55,3.3))+.30*hv-.45*yk; d.at(0,y,IZ-.03*yk,lp(0,pi,sm(q,.05,.40)),1,pitch=.13*hv-.05*yk+.05*sin(q*19)*sm(q,1.1,1.4)*(1-yk),roll=.09*sin(q*8.3)*sm(q,1.1,1.5)*(1-.6*yk)); d.pose('run' if .3<q<1.0 else 'crouch',q,(.35+.65*hv)*sm(q,1.0,1.3),(lp(-.22,.10,hv)+.34*yk,.22*sin(q*6.1)*sm(q,1.1,1.5)*(1-yk),.52*sin(q*8.3+1)*sm(q,1,1.4)*(1-.7*yk)),wag=0,brow=1,blink=yk>.5 and q<3.75); d.aura(.12)
    bound(q,k,.008+.012*hv,-1.55,sm(q,1.2,1.7)); leaves((0,-1.5,IZ+.1),q-.35,2.,1.3,1.6); swirl((0,y,IZ),q,.7,.8,.35*sm(q,1,1.5),2); fo=sm(q,.7,1.6); look(L3((2.9,1.9,IZ+.42),(1.95,1.25-.35*u,IZ+.36),fo),(.0,lp(-.55,y-.25,fo),IZ+lp(.62,.58,fo)),lp(27,28,fo),3.2,roll=.035+.03*hv+.02*sin(q*23)*(yk>0)*(1-sm(q,3.5,3.9)))
@shot('282',2.8,I+['aino','motes'],1)
def _(t,q,u):
    # behind the glass: pounding, calling, unheard
    a=W['a']; p=lambda o:max(0,sin(q*11+o))**2; a.at(0,4.86,IZ+.95+.03*sin(q*9),0); a.pose('float',q*.4,.95*max(0,sin((q-.45)*3.6))*(.45<q<2.4),(.12,0,.10*sin(q*3)),False,1.,(0,-.55),arms=[(-1.42-.30*p(0),.30,-.45),(-1.42-.30*p(pi),.30,-.45)],grip=.75); swirl((0,5,IZ+.6),q,.8,2.3,.4,1); look((-.55+.12*u,2.55+.15*u,IZ+1.60),(.03,4.8,IZ+1.80),46,2.8,roll=-.03+.006*sin(q*22))
@shot('29',5.4,I+['dog','aino','motes','aliens','cord','turf','shard','shockg'],1,[('h4',.7)],flash=2.75)
def _(t,q,u):
    # her name breaks the roots
    A=W['A']; bl=sm(q,2.8,3.7); a_=W['a']; a_.at(0,5,IZ+.95,0); a_.pose('float',q*.3,.5*bl,(.15,0,0),blinkf(q),.8,(0,-.2),arms=[(-1.42,.30,-.45),(-1.42,.30,-.45)])
    for a,(x,y,k) in zip(A,((0,-6,0),(-2.7,-6.6,-1),(2.7,-6.6,1))): a.root.location=(x+k*.9*bl,y-1.6*bl,IZ+.35*sin(bl*pi)); a.root.rotation_euler=(.35*sin(bl*pi),0,pi+k*.4*bl); a.pose(q,0,k*.3*bl,lp(1.05,1.5,bl),1-.8*bl)
    g=sm(q,.3,2.8); d=W['d']; s=lp(1,2.9,sm(q,2.1,3.4)); rise=sm(q,.5,2.4); d.at(0,-1.4,IZ,.25,s,pitch=-.22*sm(q,2.6,3.2)); d.pose('crouch' if q<.8 else 'stand',q,max(talk('h',q),.9*sm(q,2.8,3.1)*(q<4.6)),(lp(.18,-.06,rise)-.32*sm(q,2.6,3.2),0,0),wag=.15,brow=1); d.aura(.12+1.18*g); swirl((0,-1.4,IZ),q,1.0+1.3*bl,3.6,1+1.6*bl,3+3*g)
    bound(q,1,.004+.030*sm(q,1.5,2.7)*(q<2.72),-1.75,1,sm(q,2.72,3.35)); leaves((0,-1.45,IZ+1.0),q-2.72,6.,3.4,4.)
    n,w,sc=neckw(); shards((0,-1.5,IZ+1.0),q-2.72,5,.7,4); W['shock'].hide_render=True; look((lp(-1.3,-1.9,u),lp(-4.0,-5.7,sm(t,1.6,3.6)),IZ+.32),(.25,-1.5,IZ+lp(.62,1.72,sm(t,1.8,3.4))),lp(24,19,sm(t,1.8,3.4)),4.5,roll=.02*sin(t*27)*sm(t,2.2,2.8))
@shot('291',2.5,I+['dog','aliens','cord','turf','shard'],1)
def _(t,q,u):
    # straight through the lot of them
    V=8.6; x0=-10.2; x=x0+V*q; A=W['A']; d=W['d']; jp=min(1,max(0,(x+3.4)/6.2)); d.at(x,-4.75,IZ+1.55*sin(pi*jp),hd(1,0),2.4,pitch=-.30*cos(pi*jp)*(0<jp<1)); d.pose('leap' if 0<jp<1 else 'run',q,.8,(-.05,0,-.1),wag=.1,brow=1); d.aura(1.2)
    for i,(a,(X,Y)) in enumerate(zip(A,((.2,-5.2),(-4.9,-5.6),(4.9,-5.6)))):
        h=max(0,q-(X-1.0-x0)/V); e=1-math.exp(-3.2*h); sg=(-1,-1,-1)[i]; a.root.location=(X+3.0*e,Y+2.4*sg*e,IZ+1.0*sin(pi*min(1,h/.9))*(h>0)); a.root.rotation_euler=(-.9*e+.25*sin(h*7)*e,1.0*e,pi-hd(X-x,Y+4.75)*0-min(1.1,max(-1.1,(x-X)*.16))*(1-e)); a.pose(q,0,.35*e,lp(1.15,1.5,e),1-e)
    for i,R_ in enumerate(W['roots']):                            # they spear up in her path; she goes over them and through them
        X=-6.9+1.75*i; h=q-(X-x0)/V; k=sm(h,-.62,-.22)*(1-sm(h,.02,.30)); b=Vector((X,-4.55+.55*(i%3-1),IZ)); l=-.75; R_.draw([b+Vector((.5,0,-.1)),b,b+Vector((.10,0,.55)),b+Vector((l*.45,.05,1.10)),b+Vector((l,.10,1.45+.2*(i%2)))],.085,k,.10,1,q)
    X=max([-6.9+1.75*i for i in range(8) if q>(-6.9+1.75*i-x0)/V] or [-99]); leaves((X,-4.7,IZ+.7),q-(X-x0)/V if X>-90 else -1,4.,2.8,3.)
    b=[(X,q-(X-1.0-x0)/V) for X in(-4.9,.2,4.9)]; b=[z for z in b if z[1]>0]; shards((b[-1][0]-.6,-5.0,IZ+1.6),b[-1][1],4.5,.7,2.5) if b else shards((0,0,0),-1)
    look((lp(-1.6,1.6,u),1.7,IZ+.75),(lp(-7.0,7.4,sm(q,.05,2.45)),-4.9,IZ+1.75),22,5,focus=6.5,roll=.03*sin(q*23)*(.4+.6*bool(b and b[-1][1]<.35)))
@shot('30',3.0,I+['dog','aino','shard','crack','motes'],1)
def _(t,q,u):
    # first blow: it only cracks, and it throws her back
    H_=.95; h=max(0,q-H_); d=W['d']; y=lp(-4.9,2.62,(q/H_)**1.12) if q<H_ else 2.62-2.5*(1-math.exp(-3.6*h)); d.at(-.05,y,IZ+(.38*sin(pi*min(1,h/.45)) if h else 0),pi,2.3,pitch=.16*sin(pi*min(1,h/.6))); d.pose('run' if q<H_ else 'crouch',q,.5+.3*(h>1),(.35*math.exp(-3*h)*(h>0)-.05,.22*sin(h*19)*math.exp(-2.6*h),.30*sin(h*17)*math.exp(-2.6*h)),wag=.05,brow=1); d.aura(1.2-.45*sm(h,0,.4))
    j=math.exp(-4*h)*(h>0); a_=W['a']; a_.at(0,5+.10*j,IZ+.95,0); a_.pose('float',q*.4,.8*j,(.05-.25*j,0,0),False,1,(0,-.4),arms=[(-1.2-.5*j,.42,-.4)]*2); W['crack'].draw(.62*(1-math.exp(-7*h)) if h else 0); shards((0,4.0,IZ+1.85),h,2.2,.35,1.5); swirl((0,5,IZ+.6),q,.8,2.3,.4,1)
    look((4.6-.3*u,.9,IZ+.85),(0,2.75,IZ+1.45),25,4,roll=.045*sin(q*31)*j)
@shot('301',3.4,I+['dog','aino','crack','motes'],1)
def _(t,q,u):
    # nose to palm, with the glass between
    d=W['d']; y=lp(2.10,2.60,sm(q,0,1.0)); d.at(-.02,y,IZ,pi,2.3); d.pose('walk' if q<.9 else 'stand',q,.10,(lp(.02,-.02,sm(q,.3,1.3)),0,0),wag=.2,blink=1.9<q<2.05,brow=.5); d.aura(.8+.25*sin(q*3)); a=W['a']; k=sm(q,.7,1.5); a.at(0,lp(4.9,4.60,k),IZ+.95,0); a.pose('float',q*.25,.12*(q>2),(.16,0,0),1.7<q<1.82,lp(1.,.55,k),(0,-.3),smile=lp(-.3,.45,sm(q,1.5,2.4)),arms=[(-.7,.35,-.5),(lp(-1.0,-1.72,k),.12,-.12)])
    W['crack'].draw(.62+.75*sm(q,2.1,3.3)); swirl((0,4.2,IZ+1.5),q,.35,.9,.7*k,1.5); look((-3.35+.35*u,3.15,IZ+1.75),(0,3.98,IZ+1.79),46,3,focus=3.2)
@shot('302',4.4,I+['dog','aino','shard','crack','motes'],1,flash=.9)
def _(t,q,u):
    # and through
    H_=.9; br=max(0,q-H_); W['glass'].hide_render=br>0; W['crack'].draw(1.37 if br==0 else 0); g=W['gl'].rnd; a=g[:,0]*6.28; v=1.5+5*g[:,1]; W['gl'].put(np.c_[.93*np.cos(a)+np.cos(a)*v*br,5+.93*np.sin(a)+np.sin(a)*v*br-1.5*br,np.maximum(IZ+.03,IZ+.7+2.3*g[:,2]+(1+3*g[:,3])*br-4.5*br*br)],(.4+g[:,3])*(br>0))
    d=W['d']; k=min(1,q/H_); y=lp(-4.4,2.60,k) if br==0 else lp(2.60,1.0,sm(br,.05,.70)); z=1.15*sin(pi*min(1,k*.80)) if br==0 else .68*(1-sm(br,0,.40)); d.at(-.15,y,IZ+z,pi,2.3,pitch=-.32*(1-k) if br==0 else 0); d.pose('leap' if q<H_+.25 else 'stand',q,.55*(1-sm(br,.5,1)),(.10*sm(br,.5,1.2)+.62*sm(br,1.25,2.0)+.03*sin(q*3)*sm(br,2,2.4),0,.10*sm(br,1.6,2.2)),wag=.8*sm(br,1.2,1.8),brow=(1-sm(br,.7,1.2))+.25*sm(br,1.8,2.3),blink=br>2.25); d.aura(1.25)
    a_=W['a']; j=sm(br,.45,1.25); hug=sm(br,1.35,2.05); a_.at(.30*hug,lp(lp(5,3.25,j),2.10,hug),IZ+lp(.95,.0,j)+.45*sin(j*pi),1.0*sm(hug,.4,1)); a_.pose('float' if j<1 else 'run' if 0<hug<.95 else 'stand',q,.6*(1-hug),(-.25*j+.12*hug,.22*hug,.30*hug),brow=.8-.5*hug,smile=hug*.9,blink=hug>.8,arms=[(-1.7+.05*hug,.35-.15*hug,-.2-.55*hug)]*2,grip=.25); swirl((-.2,1,IZ),q,1.5,3.4,1.5); cl=sm(br,1.15,2.5); W['key'].location=(1.75,2.75,IZ+1.0); W['key'].data.energy=55*cl; look(L3((4.8,.6,IZ+.8),(3.75,2.75,IZ+1.0),cl),L3((0,2.7,IZ+1.35),(0,1.92,IZ+1.22),cl),lp(25,44,cl),4,roll=.02*sin(t*29)*(H_<q<H_+.7))
@shot('303',4.0,I+['aliens','cord','motes'],1)
def _(t,q,u):
    # the leader could strike once more. It is furious. It lets them go.
    A=W['A']; an=sm(q,.1,.9); go=sm(q,2.0,3.3); L_=A[0]; L_.root.location=(0,-5.6,IZ); L_.root.rotation_euler=(0,0,pi+.18*go); L_.pose(q*lp(1.6,.6,go),0,-.16*go,lp(1.35*an,.10,go),an*(1-.55*go)); L_.head.rotation_quaternion=L_.head.rotation_quaternion@(rx(lp(.10*an,.26,go))@rz(.42*sm(q,2.7,3.7))).to_quaternion(); setglow(L_.gm,lp(5,26,an)*(1-go)+3*go)
    for a,k in zip(A[1:],(-1,1)): f=.7*sm(q,.5,1.3)-.45*go; a.root.location=(2.15*k,-6.0+f,IZ); a.root.rotation_euler=(0,0,pi-.25*k*go); a.pose(q+k,0,.10*k*go,lp(1.15*sm(q,.4,1.1),.05,sm(q,1.7,2.6)),sm(q,.4,1.)*(1-sm(q,1.9,2.8)))
    for i,R_ in enumerate(W['roots']):
        k=sm(q,.15+.05*i,1.1)*(1-sm(q,1.9+.07*i,3.2)); x=(-3.3,-2.4,-1.3,-.75,.8,1.35,2.5,3.4)[i]; sd=1 if x>0 else -1; b=Vector((x,-6.7+.35*(i%3),IZ)); w=.16*sin(q*5+i*1.7); R_.draw([b,b+Vector((.25*sd,0,.9)),b+Vector((.35*sd+w,.15,1.9)),b+Vector((-.05*sd+w,.75,2.75)),b+Vector((-.35*sd+w*1.4,1.35,2.65))],.10,k,.10,1,q)
    swirl((0,-5.4,IZ),q,1.6,2.6,.5,1); look(L3((-1.0,-.4,IZ+1.0),(-.55,-1.5,IZ+1.65),sm(u)),(.0,-5.5,IZ+lp(2.72,3.18,sm(u))),lp(25,30,sm(u)),3.5,roll=.05*(1-go))
@shot('304',2.75,I+['aliens','motes'],1)
def _(t,q,u):
    # behind the leader's back, one of the small ones waves goodbye. Nobody is supposed to see it.
    A=W['A']; L_=A[0]; L_.root.location=(-1.30,-4.7,IZ); L_.root.rotation_euler=(0,0,-.35); L_.pose(q*.6,0,.03); setglow(L_.gm,3); tn=sm(q,1.95,2.35); L_.head.rotation_quaternion=L_.head.rotation_quaternion@rz(.75*tn).to_quaternion()
    a=A[1]; up=sm(q,.55,.85)*(1-sm(q,1.98,2.14)); pk=sm(q,.1,.35)*(1-sm(q,.5,.75)); a.root.location=(.35,-5.6,IZ); a.root.rotation_euler=(0,0,pi); a.pose(q*.8,0,.13*up,wave=(1,up,sin((q-.8)*15)*sm(q,.8,.95))); a.head.rotation_quaternion=a.head.rotation_quaternion@(rz(.70*pk+.12*up)@rx(-.10*up)).to_quaternion(); A[2].root.location=(0,0,IZ-90)
    W['key'].location=(1.1,-2.9,IZ+2.3); W['key'].data.energy=42; swirl((.4,-5.4,IZ),q,.9,2.2,.35,1); look((.75-.10*u,-1.9,IZ+2.0),(-.12,-5.5,IZ+2.26),29,4,focus=3.7)
# ================= ACT 4 sky
def ride(q,mouth=0,am=0,look_=(0,0,0),brow=.6,mode='run'):
    d=W['d']; d.pose(mode,q*.62,mouth,look_,wag=.15); d.aura(1.25); bpy.context.view_layer.update(); k=d.root.scale.x; p=d.body.matrix_world@Vector((0,.045,.150)); a=W['a']; a.at(p.x,p.y,p.z-.33,d.root.rotation_euler.z); a.root.rotation_euler=d.root.rotation_euler; a.pose('ride',q,am,(-.25,0,.0),blinkf(q),brow,wind=.95)
@shot('31',5.0,SK+['ship','dog','aino','bigm','shockg'],1,[('h5',2.0)],flash=.9)
def _(t,q,u):
    s=W['s']; s.set(0,0,190,t,0,tilt=(.1+.25*u,.2*u)); setglow(s.core,18+90*sm(q,0,.9)); f=max(0,t-.9); g=W['big'].rnd; a=g[:,0]*6.28; v=9+34*g[:,1]; e=1-np.exp(-1.6*f); W['big'].put(np.c_[np.cos(a)*v*e*1.0,np.sin(a)*v*e,190-3-f*(3+9*g[:,2])+6*(g[:,3]-.5)*e],(f>0)*np.exp(-.45*f)*(.4+g[:,3])); W['shock'].hide_render=not 0<f<1.6; W['shock'].location=(0,0,187); W['shock'].scale=(1+40*f,)*2+(8,); d=W['d']; x,y,z=-2+1.0*f,-6-7.2*f,186-1.2*f-.6*f*f; d.at(x,y,z,.12,2.4,pitch=.45,roll=.1*sin(t*2)); d.root.hide_render=False; ride(q,talk('h',q),.4,(-.1,0,0),1,'leap'); fo=sm(u,.2,.5); look((7,-52,177-4*u),(lp(0,x,fo),lp(0,y,fo),lp(187.5,z+1.6*fo,fo)),lp(30,54,sm(u,.2,.75)),8,roll=.05-.08*u)
@shot('32',5.4,SK+['dog','aino','motes'],1,[('a9',.5),('h6',2.7)])
def _(t,q,u):
    d=W['d']; w=1-sm(t,2.6,4.2); zz=196-13*t*(.35+.65*w); d.at(.4*sin(t*1.4),0,zz,.42+.10*w*sin(t*1.7),2.4,pitch=.35*w+.02,roll=.22*w*sin(t*2.3)); ride(q,talk('h',q),talk('a',q),(0,0,.35),1*w,'float'); q2=W['m'].rnd; W['m'].put(np.c_[(q2[:,0]-.5)*9,(q2[:,1]-.5)*8,zz-7+((q2[:,2]*14+t*13*(.4+w))%14)],1.6*(.3+q2[:,3])); look((4.9,-1.6,zz+.9+.5*u),(.15,-.45,zz+1.5),29,3.2,roll=.32*w)
@shot('33',5.4,SK+['dog','aino','roadg','bigm'])
def _(t,q,u):
    seaz(0); P=lambda s:Vector((-34+15*s,40*sin(s*.42-.5)-6,150+9*sin(s*.75)+1.5*s)); p=P(t); v=(P(t+.05)-p).normalized(); d=W['d']; d.at(*p,hd(v.x,v.y),2.6,pitch=-math.asin(v.z),roll=-.15); ride(q,.45,.7,(-.1,0,0),.3); road([P(t+.7-i*.06)+Vector((0,0,-.1)) for i in range(80)]); g=W['big'].rnd; b=[P(t-3*x) for x in g[:,0]]; W['big'].put(np.array(b)+(g[:,1:4]-.5)*np.array([4,4,3]),.28*(1-g[:,0])); SKY['aur'].outputs[0].default_value=3; c=P(t); look((c.x+8.5-5*u,c.y-9.5,c.z+3.6-1.6*u),(c.x-.6,c.y,c.z+1.5),27,8,roll=.08*sin(t*.8))
@shot('34',4.6,M+['ship','bigm','shockg','dog','aino','roadg'],flash=1.1)
def _(t,q,u):
    SKY['aur'].outputs[0].default_value=lp(2,5,sm(q,1.1,2.2)); f=max(0,q-1.1); s=W['s']; s.set(20,190,95,q*3,0,tilt=(.3*q,.25*q)); s.root.scale=(max(.01,1-sm(q,.5,1.1)),)*3; setglow(s.core,20+150*sm(q,.2,1.1)); g=W['big'].rnd; th=g[:,0]*6.28; ph=np.arccos(2*g[:,1]-1); v=(45+45*g[:,2])*(1-np.exp(-1.3*f)); W['big'].put(np.c_[20+v*np.sin(ph)*np.cos(th),190+v*np.sin(ph)*np.sin(th),95+v*np.cos(ph)-4*f*f],(f>0)*2.6*np.exp(-.35*f)*(.3+g[:,3])); W['shock'].hide_render=not 0<f<2; W['shock'].location=(20,190,95); W['shock'].scale=(75*f+.1,)*2+(20,); W['shock'].rotation_euler=(.35,.25,0); P=lambda s:Vector((26-9.5*s,75-15.5*s,34-8.6*s+.35*s*s)); p=P(t); v_=(P(t+.05)-p).normalized(); d=W['d']; d.at(*p,hd(v_.x,v_.y),2.5,pitch=.3); ride(q,.4,.4,(0,0,0),.2); road([P(t+.5-i*.045)+Vector((0,0,-.1)) for i in range(80)]); W['shock'].hide_render|=False; look((-3,-13,z0+1.3),(9,60,lp(29,24,u)),25,9,focus=60)
# ================= ACT 5 dawn
@shot('35',5.4,M+['dog','aino','fly'],1,[('a10',1.4)])
def _(t,q,u):
    palette('dawn'); SKY['aur'].outputs[0].default_value=.25*(1-u); a=W['a']; a.at(-.28,0,z0,.55); a.pose('sit',q,talk('a',q),(.02,.08,.55),blinkf(q),.4,(.5,-.1),arms=[(.2,.2,-.2),(-.75,.6,-.5)]); d=W['d']; d.at(.42,-.05,z0,-.25); d.pose('sit',q,.12,(0,.1,-.45),wag=.35); flies(q,0,2,6); look((.5-.3*u,-2.7+.15*u,z0+.72),(.06,0,z0+.66),40,3.2)
@shot('36',3.6,M+['dog'],1,[('h7',1.5)])
def _(t,q,u):
    palette('dawn'); SKY['aur'].outputs[0].default_value=0; d=W['d']; d.at(0,0,z0,.1); d.pose('sit',q,talk('h',q),(0,.3*sm(q,.4,.9)*(1-sm(q,1.2,1.4)),.0),wag=.5,blink=.95<q<1.05 or 2.75<q<2.9); look((.05,-1.45,z0+.8),(0,-.2,z0+.8),52,2.8)
@shot('37',4.6,M+['ukki','dog','aino'],1,[('u3',.4)])
def _(t,q,u):
    palette('dawn'); SKY['aur'].outputs[0].default_value=0; a=W['u']; a.at(PX-.75,PY+.35,PZ,.75); a.pose('stand',q,talk('u',q),(0,0,.1),blinkf(q),.3,arms=[(-.1,.15,-.3),(-2.4+.1*sin(q*8),-.5,-.5)])
    for c,o,m in((W['d'],0,'run'),(W['a'],.9,'run')):
        s=q-.7-o*.45; k=s*2.6; lat=.80 if o==0 else lp(-.38,.22,sm(k,2.6,5.2)); x,y=PX+3.9-k*.48*1.55+.8*lat,PY-5.3+k*.88*1.0+.55*lat; c.at(x,y,h1(x,y) if y<PY-1.9 else PZ,hd(-.62,.78)); c.pose(m,q*.85,.4)
    look((-8.3,3.0,PZ+1.35),(PX+.6,PY-1.2,PZ+.95),30,5.5)
@shot('38',9.6,M+['ukki'],1,[('l5',1.6),('u4',6.0)])
def _(t,q,u):
    palette('dawn'); SKY['aur'].outputs[0].default_value=0; a=W['u']; a.at(PX-.1,PY,PZ,.62); lk=sm(q,1.5,2.1); s=sm(q,.7,1.5); up=sm(q,4.9,5.5); a.pose('stand',q*.6,talk('u',q),(lp(.0,.4,lk)*(1-up)-.22*up,0,.0),blinkf(q,3.3) or 8.6<q<8.8,.5*up*(q>8.2),(0,-.7*lk*(1-up)),arms=[(-.05,.1,-.2),(-.55*s,.12,-1.9*s)]); a.medal.scale=(1.2*s,)*3; setemit(a.medalm,(5+4*sin(q*6)+talk('l',q)*16)*s*(1-sm(q,8.4,9))); look(L3((-11.6,7.3,PZ+1.3),(-12.15,8.15,PZ+1.42),sm(u)),(PX-.08,PY-.05,PZ+1.42),42,3)
@shot('39',7.5,M+['fly'],credits=1)
def _(t,q,u):
    palette('dawn'); SKY['aur'].outputs[0].default_value=.0; flies(q,-6,4,9); e=sm(u); look(L3((-5,-2,z0+1.5),(3,-15,z0+8.5),e),L3((-12,14,3.2),(-5,30,12),e),27,11)
for s in S:
    if s['id'] in ['']: s['step']=2
T0={}; _t=0
for s in S: T0[s['id']]=_t; s['t0']=_t; s['n']=round(s['dur']*24); _t+=s['n']/24
TOTAL=_t
def render(s,frames,out):
    stage(s['gs'],s['id']); CUR['lines']=s['lines']; sc=bpy.context.scene
    C=[W[k] for k in('d','a','u') if hasattr(W[k],'bake')]; ghib.QUIET[0]=1; rig.perform(s['id'],C,s['fn'],s['n'],s['id'] in('31','32','33')); ghib.QUIET[0]=0; print('SOLVED',s['id'],flush=True)
    for f in frames:
        t=f/24; q=t
        for c in C: c.cur=f; c.raw=[]
        for n in TIME: n.outputs[0].default_value=s['t0']+t
        s['fn'](t,q,t/s['dur']); bpy.context.view_layer.update(); ghib.inkwidth(sc.camera); sc.render.filepath=out(s,f); bpy.ops.render.render(write_still=True)
