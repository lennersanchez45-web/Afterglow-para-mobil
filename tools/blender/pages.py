"""Adds the city artwork to assets/tex.agt as kind 2 layers. pages.py <tex.agt> <art dir>   (run with Blender's Python)"""
import sys, struct, subprocess
T,A=sys.argv[1:3]; b=open(T,'rb').read(); n,=struct.unpack('<I',b[4:8]); at=8+20*n; L=[]
for i in range(n):
    k,s,*l=struct.unpack('<5I',b[8+20*i:28+20*i]); j=[]
    for q in l: j.append(b[at:at+q]); at+=q
    if k!=2: L.append((k,s,j))
for p in range(5): L.append((2,1024,[subprocess.run(['ffmpeg','-nostdin','-v','error','-i',f'{A}/p{p}.png','-pix_fmt','yuvj444p','-q:v','4','-f','mjpeg','-'],capture_output=True,check=True).stdout,b'',b'']))
open(T,'wb').write(b'AGT1'+struct.pack('<I',len(L))+b''.join(struct.pack('<5I',k,s,*map(len,j)) for k,s,j in L)+b''.join(x for _,_,j in L for x in j)); print(len(L),'layers')
