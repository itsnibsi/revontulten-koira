"""rig checks on a plain stage: rigtest.py out mode[:speed] ... ; strips of frames, side view"""
import sys,os; sys.path.insert(0,os.path.abspath('src')); import ghib,lib; from lib import *; import time,rig
a=sys.argv[sys.argv.index('--')+1:]; out,todo=a[0],a[1:]
clear(); ghib.tintgroup(); lib.world(); camera(); t0=time.time(); WHO=os.environ.get('WHO','dog')
if WHO!='dog': import rig_person; rig_person.ground=lambda x,y,z:0.
d=rig.Dog() if WHO=='dog' else rig_person.Person(WHO); print('BUILD',round(time.time()-t0,1),flush=True)
lib.setup(8,40); rig.h1=lambda x,y:0.
SKY['suno'].rotation_euler=(.7,.3,.4); mesh('floor',[(-60,-60,0),(60,-60,0),(60,60,0),(-60,60,0)],[(0,1,2,3)],ghib.flat('fl','#9fc08a'))
for o in D.objects:
    if o.name.startswith('sky') : o.hide_render=False
for m in todo:
    p=m.split(':'); md=p[0]; v=float(p[1]) if len(p)>1 else 0; n=int(os.environ.get('N','48')); step=int(os.environ.get('ST','2')); ang=float(os.environ.get('ANG','0'))
    def act(f):
        t=f/24; x=v*t; z=0; pt=0
        if md=='leap': u=f/n; z=.95*(1-(2*u-1)**2); x=3.*(2*u-1)
        d.at(0,-x,z,0); (d.pose(md,t,.1,(0,0,0),wag=.3) if WHO=='dog' else d.pose(md,t,0,(0,0,.6*(t>.5)))); return x,z
    d.reset(); [act(f) for f in range(n)]; d.bake(); d.live=True
    c=bpy.context.scene.camera; hh=.42 if WHO=='dog' else d.H['hz']*.58; k_=1. if WHO=='dog' else d.H['hz']*1.25
    for i,f in enumerate(range(0,n,step)):
        d.cur=f; x,z=act(f); lib.look((3.1*k_*math.cos(ang),-x+3.1*k_*math.sin(ang),hh+.2),(0,-x,hh),50,8) if not os.environ.get('FIX') else lib.look((3.4,-v*n/48,.62),(0,-v*n/48,.42),32,8)
        for q in lib.TIME: q.outputs[0].default_value=0
        bpy.context.view_layer.update(); ghib.inkwidth(c); bpy.context.scene.render.filepath=os.path.abspath(f'{out}/{md}_{i:03d}.jpg'); bpy.ops.render.render(write_still=True)
print('RT DONE',round(time.time()-t0,1))
