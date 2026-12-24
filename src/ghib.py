"""Hand-drawn look: cel shader, ink lines, faces drawn per frame, gouache backgrounds."""
import lib; from lib import *
from mathutils.bvhtree import BVHTree
OUT=[]; ST={}; ARTG={}; QUIET=[0]
def srgb(h): return hexc(h)
def tintgroup():
    g=D.node_groups.new('CelTint','ShaderNodeTree')
    for nm in('Lit','Shade'): g.interface.new_socket(nm,in_out='OUTPUT',socket_type='NodeSocketColor')
    o=g.nodes.new('NodeGroupOutput'); a=g.nodes.new('ShaderNodeRGB'); b=g.nodes.new('ShaderNodeRGB'); g.links.new(a.outputs[0],o.inputs[0]); g.links.new(b.outputs[0],o.inputs[1]); ST['lit'],ST['shd'],ST['g']=a,b,g
def tint(lit,shd): ST['lit'].outputs[0].default_value=hexc(lit) if isinstance(lit,str) else lit; ST['shd'].outputs[0].default_value=hexc(shd) if isinstance(shd,str) else shd
def light(n,normal=None,thr=.3,soft=.02,wob=None):
    """-> (step 0..1, light hue)"""
    b=n('ShaderNodeBsdfDiffuse',Color=(1,1,1,1)); 
    if normal: n.set(b.inputs['Normal'],normal)
    s=n('ShaderNodeShaderToRGB',Shader=b); c=n('ShaderNodeSeparateColor',Color=s.outputs[0]); m=n.math('MAXIMUM',n.math('MAXIMUM',c.outputs[0],c.outputs[1]),c.outputs[2]); mm=n.math('MAXIMUM',m,.001)
    hue=n('ShaderNodeCombineColor',Red=n.math('DIVIDE',c.outputs[0],mm),Green=n.math('DIVIDE',c.outputs[1],mm),Blue=n.math('DIVIDE',c.outputs[2],mm)).outputs[0]
    v=n.math('ADD',m,wob) if wob else m
    st=n.t.nodes.new('ShaderNodeMapRange'); n.set(st.inputs[0],v); st.inputs[1].default_value=thr-soft; st.inputs[2].default_value=thr+soft; return st.outputs[0],hue
def cel(n,base,normal=None,thr=.3,soft=.02,wob=None):
    st,hue=light(n,normal,thr,soft,wob); g=n.t.nodes.new('ShaderNodeGroup'); g.node_tree=ST['g']; lit=n.mix(1.0,g.outputs[0],n.mix(.33,(1,1,1,1),hue),'MULTIPLY'); return n.mix(1.0,base,n.mix(st,g.outputs[1],lit),'MULTIPLY')
def aov(n,v):
    a=n.t.nodes.new('ShaderNodeOutputAOV'); a.aov_name='cel'; a.inputs['Value'].default_value=v
def mat(name,col,rough=.7,var=.12,scale=6,metal=0,emit=0,ecol=None,sss=0,coat=0,bump=0):
    m,n,out=newmat(name); c=hexc(col) if isinstance(col,str) else col; paint=var>=.15 and not name.startswith(('aino','ukki','cap'))
    if paint:
        tc=n('ShaderNodeTexCoord'); nz=n('ShaderNodeTexNoise',Vector=tc.outputs['Object'],Scale=scale*.8,Detail=3.0,Distortion=.6); d=tuple(x*(1-var*1.5) for x in c[:3]); l=tuple(min(1,x*(1+var*1.4)+.01) for x in c[:3]); base=n.ramp(nz.outputs[0],[(.38,d),(.5,c),(.62,l)]); wob=n.math('MULTIPLY',n.math('SUBTRACT',nz.outputs[0],.5),.5)
    else: rg=n('ShaderNodeRGB'); rg.outputs[0].default_value=c; base=rg.outputs[0]; wob=None
    fin=cel(n,base,wob=wob,soft=.05 if paint else .015)
    if metal>.5:
        lw=n('ShaderNodeLayerWeight',Blend=.35); fin=n.mix(n.math('MULTIPLY',n.math('GREATER_THAN',lw.outputs['Facing'],.72),.45),fin,n.mix(1.0,fin,(1.9,1.8,1.5,1),'MULTIPLY'))
    e=n('ShaderNodeEmission',Color=fin); x=n('ShaderNodeEmission',Color=hexc(ecol) if ecol else c,Strength=emit); n.set(out.inputs[0],n('ShaderNodeAddShader',i0=e,i1=x)); m['b']=x.name; aov(n,0 if paint else 1); return m
def setemit(m,v): m.node_tree.nodes[m['b']].inputs['Strength'].default_value=min(v,3)
def flat(name,col,k=1):
    """drawn ink / paint: follows the scene's light tint but is never shaded by form"""
    m,n,out=newmat(name); g=n.t.nodes.new('ShaderNodeGroup'); g.node_tree=ST['g']; c=n.mix(1.0,hexc(col),g.outputs[0],'MULTIPLY'); n.set(out.inputs[0],n('ShaderNodeEmission',Color=c)); aov(n,1); return m
def ink(o,w=1.,m=None,col='#3a2620'):
    k='ink'+col
    if k not in ST:
        im=flat(k,col); im.use_backface_culling=True; im.use_backface_culling_shadow=True; ST[k]=im
    o.data.materials.append(ST[k]); s=o.modifiers.new('ink','SOLIDIFY'); s.use_flip_normals=True; s.offset=1; s.use_rim=False; s.material_offset=len(o.data.materials)-1; s.thickness=.005; OUT.append((o,s,w)); return o
def inkwidth(cam,px=1.5):
    c=cam.location; f=cam.data.lens/36*1920
    for o,s,w in OUT:
        if o.hide_render: continue
        M=o.matrix_world; k=M.to_scale().x or 1; d=max(.3,(M.translation-c).length); s.thickness=min(px*w*d/f/k,.03/k if k<3 else .2)
def outlined(objs,w=1.):
    for o in objs:
        if o.name.startswith(('mask','robe')): k=o.modifiers.new('ss','SUBSURF'); k.levels=k.render_levels=2
    for o in objs:
        if o.type=='MESH' and len(o.data.polygons)>20 and not any(m.type=='SOLIDIFY' for m in o.modifiers) and o.data.materials and not o.data.materials[0].name.startswith(('beam','score','slamp','iglow','iwarm','aeye')): ink(o,w)
import hashlib,os
def cached(key,fn):
    """fn() -> object with final mesh; store verts/faces on disk"""
    f='cache/'+hashlib.md5(repr(key).encode()).hexdigest()+'.npz'
    if os.path.exists(f): z=np.load(f); return z['v'],z['f']
    o=fn(); me=o.data; me.calc_loop_triangles(); v=np.empty(len(me.vertices)*3,'f'); me.vertices.foreach_get('co',v); q=np.array([p.vertices[:] if len(p.vertices)==4 else tuple(p.vertices[:])+(p.vertices[-1],) for p in me.polygons]) if any(len(p.vertices)!=4 for p in list(me.polygons)[:50]) else np.array([p.vertices[:] for p in me.polygons if len(p.vertices)==4])
    D.objects.remove(o); v=v.reshape(-1,3); np.savez('cache/tmp.npz',v=v,f=q); os.replace('cache/tmp.npz',f); return v,q
def sculpt(name,parts,spikes,m,parent=None,vox=.01,smooth=3,loc=(0,0,0),inkw=1.):
    K=repr(([[tuple(round(float(y),5) for y in (x if hasattr(x,'__len__') else (x,))) for x in p] for p in parts],[[tuple(round(float(y),5) for y in (x if hasattr(x,'__len__') else (x,))) for x in p] for p in spikes],vox,smooth))
    v,f=cached(K,lambda:sculpt_(name,parts,spikes,None,None,vox,smooth,(0,0,0),0)); o=npmesh(name,v,f,m); o.parent=parent; o.location=loc
    if inkw: ink(o,inkw)
    return o
def sculpt_(name,parts,spikes,m,parent=None,vox=.01,smooth=3,loc=(0,0,0),inkw=1.):
    """ellipsoids + tapered spikes fused into one skin"""
    tmp=[ball('t',p[0],p[1],None,rot=p[2] if len(p)>2 else (0,0,0),seg=20) for p in parts]
    for sp in spikes:
        a,b,r=Vector(sp[0]),Vector(sp[1]),sp[2]; bend=Vector(sp[3]) if len(sp)>3 else Vector(); fl=sp[4] if len(sp)>4 else 1
        tmp.append(tube('t',[a.lerp(b,u)+bend*sin(u*pi) for u in(0,.25,.5,.75,.92,1)],[r,r*.95,r*.72,r*.42,r*.15,r*.02],None,None,10))
    V,F,k=[],[],0
    for o in tmp:
        M=Matrix.LocRotScale(o.location,o.rotation_euler,o.scale); V+=[M@v.co for v in o.data.vertices]; F+=[tuple(i+k for i in p.vertices) for p in o.data.polygons]; k+=len(o.data.vertices)
    for o in tmp: D.objects.remove(o)
    o=mesh(name,V,F,m); r=o.modifiers.new('r','REMESH'); r.mode='VOXEL'; r.voxel_size=vox; s=o.modifiers.new('s','SMOOTH'); s.iterations=smooth; s.factor=.5
    me=D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data=me
    return o
class Face:
    """2D artwork projected on a head from the front, rebuilt every drawing"""
    def __init__(s,head,parent,grp):
        s.g=ARTG.setdefault(grp,[])
        me=head.data; s.bvh=BVHTree.FromPolygons([v.co.copy() for v in me.vertices],[tuple(p.vertices) for p in me.polygons if p.material_index==0]); s.p=parent; s.L={}; s.m={}
    def P(s,x,z,lift):
        h=s.bvh.ray_cast(Vector((x,-2,z)),Vector((0,1,0)))
        if h[0] is None: h=s.bvh.find_nearest(Vector((x,-.1,z)))
        return h[0]+Vector((0,-1,0))*lift*.6+h[1]*lift*.4
    def layer(s,k,col):
        me=D.meshes.new(k); me.materials.append(s.m.setdefault(col,flat('art'+col,col))); o=link(D.objects.new(k,me),s.p); o.visible_shadow=False; s.L[k]=o; s.g.append(o); return o
    def put(s,k,col,polys,lift):
        if QUIET[0]: return
        o=s.L.get(k) or s.layer(k,col); V,F=[],[]
        for pts in polys:
            c=np.mean(pts,0); n=len(pts); b=len(V); V.append(s.P(c[0],c[1],lift))
            for q in(.5,1): V+=[s.P(c[0]+(x-c[0])*q,c[1]+(z-c[1])*q,lift) for x,z in pts]
            for i in range(n): j=(i+1)%n; F.append((b,b+1+i,b+1+j)); F.append((b+1+i,b+1+n+i,b+1+n+j,b+1+j))
        me=o.data; me.clear_geometry()
        if V: me.from_pydata(V,[],F); me.update()
    @staticmethod
    def oval(cx,cz,w,h,n=22,sq=2.,rot=0):
        r=[]
        for i in range(n):
            a=2*pi*i/n; x=w*abs(cos(a))**(2/sq)*(1 if cos(a)>=0 else -1); z=h*abs(sin(a))**(2/sq)*(1 if sin(a)>=0 else -1); r.append((cx+x*cos(rot)-z*sin(rot),cz+x*sin(rot)+z*cos(rot)))
        return r
    @staticmethod
    def stroke(pts,w):
        """tapered brush stroke through pts"""
        P=np.array(pts,float); u=np.linspace(0,1,len(P)); t=np.linspace(0,1,12); Q=np.c_[np.interp(t,u,P[:,0]),np.interp(t,u,P[:,1])]
        d=np.gradient(Q,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]+1e-9; nn=np.c_[-d[:,1],d[:,0]]; ww=(w*np.sin(np.pi*(t*.86+.07))**.7)[:,None]; A=Q+nn*ww; B=Q-nn*ww
        return [[tuple(A[i]),tuple(A[i+1]),tuple(B[i+1]),tuple(B[i])] for i in range(11)]
class Person(lib.Person):
    def __init__(s,kind):
        k=kind=='aino'; s.k=k; H=dict(r=.165,hz=.965,sh=.755,hip=.4,arm=.15,leg=.18,w=.105) if k else dict(r=.14,hz=1.62,sh=1.36,hip=.82,arm=.3,leg=.39,w=.2); s.H=H; r=H['r']; w=H['w']; z=lambda q:q-H['hip']
        skin=mat(kind+'skin','#fcdcc0' if k else '#eebf9a',var=0); coat=mat(kind+'coat','#f7c331' if k else '#6fa396',var=0); hm=mat(kind+'hair','#5a3424' if k else '#e9e6dc',var=0); red=mat(kind+'boot','#d8412f' if k else '#5a4535',var=0); pant=mat(kind+'pant','#4b6a92' if k else '#6f5f4c',var=0)
        s.root=empty(kind); s.body=empty(kind+'b',s.root,(0,0,H['hip']))
        if k: prof=[(.001,z(.795)),(.05,z(.79)),(.088,z(.765)),(.112,z(.70)),(.135,z(.6)),(.172,z(.47)),(.215,z(.345)),(.212,z(.335)),(.1,z(.42)),(.001,z(.43))]
        else: prof=[(.001,z(1.45)),(.09,z(1.44)),(.165,z(1.385)),(.205,z(1.27)),(.225,z(1.08)),(.235,z(.9)),(.232,z(.76)),(.225,z(.75)),(.1,z(.82)),(.001,z(.83))]
        t=lathe(kind+'torso',prof[::-1],coat,s.body,48,wob=.018); t.scale=(1,.84,1); ink(t)
        ln=flat(kind+'seam','#8a5a22' if k else '#2c4844'); tube('seam',[(.0,-(prof[i][0]*.84+.003),prof[i][1]) for i in(2,3,4,5,6)],[.0022 if k else .003]*5,ln,s.body,6)
        for i in range(3): b=ball('btn',(.028 if k else .035,-((.1+.028*i) if k else .188+.006*i),z((.69-.1*i) if k else (1.24-.15*i))),(.013,.006,.013),mat('btn'+kind,'#b5532a' if k else '#e0c890',var=0),s.body); ink(b,.6)
        if k: # hood and pockets
            sculpt('hood',[((.085*cos(a),.03+.075*sin(a),z(.765)+.012*sin(a)),(.04,.045,.04)) for a in np.linspace(-.3,pi+.3,9)],[],coat,s.body,.012)
        s.neck=empty(kind+'n',s.body,(0,0,z(H['sh']+.03))); s.head=empty(kind+'h',s.neck,(0,0,H['hz']-H['sh']-.03)); ink(tube('nk',[(0,0,-.05),(0,.01,.12)],[.036 if k else .062]*2,skin,s.neck))
        if k: hp=[((0,.03*r,.1*r),(r*.98,r*.98,r*.95)),((0,-r*.2,-r*.32),(r*.82,r*.72,r*.55)),((0,-r*.32,-r*.6),(r*.46,r*.5,r*.33))]+[((x*r*.44,-r*.3,-r*.38),(r*.46,r*.52,r*.36)) for x in(-1,1)]
        else: hp=[((0,.05*r,.12*r),(r*.95,r*1.0,r*1.0)),((0,-r*.2,-r*.42),(r*.78,r*.74,r*.75)),((0,-r*.28,-r*.85),(r*.55,r*.55,r*.38))]
        h=sculpt(kind+'head',hp,[],skin,s.head,.009,8); s.F=Face(h,s.head,kind)
        for x in(-1,1): ink(ball('ear',(x*r*(.97 if k else .93),r*.08,-r*.14),(r*.09,r*.17,r*.22),skin,s.head,(0,0,x*.3)))
        s.arms=[];s.legs=[]
        if k:
            sp=[]
            for q,l in((-.86,.62),(-.6,.44),(-.36,.56),(-.12,.42),(.12,.52),(.36,.4),(.62,.52),(.86,.62)):   # fringe
                sp.append(((q*r*.72,-r*.55,r*.95),(q*r*1.03,-r*(1.05-.5*q*q),r*(.72-l)),r*.27,(q*r*.16,-r*.25,r*.02)))
            for x in(-1,1):
                sp+=[((x*r*.85,-r*.1,r*.35),(x*r*.93,-r*.5,-r*.98),r*.27,(x*r*.2,0,0)),((x*r*.9,r*.25,r*.2),(x*r*1.2,r*.1,-r*1.05),r*.36,(x*r*.12,0,0)),((x*r*.55,r*.7,r*.1),(x*r*.85,r*.75,-r*1.12),r*.4,(0,r*.14,0))]
            sp+=[((0,r*.8,.1*r),(0,r*1.0,-r*1.15),r*.42),((.1*r,.1*r,r*1.0),(.42*r,-.1*r,r*1.42),r*.1,(-.05*r,0,.1*r)),((-.1*r,.2*r,r*1.0),(-.36*r,.45*r,r*1.34),r*.09)]
            s.hair=sculpt('hair',[((0,r*.2,r*.22),(r*1.1,r*1.02,r*1.0)),((0,r*.45,-r*.25),(r*1.0,r*.72,r*.75)),((-r*.9,r*.12,-r*.1),(r*.17,r*.42,r*.6)),((r*.9,r*.12,-r*.1),(r*.17,r*.42,r*.6))],sp,hm,s.head,.0075,2)
            sc=mat('scarf','#e0392b',var=0); s.scarfm=sc; s.scarf=sculpt('scarf',[((.078*cos(a),.07*sin(a),.012*sin(a*3)),(.043,.043,.032)) for a in np.linspace(0,2*pi,13)[:-1]],[],sc,s.neck,.009); s.scarf.location=(0,0,-.010); s.tailr=lib.Ribbon('sctail',.04,.42,sc,s.neck,(.03,.08,.02))
        else:
            sculpt('uhair',[((0,r*.35,-r*.1),(r*1.02,r*.78,r*.7))],[((x*r*.85,r*.1*j,-r*.1),(x*r*1.2,r*(.1+.25*j),-r*(.55+.1*j)),r*.22) for x in(-1,1) for j in(0,1,2)],hm,s.head,.008)
            sculpt('mous',[((0,-r*.98,-r*.4),(r*.2,r*.14,r*.12))],[((x*r*.05,-r*1.0,-r*.38),(x*r*.78,-r*.78,-r*.66),r*.19,(x*r*.05,-r*.12,r*.1)) for x in(-1,1)],hm,s.head,.006,2)
            sculpt('beard',[((0,-r*.45,-r*.95),(r*.55,r*.42,r*.36))]+[((x*r*.66,-r*.2,-r*.55),(r*.24,r*.36,r*.42)) for x in(-1,1)],[((q*r*.5,-r*.55,-r*.95),(q*r*.72,-r*.62,-r*(1.75-.5*abs(q))),r*.24) for q in(-1,-.5,0,.5,1)],hm,s.head,.007,2)
            ink(ball('nose',(0,-r*1.04,-r*.17),(r*.2,r*.21,r*.17),mat('unose','#e8a283',var=0),s.head))
            cap=mat('cap','#7a5a44',var=0); sculpt('cap',[((0,r*.08,r*.72),(r*1.16,r*1.18,r*.36)),((0,-r*.95,r*.55),(r*.72,r*.4,r*.07))],[],cap,s.head,.009)
            s.brow=[sculpt('ubrow',[((0,0,0),(r*.2,r*.07,r*.07))],[((0,0,0),(x*r*.34,r*.06,-r*.07),r*.07)],hm,s.head,.005,2) for x in(-1,1)]
            s.medalm=mat('umedal','#ffd76a',var=0,emit=0,ecol='#5cffc8'); s.medal=star5('umedal',.05,.016,s.medalm,s.body); s.medal.location=(.1,-.215,z(1.2)); s.medal.rotation_euler=(pi/2,0,0); s.medal.scale=(0,0,0)
        s.tear=ball('tear',(0,0,0),(r*.045,r*.035,r*.07),flat('tear','#d9f2ff'),s.head); s.tear.hide_render=True
        for x in(-1,1):
            a=H['arm']; ar=.036 if k else .056; up=empty('ua',s.body,(x*w,0,z(H['sh']-.02))); lo=empty('la',up,(0,0,-a))
            ink(tube('ua',[(0,0,.02),(0,0,-a*.5),(0,0,-a-.01)],[ar*.9,ar*1.02,ar*1.05],coat,up)); ink(ball('elb',(0,0,0),ar*1.05,coat,lo)); ink(ball('shd',(0,0,.004),ar*1.08,coat,up)); ink(tube('la',[(0,0,0),(0,0,-a*.5),(0,0,-a*.9)],[ar*1.05,ar*1.15,ar*1.4],coat,lo))
            f=[((q*ar*.36,-ar*.12,-a-ar*.55),(q*ar*.44,-ar*.22,-a-ar*(1.65-.25*abs(q))),ar*.24) for q in(-1.2,-.4,.4,1.2)]+[((-x*ar*.5,-ar*.2,-a-ar*.1),(-x*ar*1.05,-ar*.5,-a-ar*.95),ar*.25)]
            sculpt('hand',[((0,-ar*.05,-a-ar*.35),(ar*.62,ar*.42,ar*.66))],f,skin,lo,ar*.11,2); s.arms.append((up,lo,x))
            g=H['leg']; lr=.042 if k else .078; ul=empty('ul',s.body,(x*w*.55,0,0)); ll=empty('ll',ul,(0,0,-g))
            ink(tube('ul',[(0,0,.03),(0,0,-g-.01)],[lr*1.15,lr],pant,ul)); ink(ball('kn',(0,0,0),lr,pant,ll)); ink(tube('ll',[(0,0,0),(0,0,-g)],[lr,lr*.9],pant,ll))
            sculpt('boot',[((0,0,-g*.72),(lr*1.25,lr*1.3,g*.36)),((0,-lr*.95,-g*.98),(lr*1.15,lr*1.9,lr*.72))],[],red,ll,.008); s.legs.append((ul,ll))
    def art(s,mouth,blink,brow,gaze,smile):
        F=s.F; r=s.H['r']; O,S=F.oval,F.stroke; W,I,Pu,Hi,Ln,Lash=[],[],[],[],[],[]; e=.0032
        for x in(-1,1):
            if s.k:
                cx,cz=x*r*.40,-r*.13; w,h=r*.165,r*.225; wide=1+.12*max(0,brow-.5)
                if blink or smile>.9: Lash+=S([(cx-w*1.05,cz-r*.03),(cx-w*.4,cz-r*(.1 if smile<.9 else -.06)),(cx+w*.4,cz-r*(.1 if smile<.9 else -.06)),(cx+w*1.05,cz-r*.03)],r*.03)
                else:
                    h*=wide; W.append(O(cx,cz,w,h,sq=2.4)); ix,iz=cx+gaze[0]*r*.05,cz-r*.01+gaze[1]*r*.06; I.append(O(ix,iz,r*.112,r*.172)); Pu.append(O(ix,iz+r*.01,r*.066,r*.112)); Hi+= [O(ix+r*.042,iz+r*.075,r*.036,r*.046,12),O(ix-r*.045,iz-r*.085,r*.02,r*.024,10)]
                    Lash+=S([(cx-w*1.12,cz+h*.42),(cx-w*.75,cz+h*.93),(cx,cz+h*1.12),(cx+w*.75,cz+h*.93),(cx+w*1.12,cz+h*.42)],r*.034); Lash+=S([(cx+x*w*.85,cz+h*.85),(cx+x*w*1.38,cz+h*.78)],r*.02); Ln+=S([(cx-w*.55,cz-h*1.0),(cx,cz-h*1.08),(cx+w*.55,cz-h*1.0)],r*.011)
                b=brow*.5; up=r*(.1*abs(brow)); Lash+=S([(cx-x*r*.17,r*(.24+.14*b)+up),(cx,r*(.30+.03*b)+up),(cx+x*r*.19,r*(.24-.12*b)+up)],r*.02)
            else:
                cx,cz=x*r*.37,r*.07; w,h=r*.12,r*.1
                if blink or smile>.9: Lash+=S([(cx-w,cz-r*.02),(cx,cz+r*.05),(cx+w,cz-r*.02)],r*.022)
                else:
                    W.append(O(cx,cz,w,h)); ix,iz=cx+gaze[0]*r*.03,cz+gaze[1]*r*.04; I.append(O(ix,iz,r*.062,r*.078)); Pu.append(O(ix,iz,r*.035,r*.045)); Hi.append(O(ix+r*.025,iz+r*.03,r*.018,r*.02,10)); Lash+=S([(cx-w*1.15,cz+h*.3),(cx,cz+h*1.15),(cx+w*1.15,cz+h*.2)],r*.026)
                Ln+=S([(cx-w,cz-h*1.5),(cx,cz-h*1.95),(cx+w,cz-h*1.4)],r*.012)
                for j in(-1,0,1): Ln+=S([(cx+x*r*.2,cz+j*r*.05),(cx+x*r*.36,cz+j*r*.12-.01*r)],r*.009)
                bo=s.brow[(x+1)//2]; p=F.P(cx,cz+r*(.24+.08*abs(brow)),0); bo.location=p; bo.rotation_euler=(0,x*brow*.35,x*.35)
        M,T=[],[]; mz=-r*(.60 if s.k else .60)
        if s.k:
            Ln+=S([(r*.0,-r*.30),(-r*.035,-r*.375),(r*.02,-r*.385)],r*.012)
            for x in(-1,1):
                for j in(-1,0,1): pass
            F.put('blush','#f9b49b',[O(x*r*.60,-r*.44,r*.13,r*.065) for x in(-1,1)],e*.5)
            if mouth>.08: hh=r*(.03+.15*mouth); ww=r*(.17-.03*mouth+.05*smile); M.append([(ww*cos(a),mz+(hh*.55*sin(a) if sin(a)>0 else hh*1.15*sin(a))) for a in np.linspace(0,2*pi,24)[:-1]]); T.append(O(0,mz-hh*.68,ww*.58,hh*.36)); Ln+=S([(ww*cos(a),mz+hh*.6*sin(a)) for a in np.linspace(0,pi,8)],r*.012)
            else: k=.05*(1 if smile>=0 else -1); Ln+=S([(-r*.14,mz+r*k),(0,mz-r*k*.6),(r*.14,mz+r*k)],r*.014)
        elif mouth>.05: M.append(O(0,-r*.70,r*.2,r*(.03+.11*mouth)))
        F.put('ew','#fffdf6',W,e); F.put('ei','#6b3b20' if s.k else '#557b88',I,e*1.7); F.put('ep','#1c0f0c',Pu,e*2.3); F.put('eh','#ffffff',Hi,e*3.0); F.put('lash','#33201b',Lash,e*3.2); F.put('ln','#a8644c',Ln,e*1.3); F.put('mo','#8c2f2c',M,e*1.2 if s.k else e*2); F.put('to','#e8776b',T,e*1.8)
    def pose(s,mode,t,mouth=0,look=(0,0,0),blink=False,brow=0,gaze=(0,0),arms=None,wind=.6,smile=.3):
        h=s.H['hip']; b=s.body; b.location=(0,0,h); b.rotation_euler=(0,0,0); A=[(0,.14,-.15),(0,.14,-.15)]; G=[(0,0),(0,0)]
        if mode=='run': p=t*2*pi*1.9; b.location.z=h+.03*abs(sin(p)); b.rotation_euler.x=.16; q=sin(p); A=[(q*.9,.2,-1.2),(-q*.9,.2,-1.2)]; G=[(-q*.8,max(0,cos(p))*1.1),(q*.8,max(0,-cos(p))*1.1)]
        elif mode=='sit': b.location.z=.09; G=[(-1.45,.35),(-1.38,.25)]; A=[(.35,.25,-.1),(.35,.25,-.1)]; b.rotation_euler.x=-.1
        elif mode=='float': A=[(-2.3+.3*sin(t*3),-.55,-.3),(-2.0+.3*sin(t*2.7+1),-.75,-.4)]; G=[(-.3+.35*sin(t*3.4),.6),(.2+.35*sin(t*3+2),.7)]; b.rotation_euler.x=.1*sin(t*2)
        elif mode=='ride': G=[(-1.1,.9),(-1.1,.9)]; A=[(-.95,.15,-.35),(-.95,.15,-.35)]; b.rotation_euler.x=.35
        else: b.rotation_euler.y=.015*sin(t*1.7)
        if arms: A=arms
        for (u,l,x),(a,o,e) in zip(s.arms,A): u.rotation_euler=(a,-x*o,0); l.rotation_euler=(e,0,0)
        for (u,l),(a,kn),x in zip(s.legs,G,(-1,1)): u.rotation_euler=(a,-x*(.45 if mode=='ride' else 0),x*.12 if mode=='sit' else 0); l.rotation_euler=(kn,0,0)
        s.neck.rotation_euler=(look[0]*.4-b.rotation_euler.x*.6,look[1]*.4,look[2]*.4); s.head.rotation_euler=(look[0]*.6,look[1]*.6,look[2]*.6)
        if brow>.6: smile=-1
        s.art(mouth,blink,brow,gaze,smile)
        if s.k: s.tailr.wave(t,wind)
LDog=lib.Dog
SOFT=[0]   # 1 = friendly eyes, 0 = alert eyes
class Dog(lib.Dog):
    def __init__(s):
        W=mat('dogw','#fbf6ea',var=0); G=mat('dogg','#e3b27c',var=0); red=mat('collar','#d8412f',var=0); s.W=W; s.G=G
        # aurora glow is added to both coats
        s.au=[]
        for m in(W,G):
            n=N(m.node_tree); x=m.node_tree.nodes[m['b']]; g=n('ShaderNodeTexCoord'); s.co=getattr(s,'co',None) or empty('dogco'); g.object=s.co; nz=n('ShaderNodeTexNoise',Vector=g.outputs['Object'],Scale=3.4); n.set(x.inputs['Color'],n.ramp(nz.outputs[0],[(.32,(.02,.75,.35,1)),(.5,(.03,.6,.85,1)),(.68,(.45,.15,.9,1))])); s.au.append(x)
        s.root=empty('dog'); s.co.parent=s.root; s.body=empty('dbody',s.root,(0,0,.44)); rr=random.Random(2)
        sp=[]
        for i in range(9): x=(i-4)/4; sp.append(((x*.09,-.27,.02),(x*.15,-.40+.1*abs(x),-.12-.07*(1-abs(x))),.055,(0,-.02,0)))      # chest ruff
        for i in range(7): y=-.12+i*.055; sp+=[((x*.05,y,-.06),(x*.075,y+.05,-.19),.045) for x in(-1,1)]              # belly
        for i in range(5): y=-.15+i*.09; sp.append(((0,y,.07),(0,y+.11,.165),.05))
        for x in(-1,1): sp+=[((x*.07,.24,.02),(x*.10,.37,-.07),.06),((x*.08,.26,-.05),(x*.10,.34,-.16),.05)]
        sculpt('dogbody',[((0,-.17,.0),(.13,.17,.15)),((0,.05,.01),(.115,.2,.12)),((0,.2,.0),(.125,.13,.135)),((0,-.26,.07),(.105,.12,.14))],sp,W,s.body,.011,2)
        s.neck=empty('dneck',s.body,(0,-.3,.12)); s.head=empty('dhead',s.neck,(0,-.07,.14))
        sculpt('dogneck',[((0,.02,.0),(.108,.11,.14))],[((.08*sin(a),.03-.05*cos(a),-.02),(.165*sin(a),.06-.13*cos(a),-.13),.05) for a in np.linspace(-2.4,2.4,11)],W,s.neck,.01,2)
        ck=[((x*.07,-.01,-.01+.02*j),(x*(.165-.012*j),.03,-.07+.055*j),.045) for x in(-1,1) for j in(0,1,2)]
        h=sculpt('doghead',[((0,.005,.025),(.108,.1,.098)),((0,-.03,-.02),(.112,.08,.068)),((0,-.115,-.022),(.047,.075,.038)),((0,-.05,.045),(.068,.06,.05))],ck+[((0,-.03,.1),(.02,-.05,.165),.03),((.02,-.01,.1),(-.02,.03,.16),.03)],W,s.head,.0065,3); s.F=Face(h,s.head,'dog')
        s.jaw=empty('djaw',s.head,(0,-.06,-.045)); sculpt('dogjaw',[((0,-.040,-.010),(.029,.055,.010))],[],W,s.jaw,.005); ball('tongue',(0,-.040,.001),(.017,.040,.004),flat('tongue','#ef8379'),s.jaw); ball('mouthin',(0,-.095,-.05),(.033,.062,.012),flat('dmouth','#7a2b2b'),s.head)
        ball('nose',(0,-.186,-.011),(.021,.015,.0165),flat('dnose','#2b1c1b'),s.head); ball('nhl',(.005,-.2,-.003),(.006,.003,.004),flat('dhl','#fff6ea'),s.head)
        for x in(-1,1):
            ear=empty('dear',s.head,(x*.066,.01,.085)); setattr(s,'earL' if x<0 else 'earR',ear)
            sculpt('dogear',[((0,0,.01),(.042,.024,.035))],[((0,0,.0),(x*.012,0,.135),.044)],G,ear,.006,2); ball('earin',(x*.003,-.021,.04),(.02,.008,.042),flat('earin','#f0a18c'),ear)
        s.legs=[]
        for k,(x,y) in enumerate([(-.075,-.2),(.075,-.2),(-.08,.2),(.08,.2)]):
            up=empty('dup',s.body,(x,y,-.05)); lo=empty('dlo',up,(0,0,-.2)); hd_=k>1; sculpt('dogup',[((0,0,-.03),(.055,.085 if hd_ else .06,.1)),((0,0,-.13),(.04,.045,.09))],[((0,.03,-.05-.05*j),(0,.105,-.12-.05*j),.035) for j in(0,1)],W,up,.009,2)
            sculpt('doglo',[((0,0,-.07),(.027,.029,.1)),((0,-.02,-.165),(.036,.05,.025))],[],W,lo,.007,3); s.legs.append((up,lo))
        s.tail=empty('dtail',s.body,(0,.3,.09)); C=[Vector((0,.10*sin(a*1.15)+.03,.16*(1-cos(a*.95))*.62)) for a in np.linspace(0,2.9,8)]; sp=[]
        for i,c in enumerate(C[1:],1):
            o=(c-Vector((0,.02,.13))).normalized()
            for x in(-.5,0,.5): sp.append((c,c+(o+Vector((x*.8,0,0))).normalized()*(.10+.012*i)+(C[min(i+1,7)]-C[i-1])*.45,.045))
        sculpt('dogtail',[(c,(.042,.05,.05)) for c in C],sp,W,s.tail,.009,2)
        c=lathe('collar',[(.108,-.016),(.122,0),(.108,.016)],red,s.neck,32,(0,-.008,.0)); c.rotation_euler=(.5,0,0); ink(c); s.star=mat('dstar','#ffd45e',var=0,emit=0,ecol='#5cffc8'); s.medal=star5('medal',.036,.012,s.star,s.neck); s.medal.location=(0,-.15,-.09); s.medal.rotation_euler=(pi/2-.25,0,0); ink(s.medal,.8)
        s.light=D.lights.new('dl','POINT'); s.light.color=(.35,1,.8); s.light.energy=0; s.light.shadow_soft_size=.3; lo=link(D.objects.new('dl',s.light),s.neck); lo.location=(0,-.5,-.05); s.lids=[]; s.aura(0)
    def aura(s,v):
        for a in s.au: a.inputs['Strength'].default_value=v*.40
        s.light.energy=v*70; setemit(s.star,min(3,v*4))
    def pose(s,mode,t,mouth=0,look=(0,0,0),amp=1,wag=.4,blink=False,brow=0):
        LDog.pose(s,mode,t,min(1,mouth)*.62,look,amp,wag,blink); s.face(mouth,blink,brow)
    def face(s,mouth=0,blink=False,brow=0):
        F=s.F; O,S=F.oval,F.stroke; E,H,Lz,B=[],[],[],[]; sq=max(0,min(1,(brow-.5)*2))*(1-SOFT[0])      # sq: eyes narrowed in anger
        for x in(-1,1):
            cx,cz=x*.050,.036
            if blink: Lz+=S([(cx-.018,cz+.002),(cx,cz-.008),(cx+.018,cz+.002)],.0035)
            else: E.append(O(cx,cz-.0045*sq,.0165,.0215*(1-.27*sq),rot=-x*.12)); H.append(O(cx+.006,cz+.009-.007*sq,.0055,.0065*(1-.2*sq),10)); Lz+=S([(cx+.0185*sin(a)-x*.0045*cos(a),cz-.001+.0245*cos(a)) for a in np.linspace(-1.25,1.25,9)],.003) if SOFT[0] else S([(cx+q*.0195,cz+(.024-.012*q*q)-sq*(.0105-.0065*q*x-.006*q*q)) for q in(-1,-.5,0,.5,1)],.003+.0014*sq)
            B+=[O(cx+x*.002,cz+.048+(.006*brow)+.004*SOFT[0],.0115,.0065,12,rot=x*(-.35 if SOFT[0] else .25-.6*brow))]
        F.put('de','#2a1916',E,.002); F.put('dh','#ffffff',H,.0045); F.put('dl','#2a1916',Lz,.0035); F.put('db','#e3b27c',B,.0015)
        F.put('dm','#8a5a4c',S([(-.034,-.05),(-.018,-.056),(0,-.044),(.018,-.056),(.034,-.05)],.0022) if mouth<.08 else [],.0015)
# ------------------------------------------------ painted environment
class Alien:
    """forest spirit: moon head, no legs, drifting ribbons; the leader has twig antlers with glowing buds"""
    def __init__(s,i=0,lead=False):
        k='al%d'%i; s.i=i; s.lead=lead; s.root=empty(k); s.b=empty(k+'b',s.root); A=lib.ALM
        def M(n,c): return A.get(n) or A.setdefault(n,mat(n,c,var=0))
        pale=M('spale','#f3efdf'); body=M('sbody','#9fd0cb'); twig=M('stwig','#8d6b52'); dark=A.get('sdark') or A.setdefault('sdark',flat('sdark','#1d2540')); mark=A.get('smark') or A.setdefault('smark',flat('smark','#e0785c'))
        s.gm=glow('aeye%d'%i,'#ffb14a' if lead else '#8ff5dc',6)
        ink(lathe(k+'body',[(.001,.42),(.05,.44),(.13,.62),(.21,.92),(.27,1.3),(.285,1.62),(.25,1.92),(.17,2.16),(.10,2.32),(.001,2.36)],body,s.b,48,wob=.03))
        # collar of leaves
        lf=[]
        for q in range(9): a=q/9*2*pi; lf.append(((.12*cos(a),.12*sin(a),2.2),(.40*cos(a),.40*sin(a),1.93-.05*(q%2)),.085))
        sculpt(k+'leaf',[((0,0,2.2),(.17,.17,.07))],lf,M('sleaf','#4f8f86'),s.b,.016,2)
        s.head=empty(k+'h',s.b,(0,0,2.68))
        sculpt(k+'head',[((0,0,.0),(.47,.36,.40)),((0,-.03,-.13),(.40,.33,.27))],[],pale,s.head,.02,6)
        s.eyes=[]
        for x in(-1,1):
            ball(k+'e',(x*.205,-.318,.015),(.082,.035,.105),dark,s.head,(0,0,x*.42)); s.eyes.append(ball(k+'p',(x*.205,-.350,.02),(.032,.014,.046),s.gm,s.head,(0,0,x*.42)))
            for j in(0,1): ball(k+'m',(x*(.315-.055*j),-.268-.032*j,-.135-.035*j),(.026,.02,.017),mark,s.head,(0,0,x*.7))
        s.mouth=ball(k+'mo',(0,-.355,-.17),(.03,.02,.012),dark,s.head)
        if lead:
            ball(k+'e3',(0,-.335,.205),(.045,.03,.066),dark,s.head,(-.45,0,0)); ball(k+'p3',(0,-.362,.212),(.02,.012,.034),s.gm,s.head,(-.45,0,0))
            for x in(-1,1):
                for pts,r in(([(.20,0,.30),(.36,.02,.52),(.40,.04,.78),(.56,.05,1.02)],[.042,.034,.026,.012]),([(.37,.02,.56),(.56,.0,.66),(.72,.0,.86)],[.026,.02,.009]),([(.40,.04,.80),(.30,.03,.96),(.31,.03,1.12)],[.022,.016,.008]),([(.28,.01,.41),(.17,.0,.58),(.18,.0,.70)],[.022,.015,.007])):
                    P=[(x*a,b,c) for a,b,c in pts]; ink(tube(k+'t',P,r,twig,s.head)); ball(k+'bud',P[-1],(.034,.034,.044),s.gm,s.head)
        else: ink(tube(k+'t',[(0,0,.36),(.02*(1 if i%2 else -1),0,.50),(.10*(1 if i%2 else -1),-.02,.60)],[.022,.016,.009],twig,s.head)); ball(k+'bud',(.11*(1 if i%2 else -1),-.02,.62),(.04,.04,.05),s.gm,s.head)
        s.arms=[]
        for x in(-1,1):
            u=empty(k+'a',s.b,(x*.235,-.02,1.98)); ink(tube(k+'arm',[(0,0,0),(x*.10,-.03,-.26),(x*.13,-.10,-.56),(x*.10,-.24,-.84),(x*.08,-.36,-1.0)],[.052,.045,.036,.033,.036],body,u))
            f=[((x*.08,-.37,-1.02),(x*.08+q*.062,-.45,-1.20+.03*abs(q)),.032) for q in(-1.1,0,1.1)]+[((x*.08,-.36,-1.0),(x*.08-x*.10,-.38,-1.07),.026)]
            sculpt(k+'hand',[((x*.08,-.37,-1.03),(.058,.045,.062))],f,pale,u,.010,3); s.arms.append(u)
        s.rib=[]
        for q in range(9):
            a=q/9*2*pi+.3; m=M('srib0','#cfeee6') if q%2 else M('srib1','#6aaeb8'); r=lib.Ribbon(k+'r',.13,1.15+.35*(q%3),m,s.b,(.10*cos(a),.10*sin(a),1.12),18); r.o.rotation_euler=(0,0,a-pi/2); s.rib.append(r)
        if lead: s.root.scale=(1.2,)*3
        else: s.root.scale=(.86,)*3
    def pose(s,t,talk=0,tilt=0,raise_=0):
        k=s.i*1.7; s.b.location=(.03*sin(t*.8+k),0,.10+.05*sin(t*1.5+k)); s.b.rotation_euler=(.03*sin(t*.9+k),.035*sin(t*1.1+k),0)
        s.head.rotation_euler=(.10+.10*talk+.04*sin(t+k),tilt+.09*sin(t*.7+k),.10*sin(t*.5+k)); setglow(s.gm,6+talk*18); s.mouth.scale=(.03+.022*talk,.02,.010+.075*talk)
        for u,x in zip(s.arms,(-1,1)): u.rotation_euler=(-raise_-.10*sin(t*1.2+k),x*(-.10),x*.55*min(1.5,raise_))
        for j,r in enumerate(s.rib): s.drift(r,t,j*1.3+k,min(1,raise_))
    def drift(s,r,t,ph,k):
        co=[]; y=z=0; d=r.L/r.n
        for i in range(r.n):
            u=i/(r.n-1); w=r.w*(.75+.5*sin(pi*min(1,u*1.3)))*(1-u**2.2)+.004; a=-1.42+(1.15+.5*k)*u*u+.75*u*sin(t*1.5-u*4.2+ph); sx=.10*u*sin(t*1.1-u*3+ph*1.7)
            co+=[(-w+sx,y,z),(w+sx,y,z+.03*sin(u*7+t*1.4+ph))]; y+=d*cos(a); z+=d*sin(a)
        r.o.data.vertices.foreach_set('co',np.array(co,'f').ravel()); r.o.data.update()
lib.Alien=Alien
def leafmat(name,c0,c1,c2,sway=.1,normal='up'):
    m,n,out=newmat(name); g=n('ShaderNodeNewGeometry'); at=n('ShaderNodeAttribute',{'attribute_name':'hgt'}); rd=n('ShaderNodeAttribute',{'attribute_name':'rnd'}); T=n.time(); big=n('ShaderNodeTexNoise',Vector=g.outputs['Position'],Scale=.33,Detail=2.0); mid=n('ShaderNodeTexNoise',Vector=g.outputs['Position'],Scale=1.7,Detail=2.0)
    f=n.math('ADD',n.math('MULTIPLY',at.outputs['Fac'],.5),n.math('ADD',n.math('MULTIPLY',rd.outputs['Fac'],.22),n.math('MULTIPLY',n.math('SUBTRACT',mid.outputs[0],.35),.8))); r=n.ramp(f,[(.12,hexc(c0)),(.42,hexc(c1)),(.80,hexc(c2))]); c=n.mix(n.math('MULTIPLY',n.math('GREATER_THAN',big.outputs[0],.56),.30),r,hexc(c0))
    if normal=='up': gn=n('ShaderNodeCombineXYZ',X=0.0,Y=-.15,Z=1.0); GN.append(gn); nv=n('ShaderNodeVectorMath',{'operation':'NORMALIZE'},i0=gn.outputs[0]).outputs[0]; wob=None
    else:
        oc=n('ShaderNodeTexCoord'); nv=n('ShaderNodeVectorMath',{'operation':'SUBTRACT'},i0=oc.outputs['Object'],i1=normal).outputs[0]; nv=n('ShaderNodeVectorMath',{'operation':'NORMALIZE'},i0=nv).outputs[0]; nv=n('ShaderNodeVectorTransform',{'vector_type':'NORMAL','convert_from':'OBJECT','convert_to':'WORLD'},Vector=nv).outputs[0]; wob=n.math('MULTIPLY',n.math('SUBTRACT',at.outputs['Fac'],.5),.7)
    n.set(out.inputs[0],n('ShaderNodeEmission',Color=cel(n,c,nv,.3,.06,wob)))
    off=n('ShaderNodeVectorMath',{'operation':'ADD'},i0=g.outputs['Position'],i1=n('ShaderNodeCombineXYZ',X=n.math('MULTIPLY',T,-3.0),Y=n.math('MULTIPLY',T,.8),Z=0.0).outputs[0]); w=n('ShaderNodeTexNoise',Vector=off.outputs[0],Scale=.35,Detail=3.0); k=n.math('MULTIPLY',n.math('SUBTRACT',w.outputs[0],.4),n.math('MULTIPLY',n.math('POWER',at.outputs['Fac'],1.6),sway*5))
    n.set(out.inputs['Displacement'],n('ShaderNodeCombineXYZ',X=k,Y=n.math('MULTIPLY',k,.35),Z=n.math('MULTIPLY',k,-.3))); m.displacement_method='DISPLACEMENT'; return m
def terrain():
    base(); m=D.materials['ground']; t=m.node_tree; t.nodes.clear(); n=N(t); out=n('ShaderNodeOutputMaterial'); g=n('ShaderNodeNewGeometry'); nz=n('ShaderNodeTexNoise',Vector=g.outputs['Position'],Scale=.5,Detail=5.0,Distortion=.8); gn=n('ShaderNodeCombineXYZ',X=0.0,Y=-.15,Z=1.0); GN.append(gn)
    n.set(out.inputs[0],n('ShaderNodeEmission',Color=cel(n,n.ramp(nz.outputs[0],[(.36,hexc('#2f6b34')),(.5,hexc('#4f9239')),(.62,hexc('#86b843'))]),n('ShaderNodeVectorMath',{'operation':'NORMALIZE'},i0=gn.outputs[0]).outputs[0],.3,.06)))
    m=D.materials['water']; t=m.node_tree; t.nodes.clear(); n=N(t); out=n('ShaderNodeOutputMaterial'); T=n.time(); g=n('ShaderNodeNewGeometry'); sx=n('ShaderNodeSeparateXYZ',Vector=g.outputs['Position']); a=n('ShaderNodeRGB'); b=n('ShaderNodeRGB'); s=n('ShaderNodeRGB'); ST['wat']=(a,b,s)
    mr=n('ShaderNodeMapRange'); n.set(mr.inputs[0],sx.outputs[1]); mr.inputs[1].default_value=25; mr.inputs[2].default_value=240; nz=n('ShaderNodeTexNoise',{'noise_dimensions':'4D'},Vector=n('ShaderNodeMapping',Vector=g.outputs['Position'],Scale=(.05,.32,1.)),W=n.math('MULTIPLY',T,.25),Scale=1.0,Detail=4.0)
    c=n.mix(n.math('ADD',mr.outputs[0],n.math('MULTIPLY',n.math('SUBTRACT',nz.outputs[0],.5),.9)),a.outputs[0],b.outputs[0]); c=n.mix(n.math('MULTIPLY',n.math('GREATER_THAN',nz.outputs[0],.635),.85),c,s.outputs[0]); n.set(out.inputs[0],n('ShaderNodeEmission',Color=c))
    ST['fell']=[]
    for k in range(3):
        m=D.materials['fell%d'%k]; t=m.node_tree; t.nodes.clear(); n=N(t); out=n('ShaderNodeOutputMaterial'); g=n('ShaderNodeNewGeometry'); a=n('ShaderNodeRGB'); b=n('ShaderNodeRGB'); nz=n('ShaderNodeTexNoise',Vector=n('ShaderNodeMapping',Vector=g.outputs['Position'],Scale=(1,1,1.6)),Scale=[.06,.03,.018][k],Detail=6.0,Distortion=.7); n.set(out.inputs[0],n('ShaderNodeEmission',Color=n.mix(n.math('MULTIPLY',n.math('GREATER_THAN',nz.outputs[0],.5),.75),a.outputs[0],b.outputs[0]))); ST['fell'].append((a,b))
def cloudmat():
    m,n,out=newmat('cloud'); tc=n('ShaderNodeTexCoord'); nz=n('ShaderNodeTexNoise',Vector=tc.outputs['Object'],Scale=2.6,Detail=5.0,Distortion=.5); wob=n.math('MULTIPLY',n.math('SUBTRACT',nz.outputs[0],.5),.75); st,h=light(n,None,.34,.05,wob); s2,h=light(n,None,.72,.10,wob); C=[n('ShaderNodeRGB') for _ in range(3)]; ST['cl']=C; n.set(out.inputs[0],n('ShaderNodeEmission',Color=n.mix(s2,n.mix(st,C[0].outputs[0],C[1].outputs[0]),C[2].outputs[0]))); return m
def cloud(x,y,z,s,seed,m):
    def mk():
        rr=random.Random(seed); P=[]
        for i in range(34):
            u=rr.uniform(-1,1); hh=max(.05,(1-abs(u)**1.3))*(1 if seed%2 else .75); P.append(((u*1.55,rr.uniform(-.3,.3),rr.random()**.8*hh*1.15),(rr.uniform(.16,.36)*(.55+hh*.6),)*3))
        P+=[((0,0,-.02),(1.75,.45,.13)),((-.9,0,.0),(1.1,.3,.09)),((1.1,0,.02),(1.0,.3,.1))]; o=lib.blob('cloud',P,m,None,.045,smooth=1)
        for v in o.data.vertices: v.co+=v.normal*(noise.noise(v.co*5+Vector((seed,0,0)))*.05+abs(noise.noise(v.co*11))*.03)
        return o
    v,f=cached(('cloud',seed,3),mk); o=npmesh('cloud',v,f,m); o.location=(x,y,z); o.scale=(s,s*.8,s); return o
G2={ # sky ramp(4), lit, shade tints, clouds(shade,mid,lit), fells (a,b)x3, water(near,far,spark), sun az,el, hue
'day':dict(sky=['#bfe3ee','#7cc4e6','#2f8fd0','#1560ae'],lit='#ffffff',shd='#b4a4c6',cl=['#8fb2d6','#dbe9f2','#ffffff'],fell=[('#2f6a5c','#4b8a63'),('#4f8f9a','#6aa6a2'),('#86b9d4','#9ccadb')],wat=('#2a86b8','#8fd0e2','#f4fdff'),sun=(-140,40),win=0,st=0,hue=(1,.98,.92)),
'dusk':dict(sky=['#ffd08a','#f79a6b','#b8688f','#3c4a8c'],lit='#ffdcb8',shd='#a07fae',cl=['#8a5f93','#ef8f7a','#ffdfae'],fell=[('#3b3a5e','#514a70'),('#6b5480','#8a6488'),('#b4778f','#cf8d8f')],wat=('#6b5a94','#f3a37e','#fff0c4'),sun=(-128,24),win=1.2,st=0,hue=(1,.86,.68)),
'night':dict(sky=['#2f7f92','#1f5583','#15336a','#0a1a45'],lit='#a9c8ee',shd='#4d62a0',cl=['#18305f','#2c5487','#6f9cc4'],fell=[('#0e2447','#142f55'),('#17396a','#1d4675'),('#255a88','#2d6894')],wat=('#0f2f5c','#2f7a94','#c8f4f0'),sun=(138,44),win=2,st=5,hue=(.85,.95,1)),
'dawn':dict(sky=['#fff0c0','#ffd3a8','#a9d6e8','#4a9fd6'],lit='#fff6e6',shd='#b8a4c8',cl=['#b9a6cf','#ffd9c2','#fffaf0'],fell=[('#3c6f70','#5a8f7a'),('#6d9fb0','#8fb8b4'),('#b0c6d8','#d4d4d4')],wat=('#5aa9c8','#ffe0b4','#ffffff'),sun=(130,30),win=.2,st=0,hue=(1,.95,.85)),
'space':dict(sky=['#256a86','#1a4880','#102a62','#06103a'],lit='#b8d2f2',shd='#5468ac',cl=['#183468','#28538c','#6da0c8'],fell=[('#0e2447','#142f55')]*3,wat=('#0f2f5c','#2f7a94','#c8f4f0'),sun=(125,42),win=2,st=8,hue=(.85,.95,1)),
'ship':dict(sky=['#256a86','#1a4880','#102a62','#06103a'],lit='#f2f2e6',shd='#6478a4',cl=['#1c3a72','#3a68a0','#a4cbe2'],fell=[('#0e2447','#142f55')]*3,wat=('#0f2f5c','#2f7a94','#c8f4f0'),sun=(0,42),win=2,st=8,hue=(.85,.95,1))}
def palette(p,q=None,f=0):
    A,B=G2[p],G2[q or p]; L=lambda a,b:a+(b-a)*f; C=lambda a,b:tuple(L(x,y) for x,y in zip(hexc(a),hexc(b)))
    for el,pos,a,b in zip(SKY['ramp'].color_ramp.elements,(.08,.2,.42,.85),A['sky'],B['sky']): el.position=pos; el.color=C(a,b)
    SKY['stars'].outputs[0].default_value=L(A['st'],B['st']); SKY['bg'].inputs[1].default_value=1; tint(C(A['lit'],B['lit']),C(A['shd'],B['shd']))
    e_,a_=radians(L(A['sun'][1],B['sun'][1])),radians(L(A['sun'][0],B['sun'][0])); sd=Vector((sin(a_)*cos(e_),cos(a_)*cos(e_),sin(e_))); SKY['suno'].rotation_euler=sd.to_track_quat('Z','Y').to_euler(); SKY['sun'].energy=pi; SKY['sun'].angle=.01; SKY['sun'].color=(1,1,1); SKY['fill'].energy=0
    for g in GN: g.inputs[0].default_value=sd.x*.6; g.inputs[1].default_value=sd.y*.6; g.inputs[2].default_value=.8
    for n_,a,b in zip(ST['cl'],A['cl'],B['cl']): n_.outputs[0].default_value=C(a,b)
    for (x,y),a,b in zip(ST['fell'],A['fell'],B['fell']): x.outputs[0].default_value=C(a[0],b[0]); y.outputs[0].default_value=C(a[1],b[1])
    for n_,a,b in zip(ST['wat'],A['wat'],B['wat']): n_.outputs[0].default_value=C(a,b)
    if hasattr(lib,'WIN'): setemit(lib.WIN,L(A['win'],B['win']))
base=lib.terrain
def glow(name,col,s=5.0):
    m,n,out=newmat(name); e=n('ShaderNodeEmission',Color=hexc(col),Strength=min(1.25,.7+.05*s)); n.set(out.inputs[0],e); m['e']=e.name; aov(n,1); return m
def setglow(m,v): m.node_tree.nodes[m['e']].inputs['Strength'].default_value=min(1.35,.6+.05*v) if v>.3 else v
lib.CEL=lambda n,c: n('ShaderNodeEmission',Color=cel(n,c))
def stars():
    q=NR.random((520,3)); a=q[:,0]*2*pi; e=np.arcsin(.05+.93*q[:,1]); M=lib.Motes(520,1.,'#e8f6ff',12); d=2600; M.put(np.c_[np.sin(a)*np.cos(e),np.cos(a)*np.cos(e),np.sin(e)]*d,1.1+3.2*q[:,2]**5); m=ball('moon',(430,2100,620),95,flat('moon','#fff7d8')); m.data.materials[0].node_tree.nodes; return M
def compositor(k=5):
    sc=bpy.context.scene; vl=sc.view_layers[0]; a=vl.aovs.add(); a.name='cel'; a.type='VALUE'; t=D.node_groups.new('comp','CompositorNodeTree'); sc.compositing_node_group=t; t.interface.new_socket('Image',in_out='OUTPUT',socket_type='NodeSocketColor'); rl=t.nodes.new('CompositorNodeRLayers'); o=t.nodes.new('NodeGroupOutput'); ku=t.nodes.new('CompositorNodeKuwahara')
    print('KUW',[(i.name,i.type,getattr(i,'default_value',None)) for i in ku.inputs]); 
    for i in ku.inputs:
        if i.name=='Size': i.default_value=k
        if i.name=='Type': i.default_value='Classic'
    mx=t.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; t.links.new(rl.outputs['Image'],ku.inputs['Image']); t.links.new(rl.outputs['cel'],mx.inputs[0]); t.links.new(ku.outputs[0],mx.inputs[6]); t.links.new(rl.outputs['Image'],mx.inputs[7]); t.links.new(mx.outputs[2],o.inputs[0]); sc.render.use_compositing=True; sc.render.compositor_device='GPU'; ST['ku']=ku
def setup(samples=16,pct=75):
    lib_setup(samples,pct); s=bpy.context.scene; s.view_settings.view_transform='Standard'; s.view_settings.look='None'; compositor()
lib_setup=lib.setup
for k_ in('mat','setemit','Person','Dog','leafmat','terrain','cloudmat','cloud','palette','setup','glow','setglow'): setattr(lib,k_,globals()[k_])
lib.furmat=lib.fur=None
