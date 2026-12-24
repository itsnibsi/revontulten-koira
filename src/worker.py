import sys,os,time; sys.path.insert(0,os.path.abspath('src'))
import ghib,lib,shots
key=sys.argv[-1]; kind=lambda s:'C' if 'cor' in s['gs'] else 'I' if 'int' in s['gs'] else 'S' if 'sea' in s['gs'] else 'F' if 'tF' in s['gs'] else 'N' if s['id'] in shots_night else 'M'
shots_night=('06','07','08','09','10','11','12','13','14','17','18','34')
todo=[s for s in shots.S if kind(s)==key and not (set(l[0] for l in (s['lines'] or [])) & set(open('test/wait_lines').read().split() if os.path.exists('test/wait_lines') else ()))]
if not todo: print('PASS DONE',key,flush=True); sys.exit()
shots.build(); shots.trim({g for s in todo for g in s['gs']}); lib.setup(16,100); t=time.time(); c=0
for s in todo:
    d=f"frames/{s['id']}"; os.makedirs(d,exist_ok=True); fr=[f for f in range(0,s['n'],s['step']) if not os.path.exists(f"{d}/{f:04d}.jpg")]
    if not fr: continue
    if os.path.exists('test/stop'): print('PAUSED',flush=True); sys.exit()
    shots.render(s,fr,lambda s,f:os.path.abspath(f"frames/{s['id']}/{f:04d}.jpg")); c+=len(fr); print('SHOT',s['id'],c,round((time.time()-t)/c,2),'s/frame',flush=True)
print('PASS DONE',key,flush=True)
