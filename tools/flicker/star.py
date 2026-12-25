# star.py names: sta.py for the road; frozen scene; how much each pixel swings over time (mean, worst tenth), and distance of the time average to frame-by-frame
import sys,subprocess,numpy as np
import os; S=os.environ.get('WORK',os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../target/flicker'))+'/'; w,h=3024,1720
for n in sys.argv[1:]:
    r=subprocess.run(['ffmpeg','-v','error','-i',S+f'fl/{n}.mp4','-vf','crop=1512:560:1512:1150,format=gray','-f','rawvideo','-'],capture_output=True).stdout
    a=np.frombuffer(r,np.uint8).reshape(-1,560,1512).astype(np.float32); d=np.abs(np.diff(a,axis=0)).mean(0); g=np.abs(np.diff(a.mean(0),axis=1)).mean()
    print(f'{n:22s} step {d.mean():.3f} worst {np.sort(d.ravel())[-d.size//10:].mean():.2f} sharp {g:.2f}',flush=True)
