# trimmed preview: pvw.py KIND id:frac ...
import sys,os; sys.path.insert(0,os.path.abspath('src')); import ghib,lib,shots
PF=os.environ.get('PF','p')
a=sys.argv[sys.argv.index('--')+1:]; todo=[(next(s for s in shots.S if s['id']==x.split(':')[0]),float(x.split(':')[1])) for x in a]
shots.build(); shots.trim({g for s,_ in todo for g in s['gs']}); lib.setup(8,50)
for k,(s,f) in enumerate(todo): shots.render(s,[int(s['n']*f)],lambda s,f:os.path.abspath(f'test/{PF}_{k}.jpg'))
print('PV DONE')
