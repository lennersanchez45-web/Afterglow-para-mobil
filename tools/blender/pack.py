"""Join .part files into one engine pack (run with Blender's own python): pack.py out.agp a.part b.part ..."""
import sys, struct, pickle
P=sum([pickle.load(open(f,'rb')) for f in sys.argv[2:]],[]); vb=b''.join(q[1] for q in P)
with open(sys.argv[1],'wb') as f:
    f.write(b'AGP2'+struct.pack('<III',len(P),len(vb),0))
    for n,v,i,lo,hi in P: f.write(n.encode().ljust(16,b'\0')+struct.pack('<II6f',len(v)//32,len(i)//4,*map(float,lo),*map(float,hi)))
    f.write(vb); [f.write(q[2]) for q in P]
print('PACK',len(P),'meshes',f'{(len(vb)+sum(len(q[2]) for q in P))/1e6:.1f} MB')
