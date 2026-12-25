"""frames/ -> graded segments -> out/film.mp4   usage: post.py [shot ids...]"""
import re,os,sys,json,subprocess,glob
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'src'); from lines import LINES
src=open('src/shots.py',encoding='utf8').read(); S=[]; two=eval(re.search(r"if s\['id'\] in (\[.*?\])",src)[1])
for m in re.finditer(r"@shot\('(\d+)',([\d.]+),([^\n]*)",src):
    fl=re.search(r'flash=([\d.]+)',m[3]); S.append(dict(id=m[1],n=round(float(m[2])*24),step=2 if m[1] in two else 1,flash=float(fl[1]) if fl else None))
act=lambda i:_act(i[:2])   # 301 belongs with 30
_act=lambda i:'day' if i<='05' else 'title' if i=='06' else 'night' if i<='18' else 'ship' if i<='30' else 'sky' if i<='34' else 'dawn'
GR={'day':"curves=r='0/0.02 0.5/0.53 1/1':g='0/0.015 0.5/0.51 1/0.99':b='0/0.05 0.5/0.48 1/0.93',eq=saturation=1.08:contrast=1.03",
'title':"curves=b='0/0.05 0.5/0.5 1/0.97',eq=saturation=1.08",
'night':"curves=r='0/0.02 0.5/0.47 1/0.97':g='0/0.02 0.5/0.51 1/0.99':b='0/0.06 0.5/0.54 1/1',eq=saturation=1.1:contrast=1.07:brightness=0.012",
'ship':"curves=r='0/0.03 0.5/0.51 1/1':g='0/0.02 0.5/0.505 1/0.98':b='0/0.06 0.5/0.52 1/0.95',eq=saturation=1.08:contrast=1.08",
'sky':"curves=b='0/0.06 0.5/0.53 1/1',eq=saturation=1.14:contrast=1.06",
'dawn':"curves=r='0/0.03 0.5/0.54 1/1':g='0/0.02 0.5/0.51 1/0.985':b='0/0.05 0.5/0.47 1/0.9',eq=saturation=1.08:contrast=1.02"}
BL=dict(day=.22,title=.3,night=.38,ship=.36,sky=.42,dawn=.28); FB='C\\:/Windows/Fonts/palab.ttf'; FI='C\\:/Windows/Fonts/palai.ttf'; FP='C\\:/Windows/Fonts/pala.ttf'
def dt(txt,font,size,y,a,b,col='white',fade=.9,sh='black@0.45'):
    return f"drawtext=fontfile='{font}':text='{txt}':fontsize={size}:fontcolor={col}:shadowcolor={sh}:shadowx=2:shadowy=3:x=(w-tw)/2:y={y}:alpha='min(1,max(0,min((t-{a})/{fade},({b}-t)/{fade})))'"
def seg(s):
    i=s['id']; k=s['step']; fr=[f"frames/{i}/{f:04d}.jpg" for f in range(0,s['n'],k)]; miss=[f for f in fr if not os.path.exists(f)]
    if miss: return f"{i} MISSING {len(miss)}"
    lst=f'out/{i}.txt'; open(lst,'w').write('ffconcat version 1.0\n'+''.join(f"file '../{f}'\nduration {k/24:.6f}\n" for f in fr)+f"file '../{fr[-1]}'\n")
    a=act(i); D=s['n']/24; v=f"[0:v]fps=24,scale=1920:804:flags=lanczos,format=gbrp,split[a][b];[b]curves=all='0/0 0.55/0 1/0.9',scale=480:201,gblur=sigma=9,scale=1920:804:flags=bicubic[g];[a][g]blend=all_mode=screen:all_opacity={BL[a]},{GR[a]},vignette=angle=PI/7"
    if i=='15': v+=",curves=all='0/0 0.3/0.37 0.7/0.77 1/1'"
    if s['flash'] is not None: v+=f",eq=eval=frame:brightness='if(gte(t,{s['flash']}),0.85*exp(-(t-{s['flash']})*5.5),0)'"
    if i=='06': v+=','+dt('REVONTULTEN KOIRA',FB,104,'h*0.36',2.7,6.8,'0xFFF6DC')+','+dt('Dog of the Northern Lights',FI,40,'h*0.36+130',3.4,6.8,'0xDDF5EE')
    if i=='39': v+=','+dt('LOPPU',FB,104,'h*0.055',1.0,4.0,'0x232A52',.5,'white@0.5')+','+dt('Revontulten koira',FB,60,'h*0.10',4.2,7.4,'0x232A52',.5,'white@0.5')+','+dt('Ohjaus  ·  Nico Hämäläinen',FB,42,'h*0.10+80',4.25,7.4,'0x232A52',.5,'white@0.5')+','+dt('Kuvat ja animaatio  ·  Blender ja Python',FB,34,'h*0.10+140',4.3,7.4,'0x232A52',.5,'white@0.5')+','+dt('Tekoälyäänet  ·  VoxCPM2        Tekoälymusiikki  ·  ACE-Step',FB,34,'h*0.10+188',4.4,7.4,'0x232A52',.5,'white@0.5')
    v+=",noise=alls=3:allf=t"
    if i=='01': v+=',fade=in:st=0:d=1.2'
    if i=='18': v+=f",fade=out:st={D-.4:.3f}:d=0.4:c=white"
    if i=='19': v+=',fade=in:st=0:d=0.6'
    if i=='34': v+=f",fade=out:st={D-.6:.3f}:d=0.6"
    if i=='35': v+=',fade=in:st=0:d=0.8'
    if i=='39': v+=f",fade=out:st={D-.7:.3f}:d=0.7"
    v+=",pad=1920:1080:0:138:black,format=yuv420p[v]"
    r=subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',lst,'-filter_complex',v,'-map','[v]','-frames:v',str(s['n']),'-r','24','-c:v','libx264','-threads','2','-preset','medium','-crf','15','-g','48',f'out/seg_{i}.mp4'],capture_output=True,text=True)
    return f"{i} ok" if r.returncode==0 else f"{i} ERR {r.stderr[-400:]}"
def srt(lang):
    t=json.load(open('audio/time.json')); dur=json.load(open('vo/dur.json')); X={l[0]:l for l in LINES}; tc=lambda x:'%02d:%02d:%02d,%03d'%(x//3600,x//60%60,x%60,round(x%1*1000)%1000); L=t['L']; o=''
    for k,(i,a) in enumerate(L): e=min(a+max(1.3,dur[i]+.45),L[k+1][1]-.05 if k+1<len(L) else 1e9); o+=f"{k+1}\n{tc(a)} --> {tc(e)}\n{X[i][2 if lang=='fi' else 3]}\n\n"
    open(f'out/revontulten-koira.{lang}.srt','w',encoding='utf8').write(o)
if __name__=='__main__':
    want=sys.argv[1:]; todo=[s for s in S if not want or s['id'] in want]   # 'join' only joins the finished segments
    with ThreadPoolExecutor(2) as ex: res=list(ex.map(seg,todo))
    print('; '.join(res))
    if want==['join']: want=[]
    if not want and all(r.endswith('ok') for r in res):
        open('out/all.txt','w').write(''.join(f"file 'seg_{s['id']}.mp4'\n" for s in S)); srt('fi'); srt('en')
        subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i','out/all.txt','-i','audio/mix.wav','-i','out/revontulten-koira.fi.srt','-i','out/revontulten-koira.en.srt','-map','0:v','-map','1:a','-map','2','-map','3','-c:v','copy','-af','alimiter=limit=0.84:level=false','-ar','48000','-c:a','aac','-b:a','320k','-c:s','mov_text','-metadata:s:a:0','language=fin','-metadata:s:s:0','language=fin','-metadata:s:s:1','language=eng','-disposition:s:1','default','-metadata','title=Revontulten koira','-t',str(sum(x['n'] for x in S)/24),'-movflags','+faststart','out/revontulten-koira.mp4'],check=True); print('FILM OK',os.path.getsize('out/revontulten-koira.mp4')/1e6,'MB')
