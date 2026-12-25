import os
"""Car bodies drawn the way a car is drawn: a side, a top, a nose and a tail surface, each smooth in itself, meeting in rounded edges, with
bumpers that stand proud of the body and a cabin set on top. Everything is one function that is zero on the skin, so the exact direction of
the surface is known everywhere. x forward, y to the left, z up, metres."""
import numpy as np
import arches
def _pchip(keys,x):
    k=np.array(sorted(keys),float); X,Y=k[:,0],k[:,1]
    if len(X)==1: return np.full_like(x,Y[0])
    h=np.diff(X); d=np.diff(Y)/h; m=np.zeros(len(X)); m[0],m[-1]=d[0],d[-1]
    for i in range(1,len(X)-1): m[i]=0 if d[i-1]*d[i]<=0 else (h[i]+h[i-1])*3/((2*h[i]+h[i-1])/d[i-1]+(h[i]+2*h[i-1])/d[i])
    i=np.clip(np.searchsorted(X,x)-1,0,len(h)-1); t=(x-X[i])/h[i]; y=(2*t**3-3*t**2+1)*Y[i]+(t**3-2*t**2+t)*h[i]*m[i]+(-2*t**3+3*t**2)*Y[i+1]+(t**3-t**2)*h[i]*m[i+1]
    return np.where(x<X[0],Y[0]+m[0]*(x-X[0]),np.where(x>X[-1],Y[-1]+m[-1]*(x-X[-1]),y))
class Curve:
    """A smooth curve near the keys: shape-keeping interpolation, softened over `soft` metres, then an exact cubic spline."""
    LO,HI,N=-3.4,3.4,681; _inv=None
    def __init__(s,keys=None,soft=.05,y=None):
        st=(s.HI-s.LO)/(s.N-1); x=np.linspace(s.LO,s.HI,s.N); y=_pchip(keys,x) if y is None else y(x)
        if soft>0:
            k=int(np.ceil(4*soft/st)); g=np.exp(-.5*(np.arange(-k,k+1)*st/soft)**2); g/=g.sum(); y=np.convolve(np.concatenate([y[0]+(y[1]-y[0])*np.arange(-k,0),y,y[-1]+(y[-1]-y[-2])*np.arange(1,k+1)]),g,'valid')
        if Curve._inv is None: A=np.diag(np.full(s.N,4.))+np.diag(np.ones(s.N-1),1)+np.diag(np.ones(s.N-1),-1); Curve._inv=np.linalg.inv(A)
        r=np.zeros(s.N); r[1:-1]=6*(y[2:]-2*y[1:-1]+y[:-2]); s.y=y; s.m=Curve._inv@r; s.st=st
    def __call__(s,x):
        q=(np.asarray(x,float)-s.LO)/s.st; i=np.clip(q.astype(int),0,s.N-2); t=q-i; u=1-t; return u*s.y[i]+t*s.y[i+1]+((u**3-u)*s.m[i]+(t**3-t)*s.m[i+1])/6
def sm(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*t*(t*(t*6-15)+10)
def rmax(a,b,r,p=2.5):
    """The larger of two distances with a rounded edge of radius r, easing in and out of the round without a jump in curvature."""
    r=np.maximum(r,1e-4); u=np.maximum(a+r,0); v=np.maximum(b+r,0); q=np.maximum(u,v)+1e-12; return np.minimum(np.maximum(a,b),-r)+q*((u/q)**p+(v/q)**p)**(1/p)
def rmin(a,b,r): return -rmax(-a,-b,r)
def slope(fn,a,b,c,e=2e-3):
    """Signed distance (nearly) to the surface c = fn(a,b); positive where c is larger."""
    v=fn(a,b); return (c-v)/np.sqrt(1+((fn(a+e,b)-v)/e)**2+((fn(a,b+e)-v)/e)**2)
class Rows:
    """Rows of curves stacked by height, blended smoothly in between."""
    def __init__(s,zs,soft): s.zs=zs; s.h=[Curve(soft=soft,y=(lambda k:(lambda x: np.interp(x,zs,np.eye(len(zs))[k])))(k)) for k in range(len(zs))]
    def __call__(s,z,vals): return sum(h(z)*v for h,v in zip(s.h,vals))
class Form:
    def __init__(s,d):
        s.d=d; q=d['form']; s.q=q; FX,RX=d['ax'][:2]; s.FX,s.RX=FX,RX; s.ar=arches.pair(q.get('arch_k',3),(FX,RX)); C=lambda k,soft=.07: Curve(q[k],soft)
        s.W=C('plan',.10); s.ze=C('edge',.09); s.zt=C('top',.09); f0,f1=q.get('ends_low',(d['zb0'],d['zb0'])); z0=q['line'][1] if 'line' in q else d['zb0']; s.mono=bool(q.get('mono')); s.shift=lambda x: q['bow'][0]*sm(-.3,.4,x)*sm(1.95,1.45,x)
        if s.mono: s.zt=C('top',.045); e_=C('edge',.045); s.ze=Curve(soft=0,y=lambda x: e_(x+s.shift(x)*(s.W(x)/.62)**2.2*.9)); s.rz=e_   # one-box body: screen, roof and bonnet are one surface, bowed in plan
        s.zb=Curve(soft=.03,y=lambda x: z0+(f0-z0)*sm(FX+.12,FX+.56,x)+(q.get('flank_low',f1)-z0)*sm(RX-.05,RX-.34,x)+(f1-q.get('flank_low',f1))*sm(RX-.36,RX-.92,x)); zz,I=zip(*q['sect']); s.sr=Rows(zz,.045); s.si=[Curve([(RX-.5,v[2]),(0,v[1]),(FX+.4,v[0])],.25) if isinstance(v,tuple) else Curve([(0,v),(1,v)],0) for v in I]
        s.ends={}
        for k in('nose','tail'): z,x,b,n=zip(*q[k]); s.ends[k]=(Rows(z,.030),x,b,n,q.get(k+'_step',[]))
        s.pw=Curve(q.get('cross',[(-1,3.),(1,3.)]),.2); s.rs=Curve(q['r_edge'],.10); s.ye=Curve(soft=.03,y=lambda x: s.side(x,s.ze(x)))
        P=q['roof']; s.H=Curve(soft=.014,y=lambda x: np.where(x<P[0,0],P[0,1]+(x-P[0,0])*(P[3,1]-P[0,1])/(P[3,0]-P[0,0]),np.where(x>P[-1,0],P[-1,1]+(x-P[-1,0])*(P[-1,1]-P[-4,1])/(P[-1,0]-P[-4,0]),np.interp(x,P[:,0],P[:,1]))))
        # front bumper: folds that run round the corner (u = way round the bumper from the middle) and shallow pockets drawn in front view
        s.xn=float(s.end('nose',np.zeros(1),np.array([.42]))[0]); r_=q.get('relief') or {}; s.folds=[]; s.pads=[(np.array([(p+(w,))[:3] for p in P],float),o) for P,o,w in r_.get('pads',[])]
        def cut_(P):   # round the corners off the drawn outline
            for _ in range(2): Q=np.roll(P,-1,0); P=np.stack([P*.75+Q*.25,P*.25+Q*.75],1).reshape(-1,3)
            return P
        s.pads=[(cut_(P),o) for P,o in s.pads]
        for P,o in s.pads: P[:,2]=np.maximum(P[:,2],.72*abs(o))   # no wall steeper than about 52 degrees, or the mesh cannot follow it cleanly
        for K in r_.get('folds',[]): a=np.array(K,float); a[:,3]=np.maximum(a[:,3],.72*np.abs(a[:,2])); K=a.tolist(); s.folds.append((a[0,0],a[-1,0],[Curve([(k[0],k[j]) for k in K],.012) for j in(1,2,3)]))
        L=q.get('lip'); s.lipc=(L[0][0],L[-1][0],Curve(L,.03)) if L else None
        s.H=s.zt if s.mono else s.H; s.yb=C('foot',.10); s.yr=C('rail',.10); s.zf,s.zr=q['glass_z']; s.rr=Curve(q['r_rail'],.08); s.ru=Curve(q['r_foot'],.08); s.bf,s.bb=q['bow']; A,B,CC,D=[d['cab'][k][0] for k in 'ABCD']; s.cab=(A,B,CC,D)
    def side(s,x,z):
        d=s.d; q=s.q; y=s.W(x)-s.sr(z,[c(x) for c in s.si]); mid=sm(-1.95,-1.50,x)*sm(1.95,1.5,x); wd=1+2.5*(1-mid)
        zc,sl,dp=d['crease']; ln=zc-sl*x; w=q.get('crease_w',(.012,.024)); y=y-dp*sm(ln-w[0]*wd,ln+w[1]*wd,z)*(1-sm(ln+.05,ln+.20,z))*mid
        if q.get('low'): zc2,dp2=q['low']; y=y+dp2*sm(zc2+.012,zc2-.012,z)*sm(s.RX+.36,s.RX+.46,x)*sm(s.FX-.36,s.FX-.46,x)
        for o,cx,am in zip(s.ar,(s.FX,s.RX),d['arch']):   # the wing swells out towards the edge of its own wheel opening
            e=o.out(x,z); b=1-sm(-.04,.33,e); g=1-sm(.05,.21,e); k=d['blister']; y=y+am*(b*(1-k)+g*k)*sm(1.02,.76,z-.05*(cx<0))
        dn=q.get('fall',0.)*2*sm(s.RX-.76,s.RX+.02,x)   # the bumper's lines sink a little on their way to the wheel
        for z0,out,w,cm,fl in q.get('bump',[]):
            if fl: y=y+out*fl*sm(z0+w,z0-w,z+dn)*sm(s.RX-.12,s.RX-.32,x)
        for z0,out,w in q.get('fbump',[]): y=y+out*sm(z0+w,z0-w,z)*sm(s.RX-.30,s.RX-.60,x)
        return y
    def low(s,x,y):
        """The underside. At the front it follows the measured lower line, which climbs from the wheels to the middle."""
        z=s.zb(x)
        if s.lipc is None: return z
        a,b,c=s.lipc; z0=s.q['line'][1]; return np.where(x>s.FX,z0+(c(np.clip(np.abs(y)+s.xn-x,a,b))-z0)*sm(s.FX+.10,s.FX+.40,x),z)
    def relief(s,x,y,z):
        """How far the front bumper's folds and pockets lift the skin off the plain body."""
        x,y,z=np.broadcast_arrays(x,y,z); h=np.zeros(x.shape); m=(x>s.FX+.16)&(z<.70)&(z>.05)
        if not (s.folds or s.pads) or not m.any(): return h
        X,Y,Z=x[m],y[m],z[m]; H=np.zeros(X.shape); u=Y+s.xn-X
        for a,b,(c,o,w) in s.folds: v=np.clip(u,a,b); z0,w0=c(v),np.maximum(w(v),.003); k=np.sqrt(1+((c(np.clip(v+.004,a,b))-c(np.clip(v-.004,a,b)))/.008)**2); H+=o(v)*sm(w0,-w0,(Z-z0)/k)   # measured square to the line, also where it climbs
        H*=sm(s.FX+.16,s.FX+.24,X); f=sm(s.FX+.30,s.FX+.42,X)
        for P,o in s.pads:
            lo,hi=P[:,:2].min(0)-.08,P[:,:2].max(0)+.08; k=(Y>lo[0])&(Y<hi[0])&(Z>lo[1])&(Z<hi[1])
            if not k.any(): continue
            a,b=Y[k],Z[k]; D=np.full(a.shape,9.); W=np.zeros(a.shape); ins=np.zeros(a.shape,bool)
            for p,q in zip(P,np.roll(P,-1,0)):
                e=q-p; t=np.clip(((a-p[0])*e[0]+(b-p[1])*e[1])/(e[0]**2+e[1]**2+1e-12),0,1); d=np.hypot(a-p[0]-t*e[0],b-p[1]-t*e[1]); n=d<D; D=np.where(n,d,D); W=np.where(n,p[2]+t*e[2],W); ins^=((p[1]>b)!=(q[1]>b))&(a<p[0]+(b-p[1])/(e[1] if abs(e[1])>1e-9 else 1e-9)*e[0])
            H[k]+=o*sm(W,-W,np.where(ins,-D,D))*f[k]
        h[m]=H; return h
    def plain(s,P,n=14):
        """The same place on the body without folds and pockets, moved along the car only, and the direction of the surface there."""
        k=s.folds,s.pads; s.folds,s.pads=[],[]; P=np.array(P,float)
        for _ in range(n): g=s.grad(P)[...,0]; P[...,0]-=np.clip(s(P)/np.where(np.abs(g)<.2,.2,g),-.03,.03)
        N=s.normal(P); s.folds,s.pads=k; return P,N
    def busy(s,P,e=.0015):
        """How steeply the folds and pockets rise at the given points."""
        P=np.asarray(P,float); f=lambda Q: s.relief(Q[...,0],np.abs(Q[...,1]),Q[...,2]); return np.sqrt(sum((f(P+np.eye(3)[k]*e)-f(P-np.eye(3)[k]*e))**2 for k in range(3)))/(2*e)
    def top(s,x,y):
        q=s.q; xq=x+s.shift(x)*(np.abs(y)/.62)**2.2*.9 if s.mono else x; a,b=s.zt(xq),(s.rz if s.mono else s.ze)(xq); u=np.abs(y)/np.maximum(s.ye(x),.3); z=a-(a-b)*np.minimum(u,1.4)**s.pw(x); A=s.cab[0]
        c=s.d['crest']; z=z+c[0]*np.exp(-((np.abs(y)-c[1])/c[2])**2)*sm(A-.15,A+.40,x)*sm(q.get('crest_end',1.95),q.get('crest_end',1.95)-.55,x)
        h=q.get('hood')
        if h: y0,y1,ht,w=h; t=np.clip((x-A)/(1.95-A),0,1); yw=y0+(y1-y0)*t; z=z+ht*sm(yw+w,yw-w,np.abs(y))*sm(A+.05,A+.35,x)*sm(1.95,1.5,x)
        for x0,x1,y1,ht in q.get('dip',[]): z=z-ht*sm(y1+.10,y1-.06,np.abs(y))*sm(x0-.10,x0+.10,x)*sm(x1+.10,x1-.10,x)
        return z
    def end(s,k,y,z):
        R,X,B,N,st=s.ends[k]; u=np.abs(y)/.8; v=R(z,[x-np.sign(x)*b*u**n for x,b,n in zip(X,B,N)]); sg=np.sign(X[0])
        for z0,rise,out,w,fade in st:
            ln=z0+rise*np.minimum(u,1.2)**2; m=sm(ln+w,ln-w,z)
            if k=='tail' and s.q.get('centre'): zt,zb,ya,yb=s.q['centre']; ye=ya+(yb-ya)*np.clip((zt-z)/(zt-zb),0,1); m=np.maximum(m,sm(ye+.022,ye-.022,np.abs(y))*sm(zt+.006,zt-.006,z))   # a flat middle that rises to the boot
            v=v+sg*out*m*(1-fade*np.minimum(u,1)**3)
        if k=='tail':
            for z0,out,w,cm,fl in s.q.get('bump',[]): v=v+sg*out*(1+(cm-1)*np.minimum(u,1.1)**3)*sm(z0+w,z0-w,z)
        return v
    def roof(s,x,y):
        if s.mono: return np.full(np.broadcast(x,y).shape,-9.)
        A,B,C,D=s.cab; u=np.abs(y)/.62; mid=.5*(B+C); xq=x+s.bf*u**2.2*sm(mid,B+.10,x)-s.bb*u**2.2*sm(mid,C-.05,x); return s.H(xq)-s.q.get('dome',.030)*u**2.4*sm(D-.2,C,x)*sm(A,B,x)-.012*u*u
    def glass(s,x,z): t=(z-s.zf)/(s.zr-s.zf); return s.yb(x)+(s.yr(x)-s.yb(x))*t+.016*4*t*(1-t)*(t<1.5)
    def body(s,x,y,z):
        q=s.q; a=slope(s.side,x,z,y); f=slope(lambda b,c: s.end('nose',b,c),y,z,x); r=-slope(lambda b,c: s.end('tail',b,c),y,z,x); rf,rr=q['r_corner']
        g=rmax(a,f,rf[0]+(rf[1]-rf[0])*sm(.35,.62,z)); g=rmax(g,r,rr[0]+(rr[1]-rr[0])*sm(.50,.80,z)); g=rmax(g,slope(s.top,x,y,z),s.rs(x)); return rmax(g-s.relief(x,y,z),s.low(x,y)-z,np.where(x>s.FX,q.get('r_low',.035),.035))
    def green(s,x,y,z): return np.maximum(np.maximum(rmax(slope(s.glass,x,z,y),slope(s.roof,x,y,z),s.rr(x)),.62-z),np.maximum(s.end('tail',y,z)+.03-x,y-s.side(x,z)+.003-.25*sm(-.14,-.02,z-s.ze(x))))   # it ends inside the body
    def __call__(s,P): x,y,z=P[...,0],np.sqrt(P[...,1]**2+1e-10),P[...,2]; return s.body(x,y,z) if s.mono else rmin(s.body(x,y,z),s.green(x,y,z),s.ru(x))
    def grad(s,P,e=3e-4): return np.stack([(s(P+np.eye(3)[k]*e)-s(P-np.eye(3)[k]*e))/(2*e) for k in range(3)],-1)
    def normal(s,P): g=s.grad(np.asarray(P,float)); return g/(np.linalg.norm(g,axis=-1,keepdims=True)+1e-12)
    def snap(s,P,n=9):
        for i in range(n): f=s(P); g=s.grad(P); st=f[...,None]*g/((g*g).sum(-1,keepdims=True)+1e-9); l=np.linalg.norm(st,axis=-1,keepdims=True); P=P-st*np.minimum(1,.03/(l+1e-12))
        return P
    def mesh(s,ns=300,nz=36):
        """A closed box of evenly flowing quads: flanks, ends, top and floor share their edges."""
        if os.environ.get('QUICK'): ns=170
        if s.mono: nz=60
        d=s.d; q_=s.q; A,B,C,D=s.cab; e0=1.30; u=np.linspace(-1,1,ns); XB=np.where(np.abs(u)<=.74,u/.74*e0,0.); E=np.where(np.abs(u)>.74,(np.abs(u)-.74)/.26,0.); E=np.where(u>0,1-(1-E)**1.35,E)   # finer towards the nose, where the bonnet ends in an edge
        n1,n2,n3,n4=6,9,7,13; c=np.concatenate([np.linspace(0,1,n4+1),1+np.linspace(0,1,n3+1)[1:],2+np.linspace(0,1,n2+1)[1:],3+np.linspace(0,1,n1+1)[1:]]); nc=len(c)
        def end_x(k,y,z): return s.end(k,y,z)
        def meet(k,Y,Z,like):   # the station where a line across the car reaches the end surface
            g=1. if k=='nose' else -1.; a=np.full_like(like,1.2); b=np.full_like(like,2.8)
            for _ in range(40): m=.5*(a+b); ins=g*s.end(k,Y(g*m),Z(g*m))>m; a=np.where(ins,m,a); b=np.where(ins,b,m)
            return g*.5*(a+b)
        def corner(k,z):   # where flank and end would meet if the edge were sharp
            return meet(k,lambda x: s.side(x,z),lambda x: z,z)
        def col(x):   # how the lines across the car are spread: roof, header, side glass, shoulder
            ye=s.ye(x); yb=np.minimum(s.yb(x),ye-.02); z=np.full_like(x,s.zr)
            xq=np.clip(x,D-.12,A+.12)
            for _ in range(12): z=np.clip(.5*z+.5*s.roof(xq,np.clip(s.glass(xq,z),.05,.9)),.3,1.7)
            zf=s.top(x,yb); h=np.where((x>D-.12)&(x<A+.12),np.clip(z-zf,0,None),0.); k=sm(0.,.10,h); yr=np.where(h>0,s.glass(x,np.maximum(z,zf)),yb); far=np.minimum(np.abs(x-A),np.abs(x-D))*((x>A)|(x<D)); yr=np.minimum(yr,yb-.012); yr=yr-(1-k)*(yb-.62*ye)*sm(.0,.45,far); yi=yr*(.80+.0*k); return (ye,.90*ye,.76*ye,.60*ye) if s.mono else (ye,yb,yr,yi)
        def Yof(x,c):
            ye,yb,yr,yi=col(x); return np.where(c<=1,yi*c,np.where(c<=2,yi+(yr-yi)*(c-1),np.where(c<=3,yr+(yb-yr)*(c-2),yb+(ye-yb)*(c-3))))
        def X_(xe_f,xe_r): return np.where(E>0,np.where(u>0,e0+(xe_f-e0)*E,-e0+(xe_r+e0)*E),XB)
        # rows up the flank: evenly spread, drawn together at the bumper edge and at the character line
        zc,sl,_=d['crease']; t=np.linspace(0,1,nz)
        def zrow(top,ln,lo): w=.03; k=np.interp(t,[0,.24,.34,1] if s.mono else [0,.40,.66,1],[0,1,2,3]); return np.where(k<=1,lo+(ln-w-lo)*k,np.where(k<=2,ln-w+2*w*(k-1),ln+w+(top-ln-w)*(k-2)))
        xc=np.clip(X_(2.0,-2.0),-2.1,2.05); ZE=s.ze(xc); LO=s.low(xc,s.W(xc)); L=np.clip(zc-sl*xc,LO+.12,ZE-.07)
        for k,m in(('nose',u>0),('tail',u<0)):
            st=s.ends[k][4]; z1=(st[0][0]+st[0][1]) if st else None
            if z1: L=np.where(m,L+(np.clip(z1,LO+.12,ZE-.05)-L)*sm(.60,.95,E),L)
        z20=q_.get('crease2')
        def pull(z,a,dn=0.):   # the fold low on the rear bumper has three rows of its own, right round the corner to the wheel
            if z20 is None or a<=0: return z
            w_=1.5*min(b[2] for b in q_['bump']); z2=z20-dn; k=int(round(.40*(nz-1))); n1=k//2; y=z.copy(); lo,hi=z[0],z[k]; z2=np.clip(z2,lo+3*w_,hi-3*w_)
            y[:n1]=lo+(z2-w_-lo)*np.linspace(0,1,n1); y[n1]=z2; y[n1+1:k+1]=z2+w_+(hi-z2-w_)*np.linspace(0,1,k-n1); return z+(y-z)*a
        xr_=X_(2.3,s.ends['tail'][1][0]+.05); Z=np.array([pull(zrow(a,b,l),w_,g_) for a,b,l,w_,g_ in zip(ZE,L,LO,sm(s.RX-.05,s.RX-.30,xc),q_.get('fall',0.)*2*sm(s.RX-.76,s.RX+.02,xr_))]); cf=corner('nose',Z[-1]); cr=corner('tail',Z[0]); X=np.stack([X_(cf[j],cr[j]) for j in range(nz)],1); Zs=Z.copy(); side=np.stack([X,s.side(X,Zs),Zs],-1)
        faces=[]
        for k,i in(('nose',-1),('tail',0)):
            Yc=side[i,:,1]; xe=np.full(nc,X[i,-1]); f=Yof(xe,c)/s.ye(xe); y=Yc[:,None]*f[None]; z=np.repeat(Z[i][:,None],nc,1); st=s.ends[k][4]
            z=z.copy(); e_=meet(k,lambda x: y[-1],lambda x: s.top(x,y[-1]),y[-1])
            zt=s.top(e_,y[-1]); zt[-1]=Z[i][-1]
            if st: ln=st[0][0]+st[0][1]*np.minimum(y[-1]/.8,1.2)**2
            else: ln=np.full(nc,L[i])
            lo_=s.low(s.end(k,y[0],np.full(nc,.26)),y[0]) if k=='nose' else np.full(nc,LO[i]); z=np.stack([pull(zrow(a,min(b,a-.05),l_),float(k=='tail')) for a,b,l_ in zip(zt,ln,lo_)],1); z[:,-1]=Z[i]; x=s.end(k,y,z); x[:,-1]=X[i]; faces.append((k,np.stack([x,y,z],-1)))
        tp=np.zeros((ns,nc,3)); ef=faces[0][1][-1,:,0]; er=faces[1][1][-1,:,0]; Xt=np.stack([X_(ef[j],er[j]) for j in range(nc)],1); Yt=Yof(Xt,np.repeat(c[None],ns,0)); Yt[0]=faces[1][1][-1,:,1]; Yt[-1]=faces[0][1][-1,:,1]; Zt=np.maximum(s.top(Xt,Yt),np.where(c[None]<=2,np.minimum(s.roof(Xt,Yt),1.6),-9.)); 
        wall=(c>2)&(c<3); ye,yb,yr,yi=col(Xt); zf=s.top(Xt,yb); zr=np.maximum(s.roof(Xt,yr),zf); Zt=np.where(wall[None]&(zr>zf+.01),zr+(zf-zr)*(c-2)[None],Zt); tp=np.stack([Xt,Yt,Zt],-1); tp[:,-1]=side[:,-1]; tp[0]=faces[1][1][-1]; tp[-1]=faces[0][1][-1]
        Xb=np.stack([X_(faces[0][1][0,j,0],faces[1][1][0,j,0]) for j in range(nc)],1); fr=Yof(np.clip(Xb,-1.9,1.9),np.repeat(c[None],ns,0)); fr=fr/fr[:,-1:]; yb_=fr*side[:,0,1][:,None]; bt=np.stack([Xb,yb_,s.low(Xb,yb_)],-1); bt[:,-1]=side[:,0]; bt[0]=faces[1][1][0]; bt[-1]=faces[0][1][0]
        G=[side,faces[0][1],faces[1][1],tp,bt]; V=[];F=[];n0=0; out=[1,1,-1,1,-1]
        for g,sg in zip(G,(1,-1,1,-1,1)):
            n,k,_=g.shape; i=np.arange(n*k).reshape(n,k); q=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4)+n0; F.append(q if sg>0 else q[:,::-1]); V.append(g.reshape(-1,3)); n0+=n*k
        V=np.concatenate(V); F=np.concatenate(F); V=s.snap(V); mid=np.abs(V[:,1])<1e-4; V[mid,1]=0
        V2=np.concatenate([V,V*[1,-1,1]]); F2=np.concatenate([F,F[:,::-1]+len(V)]); key=np.round(V2,5); _,ix,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); inv=inv.ravel(); V3=V2[ix]; F3=inv[F2]; polys=[]
        for q in F3:
            p=[int(a) for a,b in zip(q,np.roll(q,1)) if a!=b]
            if len(set(p))>=3 and len(p)==len(set(p)): polys.append(tuple(p))
        return s.refine(V3,polys)
    def refine(s,V,F,lim=(.10,.18,9.)):
        """Splits the quads that carry a fold or the rim of a pocket, so that the shape and its reflections stay crisp."""
        if not (s.folds or s.pads): return V,F
        for l_ in lim:
            Q=np.array([f if len(f)==4 else (f[0],)*4 for f in F]); C=V[Q]; T=np.concatenate([C,.5*(C+np.roll(C,-1,1)),C.mean(1,keepdims=True)],1); R_=T.reshape(-1,3); act=((s.busy(R_)>l_)|(l_<.15)&(s.q.get('r_low',1.)<.03)&(R_[:,0]>s.FX+.30)&(np.abs(R_[:,2]-s.low(R_[:,0],np.abs(R_[:,1])))<.012)).reshape(len(F),9).any(1); act=act if l_<5 else s.bend(V,Q)>s.q.get('fine',.62); act=act&(np.array([len(f) for f in F])==4); mid={}; new=[]; n0=len(V)
            def m_(a,b):
                k=(min(a,b),max(a,b))
                if k not in mid: mid[k]=n0+len(new); new.append(.5*(V[a]+V[b]))
                return mid[k]
            for i in np.nonzero(act)[0]:
                f=F[i]; [m_(a,b) for a,b in zip(f,f[1:]+f[:1])]
            if not new: continue
            G=[]
            for i,f in enumerate(F):
                e=[mid.get((min(a,b),max(a,b))) for a,b in zip(f,f[1:]+f[:1])]
                if len(f)==4 and None not in e: c=n0+len(new); new.append(V[list(f)].mean(0)); G+=[(f[j],e[j],c,e[j-1]) for j in range(4)]; continue
                if all(v is None for v in e): G.append(f); continue
                p=[v for a,b in zip(f,e) for v in(a,b) if v is not None]; j=p.index(next(v for v in e if v is not None)); p=p[j:]+p[:j]; G+=[(p[0],p[t],p[t+1]) for t in range(1,len(p)-1)]
            W=np.array(new); W[np.abs(W[:,1])<1e-4,1]=0; W=s.snap(W,5); V=np.concatenate([V,W]); F=G
        Q=np.array([f if len(f)==4 else (f[0],)*4 for f in F]); m=(s.bend(V,Q)>.06)&(np.array([len(f) for f in F])==4); N=s.normal(V); G=[]   # the diagonal runs along the bend, never across it
        for f,k in zip(F,m):
            if not k: G.append(f); continue
            a,b,c,d=f; G+=[(a,b,c),(a,c,d)] if N[a]@N[c]>=N[b]@N[d] else [(b,c,d),(b,d,a)]
        return V,G
    def bend(s,V,Q):
        """How far the direction of the skin turns within each quad of the front bumper, in radians."""
        r=np.zeros(len(Q)); k=np.nonzero(s.busy(V)[Q].max(1)>.06)[0]
        if len(k): N=s.normal(V[Q[k]].reshape(-1,3)).reshape(-1,4,3); r[k]=np.arccos(np.clip(np.min([(N[:,i]*N[:,j]).sum(-1) for i in range(4) for j in range(i)],0),-1,1))
        return r
    def rows(s,xs,K=48):
        """Outlines of the car at the given stations, each a closed loop that starts underneath in the middle."""
        a=np.linspace(-np.pi/2,np.pi/2,K); d=np.stack([np.zeros(K),np.cos(a),np.sin(a)],1); o=np.zeros((len(xs),K,3)); o[...,0]=xs[:,None]; o[...,2]=.60; lo=np.zeros((len(xs),K)); hi=np.full((len(xs),K),1.3)
        for _ in range(26): m=.5*(lo+hi); ins=s(o+d*m[...,None])<0; lo=np.where(ins,m,lo); hi=np.where(ins,hi,m)
        H=o+d*lo[...,None]; return np.concatenate([H,(H*[1,-1,1])[:,-2:0:-1]],1)
def cabpoly(q):
    """The roof line in side view as a dense polyline, rear to front (screens nearly straight, tight header corners)."""
    A,B,C,D=[np.array(q[k],float) for k in 'ABCD']
    def bow(p0,p1,s,m): t=np.linspace(0,1,m)[:,None]; e=p1-p0; nn=np.array([e[1],-e[0]])/np.linalg.norm(e); nn=nn if nn[1]>0 else -nn; return p0+e*t+nn*s*4*t*(1-t)
    L=[bow(D,C,q.get('sr',.022) if np.linalg.norm(C-D)>.45 else .006,40),bow(C,B,q['sag'],40),bow(B,A,q.get('sf',.020),40)]; P=L[0]
    for nx_,r in((L[1],q['rC']),(L[2],q['rB'])):
        p=P[-1]; da=np.linalg.norm(P-p,axis=1); db=np.linalg.norm(nx_-p,axis=1); r1=min(r,da.max()*.45); r2=min(r,db.max()*.45); a=P[da>r1]; b=nx_[db>r2]; t=np.linspace(0,1,12)[:,None]; P=np.concatenate([a,(1-t)**2*a[-1]+2*t*(1-t)*p+t*t*b[0],b])
    return P[np.argsort(P[:,0])]
