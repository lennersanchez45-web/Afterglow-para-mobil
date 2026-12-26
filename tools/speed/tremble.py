# tremble.py OLD NEW scenes...   films by tools/flicker/flk.sh: how much each pixel jumps away from the frames before and after it (0..255), old and new
import sys,subprocess,os,numpy as np
S=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../target/flicker/fl/'); w,h=3024,1720
def fr(n):
    r=subprocess.run(['ffmpeg','-v','error','-ss','0.2','-i',S+n+'.mp4','-frames:v','24','-vf','format=gray','-f','rawvideo','-'],capture_output=True).stdout
    return np.frombuffer(r,np.uint8).reshape(-1,h,w).astype(np.float32)
for s in sys.argv[3:]:
    o=[]
    for t in sys.argv[1:3]:
        x=fr(f'{t}_{s}'); d=np.abs(x[1:-1]-(x[:-2]+x[2:])*.5).mean(0); q=d[:h//8*8,:w//8*8].reshape(h//8,8,w//8,8).mean((1,3)); o.append(f'mean {d.mean():.3f}  99% {np.percentile(q,99):.2f}  worst patch {q.max():.1f}')
    print(f'{s:7} old {o[0]}  |  new {o[1]}')
