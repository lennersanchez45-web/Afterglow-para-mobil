"""Packs scanned surfaces and the foliage atlas into assets/tex.agt. Run with Blender's Python (numpy) and ffmpeg on the path.
File: "AGT1", u32 count, then per layer: u32 kind (0 surface, 1 foliage), u32 size, 3 x u32 jpeg length; then all jpegs in order.
Surface jpegs: albedo | normal.xy + roughness | height + occlusion. Foliage: albedo | normal.xy + alpha | (empty)."""
import subprocess, struct, sys, os, numpy as np
H=os.path.dirname(os.path.abspath(__file__)); SC=H+'/../scans/'; ATL=sys.argv[1]
SURF=['asphalt_04','rock_face_03','withered_grass','concrete_wall_007','pine_bark','forest_leaves_02','aerial_grass_rock','coast_sand_rocks_02','japanese_stone_wall','gravelly_sand','aerial_rocks_02','forest_leaves_03']
def rd(p,w,ch=3):
    f={3:'rgb24',4:'rgba'}[ch]; b=subprocess.run(['ffmpeg','-nostdin','-v','error','-i',p,'-vf',f'scale={w}:{w}:flags=lanczos','-f','rawvideo','-pix_fmt',f,'-'],capture_output=True,check=True).stdout; return np.frombuffer(b,np.uint8).reshape(w,w,ch).astype(np.float32)
def jpg(a,q,sub='yuvj444p'):
    a=np.clip(a+.5,0,255).astype(np.uint8); return subprocess.run(['ffmpeg','-nostdin','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{a.shape[1]}x{a.shape[0]}','-i','-','-pix_fmt',sub,'-q:v',str(q),'-f','mjpeg','-'],input=a.tobytes(),capture_output=True,check=True).stdout
def bleed(rgb,a):
    """Push leaf colour outwards so mips never pick up black."""
    lv=[(rgb*a[...,None],a)]
    while lv[-1][1].shape[0]>1: c,w=lv[-1]; f=lambda x:(x[::2,::2]+x[1::2,::2]+x[::2,1::2]+x[1::2,1::2])/4; lv.append((f(c),f(w)))
    c,w=lv[-1]; out=c/np.maximum(w,1e-6)[...,None]
    for c,w in lv[-2::-1]: up=out.repeat(2,0).repeat(2,1); k=np.clip(w*4,0,1)[...,None]; out=up*(1-k)+(c/np.maximum(w,1e-6)[...,None])*k
    return out
head=[];blob=[]
def add(kind,size,js): head.append(struct.pack('<5I',kind,size,*[len(j) for j in js])); blob.extend(js)
for n in SURF:
    d,g,m,h=[rd(f'{SC}surface/{n}_{k}.jpg',1024) for k in('Diffuse','nor_gl','arm','Displacement')]; lo,hi=np.percentile(h[...,0],(1,99)); h=np.clip((h[...,0]-lo)/(hi-lo+1e-3),0,1)*255
    print(f'{n:22} mean linear',np.round(((d/255)**2.2).mean((0,1)),3),'rough %.2f'%(m[...,1].mean()/255)); add(0,1024,[jpg(d,4,'yuvj420p'),jpg(np.stack([g[...,0],255-g[...,1],m[...,1]],-1),4),jpg(np.stack([h,m[...,0],h*0],-1),6,'yuvj420p')])
n=0
while os.path.exists(f'{ATL}/{n:02d}_rgb.png'):
    c=rd(f'{ATL}/{n:02d}_rgb.png',512,4); q=rd(f'{ATL}/{n:02d}_nrm.png',512,4); a=c[...,3]/255; rgb=bleed(c[...,:3],a); nr=bleed(q[...,:3],a); lin=((c[...,:3]/255)**2.2)[a>.5].mean(0); print(f'leaf {n:02d} cover {a.mean():.2f} linear',np.round(lin,3)); add(1,512,[jpg(rgb,4,'yuvj420p'),jpg(np.stack([nr[...,0],nr[...,1],a*255],-1),4),b'']); n+=1
out=H+'/../../assets/tex.agt'; open(out,'wb').write(b'AGT1'+struct.pack('<I',len(head))+b''.join(head)+b''.join(blob)); print(len(head),'layers %.1f MB'%(os.path.getsize(out)/1e6))
