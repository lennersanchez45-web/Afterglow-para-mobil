import json,os,sys,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); D=os.path.join(HERE,'../../target/engines/'); os.makedirs(D,exist_ok=True)   # results; the measurements are in data/
G=30*2**(np.arange(0,110)/12.)   # response grid, 12 steps an octave, 30 Hz .. 16 kHz
def load(names): 
    r=[]
    for k,n in enumerate(names):
        for t in json.load(open((D if n.startswith('syn_') else HERE+'/data/')+n+'.json')): t['src']=k; r.append(t)
    return r
def fit(rows,cyl,H=64,lam=6.,mu=.6):
    # A(h,r)=E[load](h)+F[src](f)+c(row), least squares with a smooth F
    ng=len(G); ns=max(t['src'] for t in rows)+1; nE=H*2; nF=ng*ns; nc=len(rows); n=nE+nF+nc
    A=[];b=[]
    def row(ix,v,w,y): a=np.zeros(n); a[ix]=np.array(v)*w; A.append(a); b.append(y*w)
    for i,t in enumerate(rows):
        w0=min(1.,t['n']/20.)**.5
        for h in range(1,H+1):
            f=h*t['rpm']/120
            if f<35 or f>7000 or t['a'][h-1]<-70: continue
            snr=t['a'][h-1]-t['f'][h-1]-3*0; w=w0*(1. if snr>4 else .35); p=np.log2(f/30)*12; k=int(p); q=p-k
            if k+1>=ng: continue
            row([ (0 if t['on'] else H)+h-1, nE+t['src']*ng+k, nE+t['src']*ng+k+1, nE+nF+i],[1,1-q,q,1],w,t['a'][h-1])
    for s in range(ns):
        for k in range(1,ng-1): row([nE+s*ng+k-1,nE+s*ng+k,nE+s*ng+k+1],[1,-2,1],lam,0)
        for k in range(ng): row([nE+s*ng+k],[1],.05,0)
    # the engine's own pulse falls gently with order
    for L in(0,H):
        for h in range(1,H+1): row([L+h-1],[1],mu*(.4 if h%cyl==0 else .25),-(6. if h%cyl==0 else 16.)-9*np.log2(max(h,cyl)/cyl))
        for h in range(1,H+1): row([h-1,H+h-1],[1,-1],.5,0) if L==0 else None
    for i in range(nc): row([nE+nF+i],[1],.05,0)
    x=np.linalg.lstsq(np.array(A),np.array(b),rcond=None)[0]
    return x[:H],x[H:nE],x[nE:nE+nF].reshape(ns,ng),x[nE+nF:]
S={'sr20':(['silvia','sx'],4),'4age':(['miata'],4),'2jz':(['is300'],6),'13b':(['rx7'],4),'rb26':(['r34','gtr2','hks'],6)}
if __name__=='__main__':
    for k,(names,cyl) in S.items():
        R=load(names); Eo,Ef,F,c=fit(R,cyl); res=[]
        for i,t in enumerate(R):
            for h in range(1,33):
                f=h*t['rpm']/120
                if f<35 or f>4000: continue
                p=np.log2(f/30)*12;j=int(p);q=p-j; res.append(t['a'][h-1]-((Eo if t['on'] else Ef)[h-1]+F[t['src']][j]*(1-q)+F[t['src']][j+1]*q+c[i]))
        print(k,'resid rms %.1f dB'%np.std(res)); m=Eo.max()
        print('  on ',' '.join('%d'%round(v-m) for v in Eo[:36])); print('  off',' '.join('%d'%round(v-m) for v in Ef[:36]))
        for s in range(len(names)): print('  F %s'%names[s],' '.join('%d:%d'%(G[j],F[s][j]-F[s].max()) for j in range(0,96,6)))
        np.savez(D+k+'.npz',Eo=Eo,Ef=Ef,F=F)
