import sys,subprocess,numpy as np
o=sys.argv[1]
def rd(f):
    w,h=map(int,subprocess.run(['ffprobe','-v','error','-show_entries','stream=width,height','-of','csv=p=0',f],capture_output=True,text=True).stdout.strip().split(',')[:2])
    return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout,np.uint8).reshape(h,w,3).astype(np.float32)
def small(x,k=4):h,w=x.shape[0]//k*k,x.shape[1]//k*k;return x[:h,:w].reshape(h//k,k,w//k,k,3).mean((1,3))
for n in sys.argv[2:]:
    a,b=rd(f'{o}/{n}-a.png'),rd(f'{o}/{n}-b.png');d=a-b;s=small(a)-small(b)
    lap=lambda x:np.abs(4*x[1:-1,1:-1]-x[:-2,1:-1]-x[2:,1:-1]-x[1:-1,:-2]-x[1:-1,2:]).mean()
    print(f'{n:8} pixel diff {np.abs(d).mean():.2f}  4x4 blocks: mean {np.abs(s).mean():.2f} 99.9% {np.quantile(np.abs(s).max(2),.999):.1f} worst {np.abs(s).max():.0f}  brightness {a.mean():.2f}->{b.mean():.2f}  detail {lap(a):.2f}->{lap(b):.2f}')
