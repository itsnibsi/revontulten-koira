"""Technical QC on rendered frames. qc.py [ids...]  -> qc/<id>.jpg sheets + qc/report.txt"""
import re,glob,sys,os; import numpy as np; from PIL import Image,ImageDraw
src=open('src/shots.py',encoding='utf8').read(); two=eval(re.search(r"if s\['id'\] in (\[.*?\])",src)[1]); want=sys.argv[1:]; rep=[]
for i,d in re.findall(r"@shot\('(\d+)',([\d.]+)",src):
    if want and i not in want: continue
    k=2 if i in two else 1; n=round(float(d)*24); fs=[f'frames/{i}/{f:04d}.jpg' for f in range(0,n,k)]
    if not all(map(os.path.exists,fs)): continue
    A=[]; bad=[]
    for f in fs:
        try: im=Image.open(f); im.draft('RGB',(240,101)); im.load(); assert im.width>=240; A.append(np.asarray(im.convert('RGB').resize((160,67)),'f4'))
        except Exception as e: bad.append(f)
    A=np.array(A); L=A.mean((1,2,3)); df=np.abs(np.diff(A,axis=0)).mean((1,2,3)); warn=[]
    if bad: warn.append(f'UNREADABLE {bad[:3]}')
    if L.min()<14: warn.append(f'near-black frame (lum {L.min():.0f})')
    if L.mean()<48: warn.append(f'dark shot (lum {L.mean():.0f})')
    clip=(A>250).all(3).mean((1,2)).max()
    if clip>.12: warn.append(f'blown highlights {clip:.0%}')
    med=np.median(df)+.05; sp=[j*k for j in range(1,len(df)-1) if df[j]>5*med and df[j]>4]
    if sp: warn.append(f'sudden jump at frames {sp[:6]}')
    dl=np.diff(L); fl=int(((dl[1:]*dl[:-1]<0)&(np.abs(dl[1:])>1.5)&(np.abs(dl[:-1])>1.5)).sum())
    if fl>3: warn.append(f'brightness flicker x{fl}')
    if np.median(df)<.12: warn.append(f'almost frozen (motion {np.median(df):.2f})')
    rep.append(f"{i} n={len(fs)} lum={L.mean():.0f} motion={np.median(df):.2f} "+(' | '.join(warn) or 'ok'))
    P=[fs[int(q*(len(fs)-1))] for q in np.linspace(0,1,8)]; w,h=800,335; S=Image.new('RGB',(2*w,4*(h+4)),'white')
    for q,f in enumerate(P):
        im=Image.open(f).resize((w,h),Image.LANCZOS); ImageDraw.Draw(im).text((8,6),f"shot {i}  t={int(f[-8:-4])/24:.2f}s",fill='white',stroke_width=2,stroke_fill='black',font_size=20); S.paste(im,((q%2)*w,q//2*(h+4)))
    S.save(f'qc/{i}.jpg',quality=88)
print('\n'.join(rep)); open('qc/report.txt','w').write('\n'.join(rep))
