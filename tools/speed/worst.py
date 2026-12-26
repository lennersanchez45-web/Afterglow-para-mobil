# worst.py folder scene out.png: before, after and ten times the difference around the spot that changed most
import sys,subprocess,numpy as np
sys.argv,av=sys.argv[:1]+[sys.argv[1]],sys.argv
import importlib.util
sp=importlib.util.spec_from_file_location('same',av[0].replace('worst','same'));m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
o,n,out=av[1:4];a,b=m.rd(f'{o}/{n}-a.png'),m.rd(f'{o}/{n}-b.png');s=np.abs(m.small(a,16)-m.small(b,16)).max(2);y,x=np.unravel_index(s.argmax(),s.shape)
H,W=210,320;y=min(max(y*16-H//2,0),a.shape[0]-H);x=min(max(x*16-W//2,0),a.shape[1]-W);c=lambda i:i[y:y+H,x:x+W]
r=np.concatenate([c(a),c(b),np.clip(np.abs(c(a)-c(b))*10,0,255)],1).astype(np.uint8);print('at',x,y)
subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W*3}x{H}','-i','-','-vf','scale=iw*2:-1:flags=neighbor',out],input=r.tobytes())
