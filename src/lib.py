import bpy,math,random,json,wave
import numpy as np
from mathutils import Vector,Matrix,Euler,noise
from math import sin,cos,pi,radians
R=random.Random(7); NR=np.random.default_rng(7)
D=bpy.data; TIME=[]   # value nodes fed with time
def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def link(o,parent=None):
    bpy.context.scene.collection.objects.link(o)
    if parent: o.parent=parent
    return o
def empty(name,parent=None,loc=(0,0,0)):
    o=D.objects.new(name,None); link(o,parent); o.location=loc; return o
def hexc(h):
    h=h.lstrip('#'); c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c)+(1,)
class N:
    """tiny node helper"""
    def __init__(s,tree): s.t=tree
    def __call__(s,kind,_o=None,**inp):
        n=s.t.nodes.new(kind)
        for k,v in (_o or {}).items(): setattr(n,k,v)
        for k,v in inp.items():
            key=int(k[1:]) if k[0]=='i' and k[1:].isdigit() else k.replace('_',' ')
            s.set(n.inputs[key],v)
        return n
    def set(s,sock,v):
        if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,sock)
        elif isinstance(v,bpy.types.Node): s.t.links.new(v.outputs[0],sock)
        else: sock.default_value=v
    def math(s,op,a,b=0.0,c=0.0):
        n=s.t.nodes.new('ShaderNodeMath'); n.operation=op
        s.set(n.inputs[0],a); s.set(n.inputs[1],b); s.set(n.inputs[2],c); return n.outputs[0]
    def ramp(s,fac,stops):
        n=s.t.nodes.new('ShaderNodeValToRGB'); s.set(n.inputs[0],fac); e=n.color_ramp.elements
        while len(e)<len(stops): e.new(.5)
        for el,(p,c) in zip(e,stops): el.position=p; el.color=c if len(c)==4 else (*c,1)
        return n.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        n=s.t.nodes.new('ShaderNodeMix'); n.data_type='RGBA'; n.blend_type=mode
        s.set(n.inputs[0],f); s.set(n.inputs[6],a); s.set(n.inputs[7],b); return n.outputs[2]
    def time(s):
        n=s.t.nodes.new('ShaderNodeValue'); n.label='TIME'; TIME.append(n); return n.outputs[0]
def newmat(name):
    m=D.materials.new(name); m.use_nodes=True; m.node_tree.nodes.clear(); n=N(m.node_tree)
    out=n('ShaderNodeOutputMaterial'); return m,n,out
def mat(name,col,rough=.7,var=.12,scale=6,metal=0,emit=0,ecol=None,sss=0,coat=0,bump=0):
    m,n,out=newmat(name); c=hexc(col) if isinstance(col,str) else col
    tc=n('ShaderNodeTexCoord'); nz=n('ShaderNodeTexNoise',Vector=tc.outputs['Object'],Scale=scale,Detail=5.0)
    dark=tuple(x*(1-var*2.2) for x in c[:3])+(1,); lite=tuple(min(1,x*(1+var*1.6)) for x in c[:3])+(1,)
    b=n('ShaderNodeBsdfPrincipled',Base_Color=n.ramp(nz.outputs[0],[(.3,dark),(.7,lite)]),Roughness=rough,Metallic=metal)
    if sss: b.inputs['Subsurface Weight'].default_value=sss; b.inputs['Subsurface Radius'].default_value=(.05,.02,.01); b.inputs['Subsurface Scale'].default_value=.4
    if coat: b.inputs['Coat Weight'].default_value=coat
    if bump:
        bp=n('ShaderNodeBump',Strength=bump,Distance=.02,Height=n('ShaderNodeTexNoise',Vector=tc.outputs['Object'],Scale=scale*5,Detail=6.0).outputs[0]); n.set(b.inputs['Normal'],bp)
    b.inputs['Emission Color'].default_value=hexc(ecol) if ecol else c
    b.inputs['Emission Strength'].default_value=emit
    n.set(out.inputs[0],b); m['b']=b.name; return m
def setemit(m,v): m.node_tree.nodes[m['b']].inputs['Emission Strength'].default_value=v
def glow(name,col,s=5.0):
    m,n,out=newmat(name); e=n('ShaderNodeEmission',Color=hexc(col),Strength=s); n.set(out.inputs[0],e); m['e']=e.name; return m
def setglow(m,v): m.node_tree.nodes[m['e']].inputs['Strength'].default_value=v
def mesh(name,v,f,m=None,parent=None,smooth=True):
    me=D.meshes.new(name); me.from_pydata([tuple(x) for x in v],[],f); me.update()
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    if m: me.materials.append(m)
    return link(D.objects.new(name,me),parent)
def npmesh(name,V,F,m=None,attr=None,smooth=True):
    """fast mesh from numpy (F uniform size)"""
    me=D.meshes.new(name); k=F.shape[1]
    me.vertices.add(len(V)); me.vertices.foreach_set('co',V.astype('f').ravel())
    me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.astype('i').ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,F.size,k,dtype='i'))
    me.update(calc_edges=True); me.polygons.foreach_set('use_smooth',[smooth]*len(F))
    for a,val in (attr or {}).items():
        x=me.attributes.new(a,'FLOAT','POINT'); x.data.foreach_set('value',val.astype('f'))
    if m: me.materials.append(m)
    return link(D.objects.new(name,me))
def ball(name,loc,s,m,parent=None,rot=(0,0,0),seg=24):
    v,f=[],[]; ri=seg//2
    for i in range(ri+1):
        a=pi*i/ri
        for j in range(seg):
            b=2*pi*j/seg; v.append((sin(a)*cos(b),sin(a)*sin(b),cos(a)))
    for i in range(ri):
        for j in range(seg): f.append((i*seg+j,(i+1)*seg+j,(i+1)*seg+(j+1)%seg,i*seg+(j+1)%seg))
    o=mesh(name,v,f,m,parent); o.location=loc; o.scale=s if hasattr(s,'__len__') else (s,)*3; o.rotation_euler=rot; return o
def lathe(name,prof,m,parent=None,seg=48,loc=(0,0,0),wob=0):
    v,f=[],[]
    for r,z in prof:
        for j in range(seg):
            a=2*pi*j/seg; rr=r*(1+wob*sin(a*7)+wob*.6*sin(a*13+1)); v.append((rr*cos(a),rr*sin(a),z))
    for i in range(len(prof)-1):
        for j in range(seg): f.append((i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j))
    o=mesh(name,v,f,m,parent); o.location=loc; return o
def box(name,loc,s,m,parent=None,rot=(0,0,0),bev=.02):
    v=[(x*.5,y*.5,z*.5) for x in(-1,1) for y in(-1,1) for z in(-1,1)]
    f=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    v=[(a*s[0],b*s[1],c*s[2]) for a,b,c in v]
    o=mesh(name,v,f,m,parent,False); o.location=loc; o.rotation_euler=rot
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=2
    return o
def tube(name,pts,rads,m,parent=None,seg=10):
    v,f=[],[]; P=[Vector(p) for p in pts]
    for i,p in enumerate(P):
        d=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized(); q=d.to_track_quat('Z','Y')
        for j in range(seg):
            a=2*pi*j/seg; v.append(p+q@Vector((cos(a)*rads[i],sin(a)*rads[i],0)))
    for i in range(len(P)-1):
        for j in range(seg): f.append((i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j))
    f+= [tuple(range(seg))[::-1],tuple((len(P)-1)*seg+j for j in range(seg))]
    return mesh(name,v,f,m,parent)
def blob(name,parts,m,parent=None,vox=.012,loc=(0,0,0),smooth=6):
    """union of ellipsoids, voxel remeshed into one skin. parts: (loc,scale[,rot])"""
    tmp=[ball('t',p[0],p[1],None,rot=p[2] if len(p)>2 else (0,0,0),seg=20) for p in parts]
    V,F,k=[],[],0
    for o in tmp:
        M=Matrix.LocRotScale(o.location,o.rotation_euler,o.scale)
        V+= [M@v.co for v in o.data.vertices]; F+=[tuple(i+k for i in p.vertices) for p in o.data.polygons]; k+=len(o.data.vertices)
    for o in tmp: D.objects.remove(o)
    o=mesh(name,V,F,m); r=o.modifiers.new('r','REMESH'); r.mode='VOXEL'; r.voxel_size=vox; r.use_smooth_shade=True
    s=o.modifiers.new('s','SMOOTH'); s.iterations=smooth; s.factor=.5
    me=D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data=me
    if not me.materials: me.materials.append(m)
    me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); o.parent=parent; o.location=loc; return o
# ---------------------------------------------------------------- fur
AURA=[]
def furmat(name,root,tip):
    m,n,out=newmat(name); hi=n('ShaderNodeHairInfo'); c=n.ramp(hi.outputs['Intercept'],[(0,hexc(root)),(.8,hexc(tip))])
    rnd=n.math('MULTIPLY_ADD',hi.outputs['Random'],.3,.82); c=n.mix(1.0,c,n('ShaderNodeCombineColor',Red=rnd,Green=rnd,Blue=rnd).outputs[0],'MULTIPLY')
    b=n('ShaderNodeBsdfPrincipled',Base_Color=c,Roughness=.65); b.inputs['Sheen Weight'].default_value=.3
    g=n('ShaderNodeNewGeometry'); nz=n('ShaderNodeTexNoise',Vector=g.outputs['Position'],Scale=1.6)
    b.inputs['Emission Color'].default_value=(.1,1,.7,1); n.set(b.inputs['Emission Color'],n.ramp(nz.outputs[0],[(.3,(.02,.9,.45,1)),(.5,(.05,.7,1,1)),(.7,(.6,.2,1,1))]))
    v=n('ShaderNodeValue'); v.outputs[0].default_value=0; AURA.append(v); n.set(b.inputs['Emission Strength'],v)
    n.set(out.inputs[0],b); return m
def fur(o,length,count,m,child=30,down=.0,clump=.35):
    o.data.materials.append(m); ps=o.modifiers.new('fur','PARTICLE_SYSTEM').particle_system; s=ps.settings
    s.type='HAIR'; s.count=count; s.hair_length=length; s.hair_step=4; s.render_step=3; s.material=len(o.data.materials)
    s.child_type='INTERPOLATED'; s.rendered_child_count=child; s.child_percent=2; s.clump_factor=clump
    s.normal_factor=.012; s.object_align_factor=(0,down,-down*.8); s.roughness_1=.012; s.roughness_2=.02; s.roughness_endpoint=.015
    s.root_radius=.35; s.tip_radius=.03; s.radius_scale=.006; s.length_random=.4
# ---------------------------------------------------------------- characters
class Dog:
    def __init__(s):
        s.root=empty('dog'); s.body=empty('dbody',s.root,(0,0,.44)); W=furmat('furW','#b9a88f','#fff6e6'); G=furmat('furG','#7d5f42','#d9b384')
        skin=mat('dskin','#cdbb9f'); dark=mat('dnose','#15110f',.25,coat=.6); s.eyem=mat('deye','#120a06',.05,coat=1)
        b=blob('dogbody',[((0,-.17,.0),(.135,.17,.15)),((0,.05,.0),(.12,.2,.125)),((0,.2,.0),(.125,.13,.135)),((0,-.27,.07),(.1,.11,.13))],skin,s.body)
        fur(b,.075,1500,W,34,.012)
        s.neck=empty('dneck',s.body,(0,-.3,.12)); s.head=empty('dhead',s.neck,(0,-.07,.13))
        n=blob('dogneck',[((0,0,.0),(.115,.11,.13)),((0,-.03,-.09),(.11,.09,.1))],skin,s.neck); fur(n,.085,700,W,34,.02)
        h=blob('doghead',[((0,0,.02),(.105,.1,.095)),((0,-.03,-.02),(.115,.08,.07)),((0,-.11,-.025),(.05,.075,.042)),((0,-.05,.05),(.07,.06,.05))],skin,s.head,.008)
        vg=h.vertex_groups.new(name='len')
        for v in h.data.vertices:
            c=v.co; muz=max(0,min(1,(-c.y-.045)/.06)); vg.add([v.index],max(.12,1-muz*.95),'REPLACE')
        fur(h,.045,1100,W,34,.012); h.particle_systems[0].vertex_group_length='len'
        s.jaw=empty('djaw',s.head,(0,-.06,-.05)); blob('dogjaw',[((0,-.045,-.008),(.034,.06,.014))],skin,s.jaw,.006)
        ball('tongue',(0,-.05,.004),(.022,.05,.006),mat('tongue','#d9606a',.3),s.jaw)
        ball('mouthin',(0,-.1,-.052),(.034,.06,.012),mat('dmouth','#3a1114',.5),s.head)
        ball('nose',(0,-.182,-.004),(.022,.016,.017),dark,s.head)
        s.lids=[]; hl=glow('dhl','#ffffff',3)
        for x in(-1,1):
            e=ball('deye',(x*.045,-.092,.03),(.019,.012,.022),s.eyem,s.head,(0,0,x*.35)); ball('dhl',(x*.045+.006,-.106,.038),.0045,hl,s.head); s.lids.append(e)
            ear=empty('dear',s.head,(x*.065,.0,.09)); ear.rotation_euler=(0,x*.25,0)
            eo=blob('dogear',[((0,0,.015),(.04,.018,.035)),((0,0,.05),(.027,.013,.04)),((0,0,.085),(.013,.009,.035))],skin,ear,.007); fur(eo,.012,160,G,24)
            setattr(s,'earL' if x<0 else 'earR',ear)
        s.legs=[]
        for k,(x,y) in enumerate([(-.075,-.2),(.075,-.2),(-.08,.2),(.08,.2)]):
            up=empty('dup',s.body,(x,y,-.05)); lo=empty('dlo',up,(0,0,-.2)); hind=k>1
            u=blob('dogup',[((0,0,-.03),(.055,.075 if hind else .06,.09)),((0,0,-.13),(.04,.045,.09))],skin,up); fur(u,.05 if hind else .035,350,W,26,.01)
            l=blob('doglo',[((0,0,-.07),(.028,.03,.1)),((0,-.02,-.165),(.034,.048,.025))],skin,lo,.009); fur(l,.016,260,W,24)
            s.legs.append((up,lo))
        s.tail=empty('dtail',s.body,(0,.3,.09)); pts=[((0,.03*sin(a)+.09*(1-cos(a))*.6-.1*sin(a*.5)*.2,.12*sin(a*.62)+.02),(.035,.035,.035)) for a in np.linspace(0,pi*1.35,9)]
        t=blob('dogtail',pts,skin,s.tail); fur(t,.12,420,W,34,0,.2)
        red=mat('collar','#b3231f',.5); s.star=mat('dstar','#ffd76a',.25,metal=.6,emit=0,ecol='#5cffc8')
        c=lathe('collar',[(.132,-.016),(.14,0),(.132,.016)],red,s.neck,32,(0,-.045,-.03)); c.rotation_euler=(.55,0,0)
        s.medal=star5('medal',.036,.012,s.star,s.neck); s.medal.location=(0,-.2,-.125); s.medal.rotation_euler=(pi/2-.35,0,0)
        s.light=D.lights.new('dl','POINT'); s.light.color=(.25,1,.75); s.light.energy=0; s.light.shadow_soft_size=.3; lo=link(D.objects.new('dl',s.light),s.neck); lo.location=(0,-.4,-.05)
        s.aura(0)
    def aura(s,v):
        for a in AURA: a.outputs[0].default_value=v
        s.light.energy=v*60; setemit(s.star,min(12,v*20))
    def at(s,x,y,z,head=0,scale=1,pitch=0,roll=0): s.root.location=(x,y,z); s.root.rotation_euler=(pitch,roll,head); s.root.scale=(scale,)*3
    def pose(s,mode,t,mouth=0,look=(0,0,0),amp=1,wag=.4,blink=False):
        L=s.legs; b=s.body; b.rotation_euler=(0,0,0); b.location=(0,0,.44); N0=0
        def leg(i,a,k): L[i][0].rotation_euler=(a,0,0); L[i][1].rotation_euler=(k,0,0)
        if mode=='run':
            p=t*2*pi*2.3; b.location.z=.44+.07*sin(p+.6)*amp; b.rotation_euler.x=.17*sin(p+1.9)*amp; N0=-.13*sin(p+1.9)*amp
            for i,ph in enumerate([0,.45,2.5,2.9]):
                a=1.0*sin(p+ph)*amp; leg(i,a,(max(0,cos(p+ph))*1.25 if i<2 else -.15-max(0,cos(p+ph))*.9)*amp)
            ear=-.75; ty=-.5+.25*sin(p)
        elif mode=='walk':
            p=t*2*pi*1.1; b.location.z=.44+.008*sin(2*p)
            for i,ph in enumerate([0,pi,pi*.5+pi,pi*.5]): leg(i,.38*sin(p+ph)*amp,(max(0,cos(p+ph))*.6)*(1 if i<2 else -.5)*amp)
            ear=0; ty=.12*sin(p)
        elif mode=='leap':
            b.rotation_euler.x=-.12*amp; leg(0,-1.25,.25);leg(1,-1.05,.4);leg(2,1.15,-.35);leg(3,.95,-.25); ear=-.8; ty=-.6; N0=.05
        elif mode=='sit':
            b.location=(0,0,.36); b.rotation_euler.x=-.72; N0=.62; leg(0,.72,.0);leg(1,.72,.0);leg(2,-.72,1.0);leg(3,-.72,1.0); ear=0; ty=.7
            for i in(2,3): L[i][1].rotation_euler.x=1.75
            b.scale=(1,1,1+.008*sin(t*3))
        elif mode=='crouch':
            b.location.z=.36; b.rotation_euler.x=.12; leg(0,-.55,.75);leg(1,-.5,.7);leg(2,-.2,.55);leg(3,-.25,.6); ear=-.55; ty=-.2; N0=-.2
        elif mode=='float':
            leg(0,-.4+.2*sin(t*3),.4);leg(1,-.3+.2*sin(t*2.6+1),.5);leg(2,.4+.2*sin(t*2.8),-.4);leg(3,.5+.2*sin(t*3.1+2),-.3); ear=-.3+.2*sin(t*5); ty=.3*sin(t*2)
        else:
            for i in range(4): leg(i,0,0)
            b.scale=(1+.01*sin(t*4),1,1); ear=0; ty=0
        s.neck.rotation_euler=(N0+look[0]*.4,0,look[2]*.4); s.head.rotation_euler=(N0*.4+look[0]*.6,look[1],look[2]*.6)
        s.jaw.rotation_euler=(.06+mouth*.55,0,0); s.tail.rotation_euler=(ty,0,wag*sin(t*13))
        for e,x in((s.earL,-1),(s.earR,1)): e.rotation_euler=(-ear,x*(.25+abs(ear)*.3),0)
        for e in s.lids: e.scale.z=.003 if blink else .022
def star5(name,r,d,m,parent=None):
    v=[(0,0,d),(0,0,-d)]+[((r if i%2==0 else r*.42)*sin(i*pi/5),(r if i%2==0 else r*.42)*cos(i*pi/5),0) for i in range(10)]
    f=[(0,2+(i+1)%10,2+i) for i in range(10)]+[(1,2+i,2+(i+1)%10) for i in range(10)]
    return mesh(name,v,f,m,parent,False)
class Person:
    def __init__(s,kind):
        k=kind=='aino'; s.k=k; H=dict(r=.17,hz=.985,sh=.76,hip=.4,arm=.15,leg=.18,w=.115) if k else dict(r=.155,hz=1.6,sh=1.32,hip=.8,arm=.29,leg=.38,w=.21); s.H=H
        r=H['r']; skin=mat(kind+'skin','#f3c3a1' if k else '#d9a284',.55,.04,3,sss=.25)
        s.root=empty(kind); s.body=empty(kind+'b',s.root,(0,0,H['hip'])); z=lambda q:q-H['hip']
        coat=mat(kind+'coat','#f0b323' if k else '#3f5a4a',.42 if k else .9,.07,5,coat=.25 if k else 0,bump=0 if k else .4)
        w=H['w']
        if k: prof=[(.0,z(.8)),(.06,z(.8)),(.1,z(.765)),(.122,z(.69)),(.14,z(.58)),(.175,z(.44)),(.215,z(.33)),(.205,z(.325)),(.1,z(.42))]
        else: prof=[(.0,z(1.42)),(.08,z(1.42)),(.17,z(1.37)),(.215,z(1.25)),(.23,z(1.05)),(.235,z(.9)),(.225,z(.74)),(.2,z(.73)),(.1,z(.8))]
        t=lathe(kind+'torso',prof,coat,s.body,48,wob=.012); t.scale=(1,.86,1); ss=t.modifiers.new('s','SUBSURF'); ss.levels=ss.render_levels=1
        for i in range(3): ball('btn',(0,-(.108+.02*i if k else .197),z((.7-.09*i) if k else (1.24-.15*i))),(.013,.007,.013),mat('btn','#8a3b1c' if k else '#c9b48a',.3),s.body)
        s.neck=empty(kind+'n',s.body,(0,0,z(H['sh']+.03))); s.head=empty(kind+'h',s.neck,(0,0,H['hz']-H['sh']-.03))
        tube('nk',[(0,0,-.05),(0,0,.12)],[.045 if k else .07]*2,skin,s.neck)
        blob(kind+'head',[((0,0,0),(r,r*.95,r*.98)),((0,-r*.22,-r*.42),(r*.72,r*.7,r*.55)),((r*.45,-r*.35,-r*.3),(r*.42,r*.45,r*.38)),((-r*.45,-r*.35,-r*.3),(r*.42,r*.45,r*.38))],skin,s.head,.012)
        ball('nose',(0,-r*(1.0 if k else 1.02),-r*.24),(r*.07,r*.07,r*.06) if k else (r*.19,r*.22,r*.17),skin,s.head)
        W=mat('ewhite','#fbf7f0',.2,0); iris=mat(kind+'iris','#5a3418' if k else '#4d6b7a',.1,.1,20,coat=1); pup=mat('pup','#0b0605',.05,coat=1); hl=glow('hl','#ffffff',2.5)
        hairc='#4a2a18' if k else '#d9d6cf'; hm=mat(kind+'hair',hairc,.45,.22,14); s.hairm=hm; s.eyes=[]; s.brows=[]
        for x in(-1,1):
            e=empty('eye',s.head,(x*r*.4,-r*.875,-r*.08)); e.rotation_euler=(0,0,x*.36); es=1 if k else .62
            ball('ew',(0,r*.02,0),(r*.185*es,r*.06,r*.225*es),W,e); s.eyes.append(e)
            i=empty('iris',e); ball('ei',(0,-r*.024,0),(r*.145*es,r*.045,r*.19*es),iris,i); ball('ep',(0,-r*.042,0),(r*.085*es,r*.036,r*.12*es),pup,i)
            ball('hl',(r*.05,-r*.075,r*.075*es),(r*.04,r*.014,r*.046),hl,i); ball('hl2',(-r*.05,-r*.07,-r*.07*es),(r*.02,r*.012,r*.022),hl,i); e['i']=i.name
            b=tube('brow',[(-r*.17,0,-r*.02*x),(0,-r*.03,r*.03),(r*.17,0,r*.02*x)],[r*.018,r*.032 if k else r*.07,r*.018],hm,s.head); b.location=(x*r*.42,-r*.9,r*.36 if k else r*.27); b.rotation_euler=(0,0,x*.36); s.brows.append(b)
            ball('ear',(x*r*.98,r*.05,-r*.12),(r*.1,r*.16,r*.2),skin,s.head)
            if k: ball('blush',(x*r*.6,-r*.735,-r*.36),(r*.15,r*.05,r*.09),mat('blush','#ee9480',.8,.02),s.head,(0,0,x*.6))
        s.mouth=ball('mouth',(0,-r*(.885 if k else .9),-r*.55),(r*.13,r*.05,r*.02),mat('mouth','#7a2323',.6),s.head)
        s.tear=ball('tear',(-r*.42,-r*.97,-r*.4),(r*.035,r*.03,r*.055),mat('tear','#cfeaff',.02,0,coat=1,emit=.5),s.head); s.tear.hide_render=True
        if k:
            P=[((0,r*.16,r*.16),(r*1.09,r*1.0,r*1.02)),((0,r*.35,-r*.35),(r*1.05,r*.75,r*.7))]
            for x in(-1,1): P+=[((x*r*.98,-r*.1,-r*.3),(r*.2,r*.42,r*.62)),((x*r*.95,r*.1,-r*.72),(r*.24,r*.38,r*.28))]
            for q in np.linspace(-.66,.66,7): P.append(((q*r*1.05,-r*(.97-.42*q*q),r*(.52+.04*sin(q*9))),(r*.17,r*.12,r*.3),(.25,q*.5,0)))
            blob('hair',P,hm,s.head,.009,smooth=4)
            tube('ahoge',[(0,0,r*1.1),(.01,-.02,r*1.32),(.04,-.05,r*1.42)],[.012,.009,.002],hm,s.head)
        else:
            P=[((0,r*.3,-r*.1),(r*1.03,r*.8,r*.75))]; blob('hair',P,hm,s.head)
            P=[((x*r*.3,-r*.98,-r*.42),(r*.34,r*.16,r*.13),(0,x*.35,x*.3)) for x in(-1,1)]; blob('mous',P,hm,s.head,.008)
            P=[((0,-r*.55,-r*.95),(r*.6,r*.42,r*.45))]+[((x*r*.68,-r*.35,-r*.6),(r*.28,r*.4,r*.45)) for x in(-1,1)]; blob('beard',P,hm,s.head,.01)
            cap=mat('cap','#5b4a3a',.95,.15,30,bump=.5); blob('cap',[((0,r*.05,r*.62),(r*1.12,r*1.12,r*.42)),((0,-r*.9,r*.5),(r*.7,r*.42,r*.08))],cap,s.head,.012)
            s.medalm=mat('umedal','#ffd76a',.25,metal=.6,emit=0,ecol='#5cffc8'); s.medal=star5('umedal',.05,.016,s.medalm,s.body); s.medal.location=(.1,-.2,z(1.2)); s.medal.rotation_euler=(pi/2,0,0); s.medal.scale=(0,0,0)
        s.arms=[];s.legs=[]; boot=mat(kind+'boot','#c2352b' if k else '#2e2621',.3,.05,coat=.5 if k else 0); pant=mat(kind+'pant','#38506e' if k else '#4a4038',.9)
        for x in(-1,1):
            a=H['arm']; ar=.042 if k else .062; up=empty('ua',s.body,(x*w,0,z(H['sh']-.02))); lo=empty('la',up,(0,0,-a))
            tube('ua',[(0,0,.015),(0,0,-a*.5),(0,0,-a)],[ar*.95,ar,ar*.95],coat,up); ball('elb',(0,0,0),ar*.95,coat,lo); ball('shd',(0,0,0),ar*1.05,coat,up)
            tube('la',[(0,0,0),(0,0,-a*.92)],[ar*.95,ar*1.12],coat,lo); blob('hand',[((0,0,-a-.02),(ar*.62,ar*.75,ar*.85)),((-x*ar*.4,-ar*.55,-a-.005),(ar*.25,ar*.3,ar*.45))],skin,lo,.008); s.arms.append((up,lo,x))
            g=H['leg']; lr=.05 if k else .085; ul=empty('ul',s.body,(x*w*.55,0,0)); ll=empty('ll',ul,(0,0,-g))
            tube('ul',[(0,0,.03),(0,0,-g)],[lr*1.1,lr],pant,ul); ball('kn',(0,0,0),lr,pant,ll); tube('ll',[(0,0,0),(0,0,-g)],[lr,lr*.9],pant,ll)
            blob('boot',[((0,0,-g*.85),(lr*1.1,lr*1.15,g*.4)),((0,-lr*.9,-g-.0),(lr*1.05,lr*1.75,lr*.62))],boot,ll,.01); s.legs.append((ul,ll))
        if k:
            sc=mat('scarf','#c8281f',.95,.12,40,bump=.4); s.scarfm=sc; s.scarf=blob('scarf',[((.085*cos(a),.075*sin(a),.012*sin(a*3)),(.047,.047,.036)) for a in np.linspace(0,2*pi,13)[:-1]],sc,s.neck,.01); s.scarf.location=(0,0,.015)
            s.tailr=Ribbon('sctail',.042,.4,sc,s.neck,(.03,.08,.02))
    def at(s,x,y,z,head=0,scale=1,pitch=0,roll=0): s.root.location=(x,y,z); s.root.rotation_euler=(pitch,roll,head); s.root.scale=(scale,)*3
    def scarfon(s,v):
        s.scarf.hide_render=not v; s.tailr.o.hide_render=not v
    def pose(s,mode,t,mouth=0,look=(0,0,0),blink=False,brow=0,gaze=(0,0),arms=None,wind=.6):
        h=s.H['hip']; b=s.body; b.location=(0,0,h); b.rotation_euler=(0,0,0); A=[(0,.14,-.15),(0,.14,-.15)]; G=[(0,0),(0,0)]
        if mode=='run':
            p=t*2*pi*1.9; b.location.z=h+.03*abs(sin(p)); b.rotation_euler.x=.16; q=sin(p); A=[(q*.9,.2,-1.2),(-q*.9,.2,-1.2)]; G=[(-q*.8,max(0,cos(p))*1.1),(q*.8,max(0,-cos(p))*1.1)]
        elif mode=='sit': b.location.z=.09; G=[(-1.45,.35),(-1.38,.25)]; A=[(.35,.25,-.1),(.35,.25,-.1)]; b.rotation_euler.x=-.1
        elif mode=='float':
            A=[(-2.3+.3*sin(t*3),.5,-.3),(-1.9+.3*sin(t*2.7+1),.7,-.4)]; G=[(-.3+.35*sin(t*3.4),.6),(.2+.35*sin(t*3+2),.7)]; b.rotation_euler.x=.1*sin(t*2)
        elif mode=='ride': G=[(-1.1,.9),(-1.1,.9)]; A=[(-.95,.15,-.35),(-.95,.15,-.35)]; b.rotation_euler.x=.35
        else: b.rotation_euler.y=.015*sin(t*1.7)
        if arms: A=arms
        for (u,l,x),(a,o,e) in zip(s.arms,A): u.rotation_euler=(a,-x*o,0); l.rotation_euler=(e,0,0)
        for (u,l),(a,kn),x in zip(s.legs,G,(-1,1)): u.rotation_euler=(a,0,x*.12 if mode=='sit' else 0); u.rotation_euler.y=-x*(.45 if mode=='ride' else 0); l.rotation_euler=(kn,0,0)
        s.neck.rotation_euler=(look[0]*.4-b.rotation_euler.x*.6,look[1]*.4,look[2]*.4); s.head.rotation_euler=(look[0]*.6,look[1]*.6,look[2]*.6)
        r=s.H['r']; s.mouth.scale=(r*(.15-.03*mouth),r*.05,r*(.018+.15*mouth))
        for e in s.eyes: e.scale=(1,1,.07 if blink else 1); D.objects[e['i']].location=(gaze[0]*r*.05,0,gaze[1]*r*.05)
        for br,x in zip(s.brows,(-1,1)): br.rotation_euler.y=-x*brow*.45; br.location.z=r*(.36 if s.k else .27)+abs(brow)*r*.05
        if s.k: s.tailr.wave(t,wind)
class Ribbon:
    def __init__(s,name,w,L,m,parent=None,loc=(0,0,0),n=14):
        s.w,s.L,s.n=w,L,n; f=[(i*2,i*2+1,i*2+3,i*2+2) for i in range(n-1)]
        s.o=mesh(name,[(0,0,0)]*(2*n),f,m,parent); s.o.location=loc; k=s.o.modifiers.new('s','SOLIDIFY'); k.thickness=.012; s.wave(0,.5)
    def wave(s,t,wind):
        co=[]; y=z=0; d=s.L/s.n
        for i in range(s.n):
            u=i/s.n; a=-1.35*(1-wind)+wind*.1+.5*wind*sin(t*8-u*6)*u+.06*sin(t*2-u*3); co+=[(-s.w+.03*sin(t*5-u*5)*u,y,z),(s.w+.03*sin(t*5-u*5)*u,y,z+.012*sin(u*9+t*4))]; y+=d*cos(a); z+=d*sin(a)
        s.o.data.vertices.foreach_set('co',np.array(co,'f').ravel()); s.o.data.update()
class Alien:
    def __init__(s,i=0,lead=False):
        s.root=empty('alien'); s.i=i; robe=ALM.get('robe') or ALM.setdefault('robe',mat('arobe','#46548c',.55,.2,3,coat=.15,bump=.3)); mask=ALM.get('mask') or ALM.setdefault('mask',mat('amask','#f6ecd2',.4,.05,7,sss=.2,bump=.25))
        s.gm=glow('aeye%d'%i,'#ff5a2a' if lead else '#ffc061',6); gold=ALM.get('gold') or ALM.setdefault('gold',mat('agold','#e8b452',.3,.05,10,metal=.9))
        lathe('robe',[(.62,0),(.5,.25),(.36,.8),(.27,1.5),(.25,1.95),(.33,2.2),(.3,2.35),(.1,2.45),(0,2.46)],robe,s.root,64,wob=.05)
        for q in range(3): lathe('ring',[(.3-.03*q,-.012),(.325-.03*q,0),(.3-.03*q,.012)],gold,s.root,40,(0,0,1.45+q*.25))
        s.head=empty('ahead',s.root,(0,0,2.72)); lathe('mask',[(0,-.36),(.1,-.33),(.2,-.18),(.27,.05),(.25,.25),(.14,.38),(0,.42)],mask,s.head,40).scale=(1,.8,1)
        for a in range(7 if lead else 4):
            q=(a-(3 if lead else 1.5))*.3; tube('horn',[(sin(q)*.2,0,.3*cos(q)),(sin(q)*.42,.05,.62*cos(q)+.05),(sin(q)*.5+.05*sin(a),.12,.9*cos(q)+.1)],[.03,.02,.004],gold if lead else robe,s.head)
        s.eyes=[ball('ae',(x*.1,-.19,.06+(.0 if x else .13)),(.028,.03,.075),s.gm,s.head) for x in((-1,0,1) if lead else (-1,1))]
        s.arms=[]
        for x in(-1,1):
            u=empty('aa',s.root,(x*.3,0,2.15)); tube('aarm',[(0,0,0),(x*.12,-.1,-.45),(x*.1,-.35,-.85)],[.07,.05,.09],robe,u)
            tube('palm',[(x*.1,-.31,-.80),(x*.1,-.40,-.89),(x*.1,-.47,-.96)],[.030,.048,.034],mask,u)
            for f in range(3): tube('fing',[(x*.1+(f-1)*.026,-.44,-.93),(x*.1+(f-1)*.05,-.54,-1.03),(x*.1+(f-1)*.062,-.58,-1.18)],[.021,.017,.005],mask,u)
            tube('fing',[(x*.1-x*.03,-.38,-.87),(x*.1-x*.085,-.43,-.93),(x*.1-x*.10,-.47,-1.02)],[.019,.016,.005],mask,u)
            s.arms.append(u)
        if lead: s.root.scale=(1.18,)*3
    def pose(s,t,talk=0,tilt=0,raise_=0):
        k=s.i*1.7; s.head.rotation_euler=(.12+.13*talk+.04*sin(t+k),tilt+.05*sin(t*.7+k),.08*sin(t*.5+k)); s.head.location.z=2.72+.03*sin(t*1.3+k); setglow(s.gm,4+talk*22)
        for a,x in zip(s.arms,(-1,1)): a.rotation_euler=(-raise_-.1*sin(t+k),0,0)
ALM={}
# ---------------------------------------------------------------- landscape
def smooth(a,b,x): x=np.clip((x-a)/(b-a),0,1); return x*x*(3-2*x)
def H(x,y):
    x=np.asarray(x,float); y=np.asarray(y,float)
    h=1.3*np.sin(x*.045+1)*np.cos(y*.05)+.5*np.sin(x*.13+y*.09)+.18*np.sin(x*.4)*np.sin(y*.37)
    k=np.exp(-(x**2+y**2)/160); h=h*(1-k)+.9*k
    k=np.exp(-(((x+15)/8)**2+((y-13)/8)**2)**2); h=h*(1-k)+.5*k
    k=np.exp(-((y+42)/7)**2); h=h*(1-k)+.3*k
    lake=smooth(24,44,y+3*np.sin(x*.08)); return h*(1-lake)-5*lake
WATER=-1.5
def h1(x,y): return float(H(x,y))
def terrain():
    m,n,out=newmat('ground'); g=n('ShaderNodeNewGeometry'); nz=n('ShaderNodeTexNoise',Vector=g.outputs['Position'],Scale=.25,Detail=8.0)
    c=n.ramp(nz.outputs[0],[(.3,hexc('#2f4a1e')),(.55,hexc('#5b7a2c')),(.75,hexc('#7d8a3a'))]); n.set(out.inputs[0],n('ShaderNodeBsdfPrincipled',Base_Color=c,Roughness=.95))
    xs=np.linspace(-150,150,301); ys=np.linspace(-120,60,181); X,Y=np.meshgrid(xs,ys); V=np.c_[X.ravel(),Y.ravel(),H(X,Y).ravel()]; a=np.arange(180*301).reshape(180,301)[:,:300].ravel(); npmesh('ground',V,np.c_[a,a+1,a+302,a+301],m)
    m,n,out=newmat('water'); T=n.time(); g=n('ShaderNodeNewGeometry'); mp=n('ShaderNodeMapping',Vector=g.outputs['Position'],Scale=(.5,1.4,1.0)); nz=n('ShaderNodeTexNoise',{'noise_dimensions':'4D'},Vector=mp,W=n.math('MULTIPLY',T,.35),Scale=.9,Detail=4.0)
    bp=n('ShaderNodeBump',Strength=.5,Distance=.3,Height=nz.outputs[0]); b=n('ShaderNodeBsdfPrincipled',Base_Color=hexc('#0d2b38'),Roughness=.06,Normal=bp); b.inputs['Specular IOR Level'].default_value=.8; n.set(out.inputs[0],b)
    mesh('water',[(-700,20,WATER),(700,20,WATER),(700,420,WATER),(-700,420,WATER)],[(0,1,2,3)],m)
    for k,(yy,hh,col) in enumerate([(330,34,'#27414a'),(400,75,'#3d5c70'),(560,150,'#6d88a0')]):
        m,n,out=newmat('fell%d'%k); FELL.append((n('ShaderNodeEmission',Color=hexc(col),Strength=.0),n)); e=FELL[-1][0]
        b=n('ShaderNodeBsdfPrincipled',Base_Color=hexc(col),Roughness=1.0); n.set(out.inputs[0],n('ShaderNodeAddShader',i0=b,i1=e))
        xs=np.linspace(-900,900,361); prof=np.array([hh*(.45+.55*noise.noise(Vector((x*.0045,k*7.3,0)))+.16*noise.noise(Vector((x*.022,k*3,1)))+(.05*abs(noise.noise(Vector((x*.25,k,2)))) if k<1 else 0)) for x in xs]).clip(3)
        V=np.r_[np.c_[xs,xs*0+yy-60,xs*0-6],np.c_[xs,xs*0+yy-20,prof*.55],np.c_[xs,xs*0+yy,prof]]; a=np.arange(360); F=np.r_[np.c_[a,a+1,a+362,a+361],np.c_[a+361,a+362,a+723,a+722]]; npmesh('fell',V,F,m)
FELL=[]
def leafmat(name,c0,c1,c2,sway=.1,normal='up'):
    m,n,out=newmat(name); g=n('ShaderNodeNewGeometry'); at=n('ShaderNodeAttribute',{'attribute_name':'hgt'}); rd=n('ShaderNodeAttribute',{'attribute_name':'rnd'}); T=n.time()
    c=n.ramp(n.math('ADD',n.math('MULTIPLY',at.outputs['Fac'],.7),n.math('MULTIPLY',rd.outputs['Fac'],.3)),[(0,hexc(c0)),(.5,hexc(c1)),(1,hexc(c2))])
    big=n('ShaderNodeTexNoise',Vector=g.outputs['Position'],Scale=.22); c=n.mix(n.math('MULTIPLY',big.outputs[0],.45),c,hexc(c0))
    if normal=='up': gn=n('ShaderNodeCombineXYZ',X=0.0,Y=-.15,Z=1.0); GN.append(gn); nv=n('ShaderNodeVectorMath',{'operation':'NORMALIZE'},i0=gn.outputs[0]).outputs[0]
    else:
        oc=n('ShaderNodeTexCoord'); nv=n('ShaderNodeVectorMath',{'operation':'SUBTRACT'},i0=oc.outputs['Object'],i1=normal).outputs[0]; nv=n('ShaderNodeVectorMath',{'operation':'NORMALIZE'},i0=nv).outputs[0]
        nv=n('ShaderNodeVectorTransform',{'vector_type':'NORMAL','convert_from':'OBJECT','convert_to':'WORLD'},Vector=nv).outputs[0]
    b=n('ShaderNodeBsdfDiffuse',Color=c,Normal=nv); tr=n('ShaderNodeBsdfTranslucent',Color=c,Normal=nv); n.set(out.inputs[0],n('ShaderNodeMixShader',Fac=.25,i1=b,i2=tr))
    off=n('ShaderNodeVectorMath',{'operation':'ADD'},i0=g.outputs['Position'],i1=n('ShaderNodeCombineXYZ',X=n.math('MULTIPLY',T,-3.0),Y=n.math('MULTIPLY',T,.8),Z=0.0).outputs[0]); w=n('ShaderNodeTexNoise',Vector=off.outputs[0],Scale=.35,Detail=3.0)
    k=n.math('MULTIPLY',n.math('SUBTRACT',w.outputs[0],.4),n.math('MULTIPLY',n.math('POWER',at.outputs['Fac'],1.6),sway*5))
    dv=n('ShaderNodeCombineXYZ',X=k,Y=n.math('MULTIPLY',k,.35),Z=n.math('MULTIPLY',k,-.3)); n.set(out.inputs['Displacement'],dv); m.displacement_method='DISPLACEMENT'; return m
def grass(cx,cy,r0=16,n0=100000,r1=55,n1=70000,tall=1.,avoid=None):
    M=leafmat('grass','#1f3a14','#5f8a2b','#c2c763',.16); M2=[leafmat('fl%d'%i,'#3c6a24','#5f8a2b',c,.16) for i,c in enumerate(['#ffffff','#e8b0dd','#f7d648'])]
    def patch(nm,n,a,b,hh,ww,m):
        rr=np.sqrt(NR.uniform(a*a,b*b,n)); th=NR.uniform(0,2*pi,n); x=cx+rr*np.cos(th); y=cy+rr*np.sin(th); z=H(x,y); ok=z>WATER+.25
        if avoid: ok&=~avoid(x,y)
        x,y,z=x[ok],y[ok],z[ok]; n=len(x); h=hh*NR.uniform(.5,1.25,n)*(.75+.5*np.sin(x*.7)*np.sin(y*.6)); a=NR.uniform(0,2*pi,n); dx,dy=np.cos(a),np.sin(a); be=NR.uniform(.1,.55,n)*h; ba=NR.uniform(0,2*pi,n); bx,by=np.cos(ba)*be,np.sin(ba)*be; w=ww*NR.uniform(.6,1.3,n)
        P=[]; hg=[]
        for u,k in((0,1),(.5,.8),(1,.06)):
            for sg in(-1,1): P.append(np.c_[x+dx*w*k*sg+bx*u*u,y+dy*w*k*sg+by*u*u,z-.03+h*u]); hg.append(np.full(n,u))
        V=np.stack(P,1).reshape(-1,3); i=np.arange(n)*6; F=np.concatenate([np.c_[i,i+1,i+3,i+2],np.c_[i+2,i+3,i+5,i+4]]); rnd=np.repeat(NR.random(n),6); npmesh(nm,V,F,m,{'hgt':np.stack(hg,1).ravel(),'rnd':rnd}); return x,y,z
    patch('grassA',n0,0,r0,.27*tall,.006,M); patch('grassB',n1,r0*.9,r1,.38*tall,.022,M)
    for i,m in enumerate(M2):   # flowers: discs of petals on stems
        n=260; rr=np.sqrt(NR.uniform(1,22**2,n)); th=NR.uniform(0,2*pi,n); V=[];F=[];hg=[]
        for a,b in zip(rr,th):
            x=cx+a*cos(b); y=cy+a*sin(b); 
            if avoid and bool(avoid(np.array([x]),np.array([y]))[0]): continue
            z=h1(x,y); 
            if z<WATER+.3: continue
            hh=R.uniform(.2,.42)*tall; k=len(V); s=R.uniform(.03,.05); V.append((x,y,z+hh)); hg.append(1)
            for q in range(10): e=s*(1 if q%2 else .55); V.append((x+e*cos(q*pi/5),y+e*sin(q*pi/5),z+hh+(.008 if q%2 else 0))); hg.append(1)
            F+=[(k,k+1+q,k+1+(q+1)%10) for q in range(10)]
        if V: npmesh('flower',np.array(V),np.array(F),m,{'hgt':np.array(hg,float),'rnd':np.ones(len(V))})
def spruce(seed,hh=9):
    rr=random.Random(seed); V=[];F=[];hg=[];rn=[]
    z=hh*.1
    while z<hh:
        u=(z-hh*.1)/(hh*.9); L=(1-u)**.85*hh*.23+.12; nb=int(9+8*(1-u)); a0=rr.random()*7
        for b in range(nb):
            a=a0+2*pi*b/nb+rr.uniform(-.2,.2); l=L*rr.uniform(.75,1.15); dr=rr.uniform(.2,.42)*l; ca,sa=cos(a),sin(a); q=rr.random(); jz=rr.uniform(-.03,.03)*hh
            for s in range(7):
                p=(s+.5)/7; r0=l*p; zz=z+jz-dr*p*p+.05*l*p; w=l*.30*(1.05-p)+.05
                for sd in(-1,1):
                    k=len(V); V+=[(ca*r0,sa*r0,zz),(ca*(r0+l*.13),sa*(r0+l*.13),zz-.01),(ca*(r0+l*.16)-sa*w*sd,sa*(r0+l*.16)+ca*w*sd,zz-.12*l-rr.random()*.06)]; F.append((k,k+1,k+2)); hg+=[p*.6,p*.7,min(1,p*.6+.4)]; rn+=[q]*3
        z+=hh*.019*(1.25-u*.6)
    m=TM.get('sp') or TM.setdefault('sp',leafmat('spruce','#0c211a','#1f4632','#5d8458',.03,(0,0,1.0)))
    o=npmesh('spruce',np.array(V),np.array(F),m,{'hgt':np.array(hg),'rnd':np.array(rn)},False); bark=TM.get('bk') or TM.setdefault('bk',mat('bark','#4a382b',.95,.3,5,bump=.7))
    t=tube('trunk',[(0,0,-.3),(0,0,hh*.5),(0,0,hh*.97)],[hh*.018,hh*.011,.01],bark); return [o,t]
def birch(seed,hh=8):
    rr=random.Random(seed); m,n,out=TM.get('bi') or (None,)*3
    if not m:
        m,n,out=newmat('birchbark'); tc=n('ShaderNodeTexCoord'); mp=n('ShaderNodeMapping',Vector=tc.outputs['Object'],Scale=(3.,3.,14.)); nz=n('ShaderNodeTexNoise',Vector=mp,Scale=1.0,Detail=4.0); n.set(out.inputs[0],CEL(n,n.ramp(nz.outputs[0],[(.36,hexc('#4a4240')),(.43,hexc('#f4eee0'))]))); TM['bi']=(m,n,out)
    bx=rr.uniform(-.5,.5); tr=tube('btrunk',[(0,0,-.3),(bx*.4,0,hh*.35),(bx,.1,hh*.7),(bx*1.2,.1,hh)],[.13,.1,.06,.02],m); V=[];F=[];hg=[];rn=[]
    for c in range(26):
        a=rr.uniform(0,2*pi); zz=rr.uniform(.38,1.02)*hh; rad=rr.uniform(.2,1)*hh*.25*(1.2-abs(zz/hh-.6)*1.6); C=Vector((bx+cos(a)*rad,sin(a)*rad,zz)); cr=rr.uniform(.6,1.05)*hh*.11
        for l in range(230):
            d=Vector((rr.gauss(0,1),rr.gauss(0,1),rr.gauss(0,.75))).normalized()*cr*rr.uniform(.55,1.05); p=C+d; e=Vector((rr.gauss(0,1),rr.gauss(0,1),rr.gauss(0,1))).normalized()*.075; f=e.orthogonal().normalized()*.055; k=len(V); V+=[p-e,p+f,p+e,p-f]; F.append((k,k+1,k+2,k+3)); u=.5+.5*d.z/cr; hg+=[u]*4; rn+=[rr.random()]*4
    lm=TM.get('bl') or TM.setdefault('bl',leafmat('birchleaf','#28491a','#6d9a35','#d4d66c',.03,(0,0,hh*.55)))
    return [npmesh('bleaf',np.array(V),np.array(F),lm,{'hgt':np.array(hg),'rnd':np.array(rn)},False),tr]
TM={}
def forest(pts,kinds):
    for x,y,s,k in pts:
        for o in kinds[k]:
            c=link(D.objects.new(o.name,o.data)); c.location=(x,y,h1(x,y)-.1); c.rotation_euler=(R.uniform(-.03,.03),R.uniform(-.03,.03),R.uniform(0,6.28)); c.scale=(s,s,s*R.uniform(.9,1.15))
def treekinds():
    K=[spruce(1,9),spruce(2,11),spruce(3,8),birch(4),birch(5,7)]
    for k in K:
        for o in k: o.location=(0,0,-500)
    return K
def rock(x,y,z,s,seed=0,parent=None):
    m=TM.get('rk') or TM.setdefault('rk',mat('rock','#6f716c',.9,.3,2.2,bump=.9)); o=ball('rock',(x,y,z),s,m,parent,seg=40)
    for v in o.data.vertices: v.co*=1+.32*noise.noise(v.co*1.6+Vector((seed*3.1,0,0)))+.09*noise.noise(v.co*5)
    return o
def cottage(x,y,head):
    r=empty('cot'); r.location=(x,y,h1(x,y)); r.rotation_euler=(0,0,head); red=mat('falun','#8c2f20',.9,.18,3,bump=.3); wh=mat('trim','#efe9dc',.7,.05); roof=mat('roof','#3a3532',.9,.25,4,bump=.6); stone=mat('stone','#77736b',.95,.3,5,bump=.8)
    box('found',(0,0,.1),(6.4,4.9,.6),stone,r); box('house',(0,0,1.7),(6,4.5,2.8),red,r)
    for i in range(41): box('plk',(-3+i*.15,-2.265,1.7),(.03,.03,2.8),red,r,bev=0)
    gv=[(-3,-2.25,3.1),(-3,2.25,3.1),(-3,0,5),(3,-2.25,3.1),(3,2.25,3.1),(3,0,5)]; mesh('gable',gv,[(0,1,2),(3,5,4)],red,r,False)
    for sg in(-1,1): box('roof',(0,sg*1.33,4.05),(6.9,3.5,.14),roof,r,(sg*-.70,0,0))
    box('chim',(1.4,.5,5.1),(.6,.6,1.4),stone,r)
    for sx in(-1,1):
        for sy in(-1,1): box('corner',(sx*3,sy*2.25,1.7),(.16,.16,2.8),wh,r)
    global WIN; WIN=mat('win','#5f7f8c',.3,.0,2,emit=3,ecol='#ffb84a'); 
    for wx in(-1.9,1.9):
        box('winp',(wx,-2.27,1.95),(1,.05,1.05),WIN,r); 
        for q in((0,.56,1.24,.1),(0,-.56,1.24,.1),(0,0,1,.05)): box('wt',(wx+q[0],-2.31,1.95+q[1]),(q[2],.07,q[3]),wh,r)
        for q in(-.56,0,.56): box('wt',(wx+q,-2.31,1.95),(.1 if q else .05,.07,1.2),wh,r)
    box('door',(0,-2.27,1.35),(1.0,.06,2.05),mat('door','#2f5f66',.6,.1),r); box('dt',(0,-2.29,2.45),(1.25,.08,.12),wh,r)
    for q in(-.58,.58): box('dt',(q,-2.29,1.4),(.12,.08,2.1),wh,r)
    wood=mat('wood','#8a6d4c',.85,.25,4,bump=.5); box('porch',(0,-3.1,.3),(3,1.7,.14),wood,r); box('step',(0,-4.1,.12),(1.4,.4,.16),wood,r)
    for q in(-1.4,1.4): box('post',(q,-3.85,1.45),(.12,.12,2.3),wh,r)
    box('proof',(0,-3.15,2.75),(3.4,2.1,.1),roof,r,(.16,0,0)); l=D.lights.new('porchl','POINT'); l.color=(1,.62,.28); l.energy=60; l.shadow_soft_size=.15; lo=link(D.objects.new('porchl',l),r); lo.location=(.95,-3,2.35); ball('lamp',(.95,-3,2.35),.07,glow('lampg','#ffc070',12),r); return r,l
def cloud(x,y,z,s,seed,m):
    rr=random.Random(seed); P=[]
    for i in range(22):
        u=rr.uniform(-1,1); hh=(1-abs(u))**.8; P.append(((u*1.7,rr.uniform(-.35,.35),rr.random()*hh*.95),(rr.uniform(.22,.5)*(.5+hh*.6),)*3))
    P.append(((0,0,-.05),(1.6,.5,.22))); o=blob('cloud',P,m,None,.045,smooth=2)
    for v in o.data.vertices:
        d=noise.noise(v.co*4+Vector((seed,0,0)))*.06+noise.noise(v.co*9)*.025; v.co+=v.normal*d
    o.location=(x,y,z); o.scale=(s,s*.8,s); return o
# ---------------------------------------------------------------- sky and light
SKY={}
GN=[]
def world():
    w=D.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; t=w.node_tree; t.nodes.clear(); n=N(t); out=n('ShaderNodeOutputWorld'); tc=n('ShaderNodeTexCoord'); sx=n('ShaderNodeSeparateXYZ',Vector=tc.outputs['Generated']); z=sx.outputs[2]
    r=t.nodes.new('ShaderNodeValToRGB'); n.set(r.inputs[0],n.math('ADD',n.math('MULTIPLY',z,.8),.1)); 
    while len(r.color_ramp.elements)<4: r.color_ramp.elements.new(.5)
    SKY['ramp']=r; st=n('ShaderNodeTexVoronoi',{'feature':'F1'},Vector=tc.outputs['Generated'],Scale=170.0); s=n.math('LESS_THAN',st.outputs[0],.075); cs=n('ShaderNodeSeparateColor',Color=st.outputs['Color']); s=n.math('MULTIPLY',s,n.math('POWER',cs.outputs[0],5.0)); sv=n('ShaderNodeValue'); SKY['stars']=sv; s=n.math('MULTIPLY',s,sv.outputs[0]); s=n.math('MULTIPLY',s,n.math('GREATER_THAN',z,.02))
    mw=n('ShaderNodeTexNoise',Vector=n('ShaderNodeMapping',Vector=tc.outputs['Generated'],Rotation=(.4,.7,0),Scale=(1.,5.,1.)),Scale=2.2,Detail=7.0); mk=n.math('MULTIPLY',n.math('POWER',mw.outputs[0],5.0),n.math('MULTIPLY',sv.outputs[0],.14))
    c=n.mix(1.0,r.outputs[0],n('ShaderNodeCombineColor',Red=n.math('ADD',s,n.math('MULTIPLY',mk,.5)),Green=n.math('ADD',s,n.math('MULTIPLY',mk,.6)),Blue=n.math('ADD',s,mk)).outputs[0],'ADD')
    b=n('ShaderNodeBackground',Color=c,Strength=1.0); SKY['bg']=b; bk=n('ShaderNodeBackground',Color=(0,0,0,1),Strength=0.0); n.set(out.inputs[0],n('ShaderNodeMixShader',Fac=n('ShaderNodeLightPath').outputs['Is Camera Ray'],i1=bk,i2=b))
    l=D.lights.new('sun','SUN'); SKY['sun']=l; SKY['suno']=link(D.objects.new('sun',l)); l=D.lights.new('fill','SUN'); l.use_shadow=False; SKY['fill']=l; SKY['fillo']=link(D.objects.new('fill',l))
PAL={ # ramp stops, stars, sun(col,energy,elev,azim), fill, bg strength, window
'dusk':dict(r=[(.0,'#f7a35c'),(.16,'#f9bf86'),(.36,'#c79bb5'),(.8,'#3f6fa8')],st=0,sun=((1,.6,.3),6.5,17,-68),fill=((.62,.66,1),1.3),bg=.95,win=2,cl=('#ffd9b0','#a9718c',.25)),
'night':dict(r=[(.0,'#1d4a5e'),(.16,'#173a5c'),(.4,'#0f2147'),(.85,'#070d26')],st=9,sun=((.5,.72,1),2.4,38,70),fill=((.2,.45,.75),.6),bg=.8,win=6,cl=('#4d6c93','#16284a',.05)),
'dawn':dict(r=[(.0,'#ffd7a0'),(.16,'#ffc9a6'),(.36,'#bcd6e6'),(.8,'#4f95cf')],st=0,sun=((1,.8,.55),6,24,62),fill=((.65,.78,1),1.4),bg=1.1,win=.4,cl=('#fff6ea','#b9b0cc',.3)),
'space':dict(r=[(.0,'#123048'),(.16,'#14264d'),(.4,'#0b1538'),(.85,'#04081c')],st=16,sun=((.55,.75,1),2.4,35,140),fill=((.2,.6,.6),.5),bg=.8,win=5,cl=('#7f9fc4','#1b3058',.08))}
CL=[]
def cloudmat():
    m,n,out=newmat('cloud'); b=n('ShaderNodeBsdfDiffuse'); e=n('ShaderNodeEmission'); n.set(out.inputs[0],n('ShaderNodeAddShader',i0=b,i1=e)); CL[:]=[b,e]; return m
def palette(p,q=None,f=0):
    A=PAL[p]; B=PAL[q or p]; L=lambda a,b:a+(b-a)*f; LC=lambda a,b:tuple(L(x,y) for x,y in zip(a,b))
    for el,a,b in zip(SKY['ramp'].color_ramp.elements,A['r'],B['r']): el.position=L(a[0],b[0]); el.color=LC(hexc(a[1]),hexc(b[1]))
    SKY['stars'].outputs[0].default_value=L(A['st'],B['st']); SKY['bg'].inputs[1].default_value=L(A['bg'],B['bg'])
    for k in('sun','fill'):
        SKY[k].color=LC(A[k][0],B[k][0]); SKY[k].energy=L(A[k][1],B[k][1])
    el,az=L(A['sun'][2],B['sun'][2]),L(A['sun'][3],B['sun'][3]); SKY['sun'].angle=.03; e_,a_=radians(el),radians(az); sd=Vector((sin(a_)*cos(e_),cos(a_)*cos(e_),sin(e_))); SKY['suno'].rotation_euler=sd.to_track_quat('Z','Y').to_euler()
    for g in GN: g.inputs[0].default_value=sd.x*.9; g.inputs[1].default_value=sd.y*.9-.1; g.inputs[2].default_value=.8; SKY['fillo'].rotation_euler=(.5,.3,0)
    if CL: CL[0].inputs[0].default_value=LC(hexc(A['cl'][0]),hexc(B['cl'][0])); CL[1].inputs[0].default_value=LC(hexc(A['cl'][1]),hexc(B['cl'][1])); CL[1].inputs[1].default_value=L(A['cl'][2],B['cl'][2])*2
    if 'WIN' in globals(): setemit(WIN,L(A['win'],B['win']))
    for (e,_),k in zip(FELL,(.02,.06,.12)):
        hz=LC(hexc(A['r'][1][1]),hexc(B['r'][1][1])); e.inputs[0].default_value=hz; e.inputs[1].default_value=k*2.6
def aurora():
    m,n,out=newmat('aurora'); T=n.time(); uv=n('ShaderNodeAttribute',{'attribute_name':'u'}); vv=n('ShaderNodeAttribute',{'attribute_name':'v'}); v=vv.outputs['Fac']
    cv=n('ShaderNodeCombineXYZ',X=n.math('MULTIPLY',uv.outputs['Fac'],60.0),Y=n.math('MULTIPLY',T,.35),Z=n.math('MULTIPLY',v,.5)); nz=n('ShaderNodeTexNoise',Vector=cv,Scale=1.0,Detail=5.0); lo=n('ShaderNodeTexNoise',Vector=cv,Scale=.12)
    k=n.math('MULTIPLY',n.math('POWER',nz.outputs[0],2.2),n.math('SMOOTH_MIN',n.math('MULTIPLY',v,9.0),n.math('POWER',n.math('SUBTRACT',1.0,v),2.2),.1)); k=n.math('MULTIPLY',k,n.math('MULTIPLY',lo.outputs[0],1.5)); fe=n('ShaderNodeAttribute',{'attribute_name':'fe'}); k=n.math('MULTIPLY',k,fe.outputs['Fac']); s=n('ShaderNodeValue'); s.outputs[0].default_value=0; SKY['aur']=s
    c=n.ramp(v,[(0,(.1,1,.45,1)),(.35,(.05,.85,.75,1)),(.7,(.35,.25,1,1)),(1,(.9,.2,.7,1))]); e=n('ShaderNodeEmission',Color=c,Strength=n.math('MULTIPLY',k,s.outputs[0])); n.set(out.inputs[0],n('ShaderNodeAddShader',i0=e,i1=n('ShaderNodeBsdfTransparent'))); m.surface_render_method='BLENDED'
    for q in range(3):
        nn=160; u=np.linspace(0,1,nn); x=(u-.5)*1500; y=330+q*110+70*np.sin(u*9+q*2)+30*np.sin(u*23+q); V=np.r_[np.c_[x,y,u*0+75+q*20],np.c_[x+30,y+20,u*0+310+q*30]]; a=np.arange(nn-1); npmesh('aur',V,np.c_[a,a+1,a+nn+1,a+nn],m,{'u':np.tile(u,2)+q,'v':np.repeat([0.,1.],nn),'fe':np.tile(np.clip(np.minimum(u,1-u)/.18,0,1)**1.5,2)}).visible_shadow=False
class Ship:
    def __init__(s,sc=1.):
        s.root=empty('ship'); s.root.scale=(sc,)*3; s.ring=empty('sring',s.root); hull=mat('hull','#a08464',.38,.4,.6,metal=.75,bump=.5); br=mat('brass','#eab04e',.25,.25,1.2,metal=.95); s.lamp=glow('slamp','#ffb35a',14); s.core=glow('score','#8dfff0',18)
        lathe('hull',[(3.2,-2.4),(4,-2.6),(6,-2.1),(9.5,-1.2),(13,-.35),(14,0),(13.2,.35),(9.5,1.2),(6.5,2.1),(5.2,2.7),(5,3.1)],hull,s.root,96); lathe('rim',[(13.7,-.3),(14.5,-.12),(14.5,.12),(13.7,.3)],br,s.root,96); lathe('rim2',[(5.8,-2.2),(6.1,-2.5),(6.5,-2.2)],br,s.root,96)
        lathe('dome',[(5.1,3),(4.8,4.4),(3.6,5.7),(1.8,6.5),(0,6.8)],mat('dome','#2a6f73',.08,.2,1,metal=.3,emit=.8,ecol='#58e6d0'),s.root,48); lathe('spire',[(.5,6.6),(.2,8),(.05,10.5),(0,10.6)],br,s.root,16)
        for i in range(12): tube('rib',[(5.15*cos(i*pi/6),5.15*sin(i*pi/6),3),(4.85*cos(i*pi/6),4.85*sin(i*pi/6),4.4),(3.65*cos(i*pi/6),3.65*sin(i*pi/6),5.75),(0,0,6.85)],[.12,.11,.09,.05],br,s.root)
        for i in range(24):
            a=i*pi/12; ball('sl',(11.2*cos(a),11.2*sin(a),-.98),(.34,.34,.22),s.lamp,s.ring,seg=12); tube('panel',[(6.6*cos(a+.13),6.6*sin(a+.13),-1.98),(12.8*cos(a+.13),12.8*sin(a+.13),-.44)],[.07,.05],br,s.ring,6)
            if i%2==0: ball('sl2',(8*cos(a),8*sin(a),1.72),(.25,.25,.2),s.lamp,s.ring,seg=12)
        rr=random.Random(3)
        for i in range(22):  # hanging roots, an old ship that has grown things
            a=rr.uniform(0,6.28); q=rr.uniform(4.2,9); z=-2.4+(q-4)*.2; l=rr.uniform(.8,2.6); tube('root',[(q*cos(a),q*sin(a),z),(q*cos(a)+.2,q*sin(a),z-l*.5),(q*cos(a)+rr.uniform(-.4,.4),q*sin(a)+.2,z-l)],[.1,.06,.01],hull,s.root,6)
        lathe('iris',[(0,-2.3),(3.2,-2.38)],s.core,s.root,48); s.light=D.lights.new('spot','SPOT'); s.light.color=(.55,1,.92); s.light.spot_size=.42; s.light.spot_blend=.6; s.light.shadow_soft_size=.5; lo=link(D.objects.new('spot',s.light),s.root); lo.location=(0,0,-2.8)
        m,n,out=newmat('beam'); T=n.time(); at=n('ShaderNodeAttribute',{'attribute_name':'v'}); lw=n('ShaderNodeLayerWeight',Blend=.35); f=n.math('POWER',n.math('SUBTRACT',1.0,lw.outputs['Facing']),1.6); tc=n('ShaderNodeTexCoord'); 
        w=n('ShaderNodeTexWave',{'bands_direction':'Z'},Vector=tc.outputs['Object'],Scale=.35,Distortion=2.0,Phase_Offset=n.math('MULTIPLY',T,-7.0)); k=n.math('MULTIPLY',f,n.math('MULTIPLY_ADD',w.outputs['Fac'],.13,.5)); k=n.math('MULTIPLY',k,n.math('MULTIPLY_ADD',at.outputs['Fac'],.8,.35)); v=n('ShaderNodeValue'); s.bv=v; n.set(out.inputs[0],n('ShaderNodeAddShader',i0=n('ShaderNodeEmission',Color=(.35,1,.88,1),Strength=n.math('MULTIPLY',k,v.outputs[0])),i1=n('ShaderNodeBsdfTransparent'))); m.surface_render_method='BLENDED'; m.use_backface_culling=True
        nn=64; a=np.arange(nn)*2*pi/nn; V=np.r_[np.c_[2.6*np.cos(a),2.6*np.sin(a),a*0-2.4],np.c_[np.cos(a),np.sin(a),a*0-1]]; i=np.arange(nn); s.beam=npmesh('beam',V,np.c_[(i+1)%nn,(i+1)%nn+nn,i+nn,i],m,{'v':np.repeat([1.,0.],nn)}); s.beam.parent=s.root; s.beam.visible_shadow=False
    def set(s,x,y,z,t,beam=0,length=20,r1=4,tilt=(0,0)):
        s.root.location=(x,y,z); s.root.rotation_euler=(tilt[0]+.02*sin(t*1.1),tilt[1]+.02*cos(t*.9),0); s.ring.rotation_euler=(0,0,t*.5); s.bv.outputs[0].default_value=beam*1.5; s.light.energy=beam*60000*s.root.scale.x**2; s.light.spot_size=2*math.atan2(r1*1.1,length); setglow(s.lamp,10+5*sin(t*5)); s.beam.hide_render=beam<.01
        me=s.beam.data; a=np.arange(64)*2*pi/64; co=np.r_[np.c_[2.6*np.cos(a),2.6*np.sin(a),a*0-2.4],np.c_[r1*np.cos(a),r1*np.sin(a),a*0-length]].astype('f'); me.vertices.foreach_set('co',co.ravel()); me.update()
class Motes:
    """glowing dust; pos callback each frame"""
    def __init__(s,n,size,col,st=8,star=False):
        s.n=n; m=glow('mote',col,st); s.m=m; s.rnd=NR.random((n,4)); q=np.array([(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)])*size; s.q=q; F=np.array([(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)]); s.o=npmesh('motes',np.zeros((n*6,3)),(F[None]+np.arange(n)[:,None,None]*6).reshape(-1,3),m); s.o.visible_shadow=False
    def put(s,P,sc=None): 
        k=(np.ones(s.n) if sc is None else sc)[:,None,None]; s.o.data.vertices.foreach_set('co',(P[:,None]+s.q[None]*k).astype('f').ravel()); s.o.data.update()
# ---------------------------------------------------------------- camera / render
def camera():
    c=D.cameras.new('cam'); o=link(D.objects.new('cam',c)); bpy.context.scene.camera=o; c.clip_end=3000; c.clip_start=.03; c.dof.use_dof=True; c.sensor_width=36; return o
def look(loc,tgt,lens=35,f=4,focus=None,roll=0):
    o=bpy.context.scene.camera; loc=Vector(loc); d=Vector(tgt)-loc; o.location=loc; q=d.to_track_quat('-Z','Y'); o.rotation_euler=(q@Euler((0,0,roll)).to_quaternion()).to_euler(); o.data.lens=lens; o.data.dof.focus_distance=focus or d.length; o.data.dof.aperture_fstop=f
def setup(samples=24,pct=100):
    s=bpy.context.scene; s.render.engine='BLENDER_EEVEE'; s.render.resolution_x=1920; s.render.resolution_y=804; s.render.resolution_percentage=pct; e=s.eevee; e.taa_render_samples=samples; e.use_raytracing=False; e.use_shadows=True; e.shadow_ray_count=1; e.shadow_step_count=4; e.shadow_resolution_scale=.6
    s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'; s.render.image_settings.file_format='JPEG'; s.render.image_settings.quality=95; s.render.use_persistent_data=True; s.render.film_transparent=False; s.render.hair_type='STRAND'
