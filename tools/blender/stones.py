"""Road stones: crushed aggregate set in bitumen, drawn from scratch and added to assets/tex.agt as surface layer 12.
One tile is 1.05 m, so a pixel is a millimetre. Needs numpy and ffmpeg: stones.py path/to/tex.agt"""
import subprocess, struct, sys, numpy as np
W=1024; R=np.random.default_rng(7)
def jpg(a,q,sub='yuvj444p'):
    a=np.clip(a+.5,0,255).astype(np.uint8); return subprocess.run(['ffmpeg','-nostdin','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{W}','-i','-','-pix_fmt',sub,'-q:v',str(q),'-f','mjpeg','-'],input=a.tobytes(),capture_output=True,check=True).stdout
def blur(a,s):
    f=np.exp(-.5*(np.fft.fftfreq(W)*2*np.pi*s)**2); return np.fft.ifft2(np.fft.fft2(a)*f[:,None]*f[None,:]).real
def noise(s,seed):
    n=blur(np.random.default_rng(seed).standard_normal((W,W)),s); return n/n.std()
def packed(n,seed,wob):
    """Voronoi cells of n x n jittered points: distance to the border, cell number, offset from its centre."""
    r=np.random.default_rng(seed); c=W/n; P=(np.stack(np.meshgrid(np.arange(n),np.arange(n)),-1)+.5+(r.random((n,n,2))-.5)*.92)*c; big=r.uniform(-.35,.35,(n,n))*c
    y,x=np.mgrid[0:W,0:W].astype(np.float32); x=x+.5+wob*noise(3,seed+1); y=y+.5+wob*noise(3,seed+2); gx=np.floor(x/c).astype(int); gy=np.floor(y/c).astype(int)
    d1=np.full((W,W),1e9); d2=d1.copy(); who=np.zeros((W,W),int); ox=np.zeros((W,W)); oy=ox.copy()
    for j in range(-2,3):
        for i in range(-2,3):
            a,b=(gx+i),(gy+j); q=P[b%n,a%n]; dx=x-(q[...,0]+(a-a%n)*c); dy=y-(q[...,1]+(b-b%n)*c); d=np.hypot(dx,dy)-big[b%n,a%n]; m=d<d1
            d2=np.where(m,d1,np.minimum(d2,d)); d1=np.where(m,d,d1); who=np.where(m,(b%n)*n+a%n,who); ox=np.where(m,dx,ox); oy=np.where(m,dy,oy)
    return (d2-d1)*.5,who,ox,oy
def stones(n,seed,keep,wob,edge,lean):
    e,w,ox,oy=packed(n,seed,wob); r=np.random.default_rng(seed+9); q=n*n; top=r.uniform(.45,1.,q); top[r.random(q)>keep]=0
    tx,ty=r.normal(0,lean,q),r.normal(0,lean,q); body=np.clip(e/edge,0,1); body=1-(1-body)**2.2
    return body*(top[w]+np.where(top[w]>0,ox*tx[w]+oy*ty[w],0)).clip(0),w,(body>.35)&(top[w]>0)
a,wa,ma=stones(74,3,.72,1.3,3.2,.028); b,wb,mb=stones(150,5,.66,.8,1.9,.045)
h=np.maximum(a*3.0,b*1.5)+.22*noise(1.1,31)+.35*noise(40,32); h=blur(h,.75)                                  # millimetres
gx=(np.roll(h,-1,1)-np.roll(h,1,1))/2; gy=(np.roll(h,-1,0)-np.roll(h,1,0))/2; k=.62
nr=np.stack([127.5-np.clip(gx*k,-1,1)*127.5,127.5-np.clip(gy*k,-1,1)*127.5],-1)
r=np.random.default_rng(77); shade=r.lognormal(0,.38,74*74)*.17; warm=r.normal(0,.05,74*74); sb=r.lognormal(0,.42,150*150)*.15
use=np.where((a*3.0>=b*1.5)&ma,1,np.where(mb,2,0)); col=np.full((W,W,3),.052); s=np.where(use==1,shade[wa],sb[wb]); t=np.where(use==1,warm[wa],0)
st=np.stack([s*(1+t),s,s*(1-t)],-1); m=blur((use>0).astype(float),.6)[...,None]; col=col*(1-m)+st*m; col*=(1+.10*noise(.9,41)+.05*noise(14,42))[...,None]; col=np.clip(col,.012,.8)
ao=np.clip(1-.42*np.clip(blur(h,5)-h,0,2)-.20*np.clip(blur(h,1.8)-h,0,2),.18,1); rough=np.where(use>0,.62,.80)+.05*noise(1.5,43)
lo,hi=np.percentile(h,(1,99)); hh=np.clip((h-lo)/(hi-lo),0,1); print('mean linear',col.mean((0,1)).round(3),'slope',np.hypot(gx,gy).mean().round(2),'height',hh.mean().round(2))
js=[jpg(255*col**(1/2.2),4,'yuvj420p'),jpg(np.dstack([nr,255*np.clip(rough,0,1)]),4),jpg(np.dstack([hh*255,ao*255,hh*0]),6,'yuvj420p')]
p=sys.argv[1]; d=open(p,'rb').read(); n=struct.unpack('<I',d[4:8])[0]; H=[struct.unpack('<5I',d[8+i*20:28+i*20]) for i in range(n)]; at=8+n*20; L=[]
for q in H: L.append((q[0],q[1],[d[at:at+q[2]],d[at+q[2]:at+q[2]+q[3]],d[at+q[2]+q[3]:at+sum(q[2:])]])); at+=sum(q[2:])
f=[q for q in L if q[0]==0][:12]; o=[q for q in L if q[0]!=0]; L=f+[(0,W,js)]+o
open(p,'wb').write(b'AGT1'+struct.pack('<I',len(L))+b''.join(struct.pack('<5I',q[0],q[1],*map(len,q[2])) for q in L)+b''.join(j for q in L for j in q[2])); print(len(L),'layers, +%.0f KB'%(sum(map(len,js))/1e3))
if len(sys.argv)>2: [open(f'{sys.argv[2]}_{i}.jpg','wb').write(j) for i,j in enumerate(js)]
