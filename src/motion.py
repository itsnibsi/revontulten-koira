"""quick moving preview of shots, half size: motion.py outdir id ..."""
import sys,os,time; sys.path.insert(0,os.path.abspath('src')); import ghib,lib,shots
a=sys.argv[sys.argv.index('--')+1:]; out=a[0]; todo=[s for s in shots.S if s['id'] in a[1:]]; shots.build(); shots.trim({g for s in todo for g in s['gs']}); lib.setup(6,50); t=time.time()
for s in todo: os.makedirs(f"{out}/{s['id']}",exist_ok=True); shots.render(s,[f for f in range(s['n']) if not os.path.exists(f"{out}/{s['id']}/{f:04d}.jpg")],lambda s,f:os.path.abspath(f"{out}/{s['id']}/{f:04d}.jpg")); print('MOTION',s['id'],round(time.time()-t),flush=True)
