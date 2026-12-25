# voices.py: writes crates/audio/src/voices.rs from the measurements; run fit.py first
from fit import *
lg=np.log2
def F_of(k): return np.load(D+k+'.npz')['F']
def norm(F): i=(G>150)&(G<3000); return F-np.log10(np.mean(10**(F[i]/10)))*10
def sm(F,n): 
    k=np.hanning(n+2)[1:-1]; k/=k.sum(); return np.convolve(np.pad(F,n//2,'edge'),k,'valid')[:len(F)]
def finish(F,air=0.):
    F=norm(F).copy(); i=np.searchsorted(G,115); ref=np.mean(F[(G>115)&(G<420)])
    for j in range(len(G)):
        t=np.clip(lg(G[j]/95)/lg(180/95),0,1); low=ref+4.5-(0 if G[j]>42 else 9*lg(42/G[j]))
        F[j]=low*(1-t)+F[j]*t
    a=np.searchsorted(G,5200)
    for j in range(a,len(G)): F[j]=F[a-1]-11*lg(G[j]/5200)
    F+=air*np.clip(lg(G/900.)/2.2,0,1)
    # a microphone at arm's length and a small speaker both lose the weight an exhaust has in the open: give it back below 500 Hz, ease the top
    x=lg(G/140.); F=F+(6.5*np.clip(1-x/1.3,0,1)+7.*np.clip(1-lg(np.maximum(G,520.)/520.)/1.3,0,1))*np.clip(1-lg(70/G)/1.5,0,1)-1.6*np.clip(lg(G/1300.),0,9)
    return sm(F,5)
W={'sr20':lambda:(.6*norm(F_of('sr20')[0])+.4*norm(F_of('sr20')[1]),4,['silvia','sx'],2),
   '4age':lambda:(norm(F_of('4age')[0]),4,['miata'],1),
   '2jz':lambda:(.5*norm(F_of('2jz')[0])+.3*norm(F_of('rb26')[2])+.2*norm(F_of('13b')[0]),6,['is300'],3),
   '1jz':lambda:(np.roll(.45*norm(F_of('2jz')[0])+.2*norm(F_of('rb26')[1])+.35*norm(F_of('sr20')[1]),2),6,['is300'],5),
   '13b':lambda:(norm(F_of('13b')[0]),4,['rx7'],1),
   'rb26':lambda:(.45*norm(F_of('rb26')[0])+.3*norm(F_of('rb26')[1])+.25*norm(F_of('rb26')[2]),6,['r34','gtr2','hks'],3)}
OUT={}
for k,mk in W.items():
    F,cyl,names,air=mk(); Fin=finish(F,air); src=[norm(x) for x in F_of({'1jz':'2jz'}.get(k,k))]
    E={}
    for on in(1,0):
        rows=[t for t in load(names) if t['on']==on and t['rpm']>(2200 if k!='4age' else 1700)]; H=80; num=np.zeros(H);den=np.zeros(H)
        lev=[]
        for t in rows:   # level of the ignition order and its multiples sets the row's offset
            v=[]
            for h in range(cyl,cyl*5+1,cyl):
                f=h*t['rpm']/120
                if 100<f<4000: v.append(10**((t['a'][h-1]-np.interp(lg(f),lg(G),src[t['src']]))/10)*1.)
            c=10*np.log10(np.sum(v)+1e-9)
            for h in range(1,H+1):
                f=h*t['rpm']/120
                if f<100 or f>6500 or t['a'][h-1]<-75: continue
                w=t['n']**.5; num[h-1]+=w*(t['a'][h-1]-np.interp(lg(f),lg(G),src[t['src']])-c); den[h-1]+=w
        e=np.where(den>0,num/np.maximum(den,1e-9),np.nan); prior={1:-24,2:-15,3:-20}
        for h in range(1,H+1):
            if np.isnan(e[h-1]): e[h-1]=prior.get(h,-24)
        if cyl==4: e[0]=min(e[0],-22); e[2]=min(e[2],-15)
        else: e[0]=min(e[0],-20); e[1]=min(e[1],-15); e[3]=min(e[3],-16)
        if k=='13b': e[1]=min(e[1],-3.5); e[0]=min(e[0],-26)
        e[0]=max(e[0],-15); e[1]=max(e[1],-9 if cyl==4 else -11)   # the lope of the crank itself
        if k=='1jz': e[2]+=5; e[8]+=3   # two turbos on three cylinders each: a stronger one-and-a-half order
        b=[h for h in range(1,H+1) if h%cyl==0]
        for h in range(41,H+1): e[h-1]=min(e[h-1],e[(h-1)%cyl+40-(40%cyl)-cyl]-10*lg(h/40))
        E[on]=np.maximum(e-e.max(),-48)
    OUT[k]=(E[1],E[0],Fin-Fin.max(),cyl)
    print(k,'\n on ',' '.join('%d'%v for v in E[1][:32]),'\n off',' '.join('%d'%v for v in E[0][:32]),'\n F  ',' '.join('%d:%d'%(G[j],Fin[j]-Fin.max()) for j in range(0,110,5)))
def arr(v,n): return '['+', '.join('%d'%round(-2*x) for x in v[:n])+']'
s='''//! How strong every half order of the crank is, and how each exhaust answers, for the six engines. Fitted offline
//! from measurements of real engines of these kinds; the sound itself is made in `engine.rs`.

pub struct Voice {
    /// Ignitions per four-stroke cycle; which bank of the exhaust each half order leans on follows from the tables.
    pub fires: usize,
    /// Half orders 1.. of the crank with the throttle open and shut, in half decibels below the strongest.
    pub on: [u8; 80], pub off: [u8; 80],
    /// The exhaust's answer from 30 Hz up, twelve steps an octave, in half decibels below its peak.
    pub pipe: [u8; 110],
}
pub const VOICES: [Voice; 6] = [
'''
for k in ['sr20','4age','2jz','1jz','13b','rb26']:
    a,b,F,c=OUT[k]; s+='    // %s\n    Voice { fires: %d,\n        on: %s,\n        off: %s,\n        pipe: %s },\n'%({'sr20':'turbo four','4age':'twin-cam four','2jz':'big turbo six','1jz':'twin-turbo six','13b':'twin rotor','rb26':'racing twin-turbo six'}[k],c,arr(a,80),arr(b,80),arr(F,110))
open(os.path.join(HERE,'../../crates/audio/src/voices.rs') if len(sys.argv)<2 else sys.argv[1],'w').write(s+'];\n')
