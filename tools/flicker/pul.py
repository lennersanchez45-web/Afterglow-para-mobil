# pul.py REF scene box tags: trembling of a region frame by frame (a beat every 2 or 4 frames gives away something redrawn in turns)
import sys,subprocess,numpy as np
import os; S=os.environ.get('WORK',os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../target/flicker'))+'/'; w,h,x,y=map(int,sys.argv[3].split(','))
def fr(n):
    r=subprocess.run(['ffmpeg','-v','error','-ss','0.1','-i',S+f'fl/{n}.mp4','-frames:v','34','-vf',f'crop={w}:{h}:{x}:{y},format=gray','-f','rawvideo','-'],capture_output=True).stdout
    return np.frombuffer(r,np.uint8).reshape(-1,h,w).astype(np.float32)
a=fr(f'{sys.argv[1]}_{sys.argv[2]}')
for t in sys.argv[4:]:
    b=fr(f'{t}_{sys.argv[2]}'); n=min(len(a),len(b)); e=b[:n]-a[:n]; d=np.abs(np.diff(e,axis=0)).mean((1,2)); m=e.mean((1,2)); F=np.abs(np.fft.rfft(d-d.mean()))
    print(sys.argv[2],t,'mean %.2f'%d.mean(),'beat every %.1f frames x%.2f'%(len(d)/(1+np.argmax(F[1:])),F[1:].max()/max(d.sum(),1e-6)),'brightness wobble %.2f'%np.abs(np.diff(m)).mean(),d.round(1)[:14].tolist())
