# cmp.py [engine..]: the game's engines (target/engines/syn_N.json, measured with snd.html) against the real ones
from fit import *
from fit import load
P=[('silvia','sx'),('miata',),('is300',),('is300',),('rx7',),('r34','gtr2','hks')]; N=['sr20','4age','2jz','1jz','13b','rb26']; C=[4,4,6,6,4,6]
fr=np.array([200,400,800,1600,3200,5000]); Z=31.5*2**(np.arange(33)/4.)
def hnr(R,c):
    a=[[] for _ in fr]; st=c//2 if c==6 else 2
    for t in R:
        for h in range(st,80,st):
            f=h*t['rpm']/120; j=int(np.argmin(abs(np.log(fr/f))))
            if abs(np.log2(fr[j]/f))<.4: a[j].append(t['a'][h-1]-t['f'][h-1])
    return ' '.join('%4.0f'%np.mean(x) if x else '   -' for x in a)
def prof(R,c,lo,hi):
    v=np.array([t['a'][:28] for t in R if t['on'] and lo<t['rpm']<hi]); 
    if len(v)==0: return None
    m=v.mean(0); return m-m.max()
for i,k in enumerate(N):
    if len(sys.argv)>1 and k not in sys.argv[1:]: continue
    s=load(['syn_%d'%i]); r=[t for t in load(P[i]) if t['on']]
    print('==',k,'tone/floor real',hnr([t for t in r if t['rpm']>3000],C[i]),'| synth',hnr([t for t in s if t['rpm']>3000],C[i]))
    for lo,hi in((2600,4200),(4500,6500)):
        a,b=prof(r,C[i],lo,hi),prof(s,C[i],lo,hi)
        if a is None: continue
        print(' %d real '%lo,' '.join('%3d'%v for v in a)); print('     synth',' '.join('%3d'%v for v in b))
    zr=np.mean([t['z'] for t in r if t['rpm']>4000],0); zs=np.mean([t['z'] for t in s if t['rpm']>4000],0)
    zr=(zr[::2]+zr[np.minimum(np.arange(0,33,2)+1,32)])/2; zs=(zs[::2]+zs[np.minimum(np.arange(0,33,2)+1,32)])/2
    print('  Hz        ',' '.join('%4d'%f for f in Z[::2])); print('  real      ',' '.join('%4d'%v for v in zr-zr[4:14].max())); print('  synth     ',' '.join('%4d'%v for v in zs-zs[4:14].max()))
