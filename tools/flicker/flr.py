# flr.py REF scene tags... : flm.py for the road (BOX=w,h,x,y for another part); trembling left after giving the reference the film's own softness (per film the best of several), centre strip at full size
import sys,subprocess,numpy as np
import os; S=os.environ.get('WORK',os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../target/flicker'))+'/'; import os; w,h,X0,Y0=map(int,os.environ.get("BOX","900,560,0,1150").split(","))
def fr(n,k=24):
    r=subprocess.run(['ffmpeg','-v','error','-ss','0.2','-i',S+f'fl/{n}.mp4','-frames:v',str(k),'-vf',f'crop={w}:{h}:{X0}:{Y0},format=gray','-f','rawvideo','-'],capture_output=True).stdout
    return np.frombuffer(r,np.uint8).reshape(-1,h,w).astype(np.float32)
def g(a,s):
    if s==0: return a
    r=int(3*s+1); k=np.exp(-.5*(np.arange(-r,r+1)/s)**2).astype(np.float32); k/=k.sum()
    b=sum(k[i+r]*np.roll(a,i,1) for i in range(-r,r+1)); return sum(k[i+r]*np.roll(b,i,2) for i in range(-r,r+1))
ref=fr(f'{sys.argv[1]}_{sys.argv[2]}'); T=sys.argv[3:]; X=[fr(f'{t}_{sys.argv[2]}') for t in T]; best={t:None for t in T}
for s in(0,.6,.9,1.2,1.6):
    r=g(ref,s)
    for t,x in zip(T,X):
        n=min(len(x),len(r)); e=x[:n]-r[:n]; er=np.abs(e).mean(); d=np.abs(np.diff(e,axis=0)).mean(0)
        if best[t] is None or d.mean()<best[t][0]: best[t]=(d.mean(),np.sort(d.ravel())[-d.size//10:].mean(),s,er)
print(sys.argv[2].ljust(7),' | '.join(f'{t} {b[0]:.2f}/{b[1]:.2f} soft {b[2]} err {b[3]:.2f}' for t,b in best.items()),flush=True)
