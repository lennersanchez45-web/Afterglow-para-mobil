"""Put the driver's three baked pages into assets/tex.agt as surface layers 13-15: dtex.py <work folder> path/to/tex.agt. Needs numpy and ffmpeg."""
import sys, struct, pickle, subprocess, numpy as np
def jpg(a,q,sub='yuvj444p'): a=np.clip(a+.5,0,255).astype(np.uint8); return subprocess.run(['ffmpeg','-nostdin','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{a.shape[1]}x{a.shape[0]}','-i','-','-pix_fmt',sub,'-q:v',str(q),'-f','mjpeg','-'],input=a.tobytes(),capture_output=True,check=True).stdout
new=[]
for k in range(3):
    _,g,_=pickle.load(open(f'{sys.argv[1]}/page{k}.pkl','rb')); g={q:np.nan_to_num(v) for q,v in g.items()}
    new.append((0,1024,[jpg(255*np.sqrt(np.clip(g['c'],0,1)),3),jpg(np.dstack([127.5+127.5*g['n'],255*g['r']]),2),jpg(np.dstack([g['a'],g['ao'],g['a']*0])*255,4)]))
p=sys.argv[2]; d=open(p,'rb').read(); n=struct.unpack('<I',d[4:8])[0]; H=[struct.unpack('<5I',d[8+i*20:28+i*20]) for i in range(n)]; at=8+n*20; L=[]
for q in H: L.append((q[0],q[1],[d[at:at+q[2]],d[at+q[2]:at+q[2]+q[3]],d[at+q[2]+q[3]:at+sum(q[2:])]])); at+=sum(q[2:])
f=[q for q in L if q[0]==0][:13]; assert len(f)==13; L=f+new+[q for q in L if q[0]!=0]
open(p,'wb').write(b'AGT1'+struct.pack('<I',len(L))+b''.join(struct.pack('<5I',q[0],q[1],*map(len,q[2])) for q in L)+b''.join(j for q in L for j in q[2])); print('TEX',len(L),'layers, driver %.0f KB'%(sum(len(j) for q in new for j in q[2])/1e3))
