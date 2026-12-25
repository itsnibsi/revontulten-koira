"""Forest spirits: bending stalk body, long three-joint arms, a head that floats a beat behind."""
import ghib,lib,rig; from lib import *; from ghib import *; from rig import *; from rig_person import bind,toroot
from mathutils import Euler
class Alien(ghib.Alien):
    def __init__(s,i=0,lead=False):
        a0=set(D.objects); ghib.Alien.__init__(s,i,lead); k='al%d'%i; new=[o for o in D.objects if o not in a0]; sc=s.root.scale.copy(); s.root.scale=(1,)*3; bpy.context.view_layer.update(); nm=lambda o:o.name.split('.')[0]
        Z=[.42,.95,1.40,1.80,2.12,2.36]; B={'s%d'%j:((0,0,Z[j]),(0,0,Z[j+1])) for j in range(5)}; s.ch={}
        for x,n in sL:
            o=Vector((x*.235,-.02,1.98)); P=[o,o+Vector((x*.13,-.08,-.48)),o+Vector((x*.08,-.355,-.99)),o+Vector((x*.08,-.42,-1.20))]
            for j,b in enumerate(('u','f','h')): B[b+n]=(tuple(P[j]),tuple(P[j+1]))
        s.B=B; s.sk=Skel(k+'arm_',B,s.root)
        def bw(x,y,z):
            r={}; 
            for j in range(5): c=(Z[j]+Z[j+1])/2; r['s%d'%j]=math.exp(-((z-c)/.24)**2)
            t=sum(r.values()); return {a:b/t for a,b in r.items() if b/t>.01}
        def aw(x,y,z):
            n='.L' if x<0 else '.R'; e,w=B['f'+n][0],B['h'+n][0]; p=Vector((x,y,z)); a=smooth((e[2]-z+.10)/.20); b=smooth(((p-Vector(w)).dot((Vector(w)-Vector(e)).normalized())+.05)/.09); return {'u'+n:1-a,'f'+n:a*(1-b),'h'+n:a*b}
        for o in new:
            if o.type!='MESH': continue
            if nm(o) in(k+'body',k+'leaf'): toroot(o,s.root); bind(o,bw,s.sk.o)
            elif nm(o) in(k+'arm',k+'hand'): toroot(o,s.root); bind(o,aw,s.sk.o)
        s.b.parent=s.root; s.head.parent=s.root; s.head.rotation_mode='QUATERNION'; s.root.scale=sc; s.hb=Vector((0,0,2.68))
    def pose(s,t,talk=0,tilt=0,raise_=0,anger=0,wave=None):   # wave=(side,amount,swing): one hand up
        if not hasattr(s,'e0'): s.e0=[(o,o.scale.copy(),o.rotation_euler.copy()) for o in s.head.children if o.name.split('.')[0] in('al%de'%s.i,'al%dp'%s.i)]
        for o,sc_,ro in s.e0: x=1 if o.location.x>0 else -1; o.scale=(sc_.x*(1+.12*anger),sc_.y,sc_.z*(1-.42*anger)); o.rotation_euler=(ro.x,ro.y-x*.62*anger,ro.z)
        k=s.i*1.7; P={}; base=Vector((.05*sin(t*.8+k),.03*sin(t*.6+k),.10+.06*sin(t*1.5+k))); p=Vector((0,0,.42))+base; yw=.10*sin(t*.5+k)
        for j in range(5): d=j*.55; Q=rz(yw*j/4)@rx(.030*(j+1)*sin(t*1.05+k-d)-.03*raise_*j*.5+.05*talk*(j==4))@ry(.034*(j+1)*sin(t*.85+k*1.3-d)); P['s%d'%j]=(Q,p); p=p+Q@Vector((0,0,s.sk.b['s%d'%j][1].z-s.sk.b['s%d'%j][0].z))
        Qc,pc=P['s3']; H=[]
        for x,n in sL:
            r=min(1.6,raise_); ph=t*1.2+k+x*.4; sh=pc+Qc@(Vector(s.B['u'+n][0])-Vector(s.B['s3'][0])+Vector((0,0,.05*r))); u=smooth(r/1.05)
            Qu=Qc@Euler((-(r*.78)-.09*sin(ph),x*(-.10-.05*sin(ph*.7)),x*.55*min(1.5,r))).to_matrix(); Qf=Qu@rx(-.10*sin(ph-.7)-.55*sin(pi*u)*(1-u*.3)-.22*u)@rz(x*.10*u); Qh=Qf@rx(.30*(1-u)*(.5+.5*sin(ph-1.4))-.45*u+.35*sin(pi*u)-.12*sin(ph-1.4))
            if wave and x==wave[0] and wave[1]>0:
                g=wave[1]; mix=lambda a,b:a.to_quaternion().slerp(b.to_quaternion(),g).to_matrix(); U_=Qc@Euler((-.30,-x*.30,0)).to_matrix(); F_=U_@rx(-2.05)@rz(x*.2)@ry(.30*wave[2]); Qu,Qf,Qh=mix(Qu,U_),mix(Qf,F_),mix(Qh,F_@ry(.45*wave[2])@rx(-.1))
            e=sh+Qu@(Vector(s.B['f'+n][0])-Vector(s.B['u'+n][0])); w=e+Qf@(Vector(s.B['h'+n][0])-Vector(s.B['f'+n][0])); P['u'+n]=(Qu,sh); P['f'+n]=(Qf,e); P['h'+n]=(Qh,w); H.append(w+Qh@Vector((0,0,-.12)))
        rm=Matrix.LocRotScale(s.root.location,s.root.rotation_euler,s.root.scale); s.hand=[rm@h for h in H]
        s.sk.show(P); Qt,pt=P['s4']; q=t-.35; s.head.location=pt+Qt@Vector((0,0,2.68-2.12))+Vector((.012*sin(q*.8+k),0,.012*sin(q*1.5+k))); s.head.rotation_quaternion=(rz(.10*sin(q*.5+k)+yw*.5)@rx(.10+.11*talk+.05*sin(q+k)-.06*raise_)@ry(tilt+.09*sin(q*.7+k))).to_quaternion()
        s.b.location=base; s.b.rotation_euler=P['s1'][0].to_euler(); setglow(s.gm,6+talk*18); s.mouth.scale=(.03+.022*talk+.035*anger,.02,.010+.075*talk)
        for j,r in enumerate(s.rib): s.drift(r,t,j*1.3+k,min(1,raise_))
