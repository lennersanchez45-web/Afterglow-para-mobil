# lum.py scene box tags: mean brightness of a region in each frame; a flash is a frame far from the mean of its two neighbours
import sys,subprocess,numpy as np
import os; S=os.environ.get('WORK',os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../target/flicker'))+'/'; w,h,x,y=map(int,sys.argv[2].split(','))
for t in sys.argv[3:]:
    r=subprocess.run(['ffmpeg','-v','error','-i',S+f'fl/{t}_{sys.argv[1]}.mp4','-vf',f'crop={w}:{h}:{x}:{y},format=gray','-f','rawvideo','-'],capture_output=True).stdout
    a=np.frombuffer(r,np.uint8).reshape(-1,h,w).astype(np.float32).mean((1,2)); f=np.abs(a[1:-1]-(a[2:]+a[:-2])/2)
    print(sys.argv[1],t,'flash mean %.2f worst %.2f |'%(f.mean(),f.max()),' '.join('%.1f'%v for v in a))
