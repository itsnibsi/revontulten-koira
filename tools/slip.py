import sys,os; sys.path.insert(0,os.path.abspath('src')); import ghib,lib; from lib import *; import rig,numpy as np
clear(); ghib.tintgroup(); lib.world(); camera(); d=rig.Dog(); rig.h1=lambda x,y:0.
for md,v in(('walk',1.15),('run',2.2),('run',5.5),('run',8.2)):
    d.reset(); n=72
    for f in range(n): d.at(0,-v*f/24,0,0); d.pose(md,f/24)
    d.bake(); sl=[];air=[];st=[]
    for b in('paw.L','paw.R','toe.L','toe.R'):
        P=np.array([[F['B'][b][1].x,F['B'][b][1].y-v*i/24,F['B'][b][1].z] for i,F in enumerate(d.play)]); g=P[:,2]<.032
        for i in range(n-1):
            if g[i] and g[i+1]: sl.append(abs(P[i+1,1]-P[i,1])*1000)
        st.append(g.mean())
    acc=max(np.abs(np.diff([[*F['B'][b][1]] for F in d.play],2,axis=0)).max() for b in('rib','chest','pelvis'))
    print('SLIP',md,v,'mm per frame: mean',round(np.mean(sl),1),'max',round(max(sl),1),'| ground time',[round(x,2) for x in st],'| body jerk mm',round(acc*1000,1))
