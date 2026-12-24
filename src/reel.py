"""review clip of finished consecutive shots with their sound: reel.py name id id ..."""
import sys,json,subprocess; sys.path.insert(0,'src'); import post
name,ids=sys.argv[1],sys.argv[2:]; S={s['id']:s for s in post.S}; T=json.load(open('audio/time.json'))['T']
for i in ids:
    r=post.seg(S[i]); print(r)
    assert r.endswith('ok')
D=sum(S[i]['n'] for i in ids)/24; assert abs(T[ids[-1]]+S[ids[-1]]['n']/24-T[ids[0]]-D)<.05,'shots are not consecutive'
open('reels/l.txt','w').write(''.join(f"file '../out/seg_{i}.mp4'\n" for i in ids))
subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i','reels/l.txt','-ss',str(T[ids[0]]),'-t',str(D),'-i','audio/mix.wav','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart',f'reels/{name}.mp4'],check=True)
print(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration,size:stream=codec_name,width,height','-of','compact',f'reels/{name}.mp4'],capture_output=True,text=True).stdout)
