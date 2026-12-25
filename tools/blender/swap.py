"""Replace models inside an existing engine pack: swap.py pack.agp a.part b.part ... (keeps everything else as it is)"""
import sys, struct, pickle
def read(path):
    d=open(path,'rb').read(); assert d[:4]==b'AGP2'; n,vl,_=struct.unpack_from('<III',d,4); o=16; H=[]
    for _ in range(n): nm=d[o:o+16].rstrip(b'\0').decode(); nv,ni,*b=struct.unpack_from('<II6f',d,o+16); H.append((nm,nv,ni,b)); o+=48
    v=o; i=o+vl; P=[]
    for nm,nv,ni,b in H: P.append((nm,d[v:v+nv*32],d[i:i+ni*4],b[:3],b[3:])); v+=nv*32; i+=ni*4
    assert i==len(d); return P
if __name__=='__main__':
    P=read(sys.argv[1]); new={q[0]:q for f in sys.argv[2:] for q in pickle.load(open(f,'rb'))}
    for nm in new: assert any(p[0]==nm for p in P),nm
    P=[new.get(p[0],p) for p in P]; vb=b''.join(q[1] for q in P)
    with open(sys.argv[1],'wb') as f:
        f.write(b'AGP2'+struct.pack('<III',len(P),len(vb),0))
        for n,v,i,lo,hi in P: f.write(n.encode().ljust(16,b'\0')+struct.pack('<II6f',len(v)//32,len(i)//4,*map(float,lo),*map(float,hi)))
        f.write(vb); [f.write(q[2]) for q in P]
    print('swapped',sorted(new),'of',[p[0] for p in P])
