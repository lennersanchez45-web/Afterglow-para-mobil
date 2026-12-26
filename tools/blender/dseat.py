"""A fixed-back racing seat made around the seated driver, in the driver's own frame."""
import numpy as np, math
from dbody import V,sm
# side view of the inner face from the front edge of the cushion up to the head part: forward, height; half width; height of the side walls
PATH=[(.335,-.055,.205,.030),(.250,-.092,.212,.055),(.150,-.132,.214,.085),(.050,-.163,.214,.110),(-.050,-.170,.213,.135),(-.135,-.138,.212,.150),(-.195,-.070,.212,.150),(-.232,.010,.212,.140),(-.262,.090,.212,.122),(-.294,.180,.213,.110),(-.326,.270,.220,.108),(-.354,.350,.240,.112),(-.377,.425,.258,.116),(-.397,.492,.252,.100),(-.413,.545,.205,.060),(-.428,.600,.165,.045),(-.446,.665,.150,.055),(-.463,.730,.142,.060),(-.474,.775,.122,.040),(-.480,.800,.085,.018)]
SLOT=(-.413,.545)   # where the shoulder belts pass through
def shell(ns=58,nc=37,th=.024):
    P=np.array(PATH); l=np.r_[0,np.cumsum(np.hypot(*np.diff(P[:,:2],axis=0).T))]; s=np.linspace(0,l[-1],ns); Q=np.stack([np.interp(s,l,P[:,k]) for k in range(4)],1)
    for _ in range(3): Q[1:-1]=.25*Q[:-2]+.5*Q[1:-1]+.25*Q[2:]
    T=np.gradient(Q[:,:2],axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; N=np.stack([T[:,1],-T[:,0]],1)   # towards the driver
    N=N*np.sign(N[ns//2,0]); u=np.linspace(-1,1,nc); a=np.abs(u); flat=np.sign(u)*np.minimum(a/.62,1)**.92; rise=sm(.50,1.,a)**1.15; lean=.030*rise
    def face(o):
        w=Q[:,2][:,None]; y=flat[None]*(w-.018)+np.sign(u)[None]*(lean[None]+.018*sm(.45,.62,a)[None]); h=rise[None]*Q[:,3][:,None]+.010*(a[None]<.62)*(a[None]/.62)**2; y=y+o*np.sign(u)[None]*sm(.55,.75,a)[None]; h=h-o*(1-sm(.60,.90,a))[None]
        return np.stack([Q[:,0][:,None]+N[:,0][:,None]*h,y,Q[:,1][:,None]+N[:,1][:,None]*h],-1)
    return face(0.),face(th),Q,N
def occluder():
    i,o,_,_=shell(); n,m,_=i.shape; k=np.arange(n-1)[:,None]*m+np.arange(m-1)[None]; f=np.stack([k,k+1,k+m+1,k+m],-1).reshape(-1,4); return i.reshape(-1,3),f
def build(c,at,k_,R,solid,mesh,grid_faces,recalc):
    """Into a car: at = the driver's hip point (or its mirror image on the other side)."""
    i,o,Q,N=shell(); i,o=i*k_,o*k_; Q=Q*k_; n,m,_=i.shape; at=np.array(at); V_=np.concatenate([i.reshape(-1,3),o.reshape(-1,3)])+at; k=np.arange(n-1)[:,None]*m+np.arange(m-1)[None]; f=np.stack([k,k+1,k+m+1,k+m],-1).reshape(-1,4).tolist(); g=[[x+n*m for x in q[::-1]] for q in f]; f0=len(f); off=n*m; e=[]
    for a in range(n-1): e+=[[a*m,a*m+m,a*m+m+off,a*m+off],[a*m+m-1+m,a*m+m-1,a*m+m-1+off,a*m+m-1+m+off]]
    for b in range(m-1): e+=[[b+1,b,b+off,b+1+off],[(n-1)*m+b,(n-1)*m+b+1,(n-1)*m+b+1+off,(n-1)*m+b+off]]
    b=mesh('bucket',V_.tolist(),[tuple(q) for q in f+g+e],[c.mt('seat'),c.mt('carbon')],48,R,mi=[0]*f0+[1]*len(g)+[1]*len(e)); recalc(b)
    # rolled edge all the way round
    rim=[i[a,0]*.5+o[a,0]*.5 for a in range(n)]+[i[-1,b]*.5+o[-1,b]*.5 for b in range(1,m)]+[i[a,-1]*.5+o[a,-1]*.5 for a in range(n-2,-1,-1)]+[i[0,b]*.5+o[0,b]*.5 for b in range(m-2,0,-1)]; c.tube([tuple(p+at) for p in rim[::2]],.0145,'seat',8,True)
    # belt slots and the rails it stands on
    j=int(np.argmin(np.hypot(Q[:,0]-SLOT[0]*k_,Q[:,1]-SLOT[1]*k_))); p=np.array([Q[j,0],0,Q[j,1]])+np.array([N[j,0],0,N[j,1]])*.006
    for y in(.085,-.085): solid(tuple(p+at+V(0,y,0)),(.030,.078,.032),'dark',.008); 
    for y in(.17,-.17): solid(tuple(at+V(.02,y,-.186*k_-.008)),(.42,.030,.016),'steel',.003)
    if at[1]>0: dress(c,i,Q,N,at,k_,mesh,grid_faces,recalc)   # nobody sits here: cushions and belts show
    return b
def surface(i,Q,N,k_):
    """Any point of the inner face: s along the seat from the front edge (0..1), y across in metres; gives the point and the direction out of the seat."""
    n,m,_=i.shape
    def at(s,y):
        a=np.clip(s,0,1)*(n-1); j=min(int(a),n-2); f=a-j; r=i[j]*(1-f)+i[j+1]*f; o=np.argsort(r[:,1]); p=np.array([np.interp(y,r[o,1],r[o,q]) for q in(0,1,2)]); v=N[j]*(1-f)+N[j+1]*f; return p,np.array([v[0],0,v[1]])/np.hypot(*v)
    return at
def pillow(at,s0,s1,w,h,ch,c,o,mesh,grid_faces,recalc,ns=26):
    """A stitched cushion with channels sewn along it: w = half width at either end, ch = where the channels run, as a share of the width."""
    U=np.unique(np.concatenate([[-1,-.985,-.94,-.87,.87,.94,.985,1]]+[[q-.055,q-.018,q,q+.018,q+.055] for q in ch]+[np.linspace(-.8,.8,9)])); S=np.unique(np.concatenate([[0,.012,.05,.11,.89,.95,.988,1],np.linspace(.15,.85,ns-8)])); P=[]
    for s in S:
        for u in U:
            p,n=at(s0+(s1-s0)*s,u*(w[0]+(w[1]-w[0])*s)); e=lambda q,r: math.sqrt(max(0,1-max(0,1-q/r)**2)); z=h*e(1-abs(u),.13)*e(min(s,1-s),.11); z*=1-.62*max([math.exp(-((u-q)/.022)**2) for q in ch],default=0); P.append(tuple(p+n*(z-.002)+o))
    recalc(mesh('cushion',P,[tuple(f) for f in grid_faces(len(S),len(U),False).tolist()],c.mt('cushion'),60,c.root))
def ribbon(P,N_,w,c,o,mesh,recalc,mat='webbing',th=.0032):
    """Belt webbing: a flat band along the points, with a thinner edge on both sides."""
    P=np.array(P,float); N_=np.array(N_,float); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; S=np.cross(T,N_); S/=np.linalg.norm(S,axis=1)[:,None]; N_=np.cross(S,T); X=[(-1,0),(-.93,1),(-.72,1),(.72,1),(.93,1),(1,0),(.93,-1),(-.93,-1)]; k=len(X)
    V_=[tuple(p+s*x*w/2+n*z*th/2+o) for p,s,n in zip(P,S,N_) for x,z in X]; f=[(a*k+b,a*k+(b+1)%k,a*k+k+(b+1)%k,a*k+k+b) for a in range(len(P)-1) for b in range(k)]+[tuple(range(k)),tuple(range((len(P)-1)*k,len(P)*k))]; mi=[1 if q%k in(1,3) else 0 for q in range(len(f)-2)]+[0,0]
    recalc(mesh('belt',V_,f,[c.mt(mat),c.mt('beltline')],50,c.root,mi=mi))
def dress(c,i,Q,N,o,k_,mesh,grid_faces,recalc):
    """Cushions, and a six-point harness left lying on the seat, buckled up."""
    at=surface(i,Q,N,k_); l=np.r_[0,np.cumsum(np.hypot(*np.diff(Q[:,:2],axis=0).T))]; l/=l[-1]; S=lambda x,z: float(l[int(np.argmin(np.hypot(Q[:,0]-x*k_,Q[:,1]-z*k_)))]); h=.020
    s1,s2,s3,s4=S(.318,-.064),S(-.085,-.158),S(-.200,-.060),S(-.392,.476); pillow(at,s1,s2,(.128*k_,.120*k_),h,(-.5,0,.5),c,o,mesh,grid_faces,recalc,22); pillow(at,s3,s4,(.112*k_,.142*k_),h*.9,(-.5,0,.5),c,o,mesh,grid_faces,recalc,30); a,b=S(-.446,.665),S(-.474,.775); pillow(at,a,b,(.092*k_,.080*k_),h,(),c,o,mesh,grid_faces,recalc,14)
    lift=lambda s: .0035+h*float(sm(s1-.01,s1+.03,s)*(1-sm(s2-.03,s2+.01,s)))+h*.9*float(sm(s3-.01,s3+.03,s)*(1-sm(s4-.03,s4+.01,s)))
    def lie(path,n=26,up=0.):
        t=np.linspace(0,1,len(path)); q=np.linspace(0,1,n); s=np.interp(q,t,[p[0] for p in path]); y=np.interp(q,t,[p[1] for p in path])
        for _ in range(3): s[1:-1]=.25*s[:-2]+.5*s[1:-1]+.25*s[2:]; y[1:-1]=.25*y[:-2]+.5*y[1:-1]+.25*y[2:]
        def flat(a_,b_):   # the way out of the seat right here, up the side walls too
            p,m=at(a_,b_); d=(at(a_,b_+.012)[0]-at(a_,b_-.012)[0]); e=at(min(a_+.012,1),b_)[0]-at(max(a_-.012,0),b_)[0]; v=np.cross(e,d); v/=np.linalg.norm(v); return p,v if v@m>0 else -v
        A=[flat(a_,b_) for a_,b_ in zip(s,y)]; return [p+m*(lift(a_)+up) for (p,m),a_ in zip(A,s)],[m for _,m in A]
    lock=S(.045,-.163); sl=S(*SLOT)
    def tuck(P,M,j):   # the end goes through a trimmed slot in the shell
        T=P[j]-P[j+(1 if j==0 else -1)]; T/=np.linalg.norm(T); B=np.cross(T,M[j]); B/=np.linalg.norm(B); a=np.linspace(0,2*math.pi,20,endpoint=False); q=P[j]-M[j]*.0015
        c.tube([tuple(q+B*(.029*np.sign(math.cos(t))*abs(math.cos(t))**.5)+T*(.0085*np.sign(math.sin(t))*abs(math.sin(t))**.8)+o) for t in a],.0042,'trim',6,True)
        E=[P[j]+T*.003-M[j]*.008,P[j]+T*.004-M[j]*.022]; return (E[::-1]+list(P),[T,T]+list(M)) if j==0 else (list(P)+E,list(M)+[T,T])
    for g in(1,-1):
        P,M=lie([(sl-.004,g*.085*k_),(s4-.03,g*.082*k_),(.5*(s3+s4),g*.066*k_),(s3,g*.050*k_),(s2-.01,g*.034*k_),(lock+.028,g*.014)],40); P[0]=P[0]-M[0]*.030; ribbon(P,M,.050,c,o,mesh,recalc)
        j=17; T=P[j+1]-P[j-1]; T/=np.linalg.norm(T); B=np.cross(T,M[j]); B/=np.linalg.norm(B); m_=P[j]+M[j]*.004   # length adjuster
        for d in(-.013,.0,.013): c.tube([tuple(m_+T*d-B*.031+o),tuple(m_+T*d+B*.031+o)],.0030,'steel',6)
        for e in(-1,1): c.tube([tuple(m_-T*.013+B*e*.031+o),tuple(m_+T*.013+B*e*.031+o)],.0030,'steel',6)
        P,M=lie([(S(-.105,-.150),g*.190*k_),(S(-.070,-.163),g*.130*k_),(lock-.004,g*.022)],22,.001); P,M=tuck(P,M,0); ribbon(P,M,.050,c,o,mesh,recalc)
    P,M=lie([(lock-.012,0),(S(.150,-.132),.004),(S(.235,-.099),.002)],16,.0005); P,M=tuck(P,M,len(P)-1); ribbon(P,M,.044,c,o,mesh,recalc)
    p,m=at(lock,0); p=p+m*(lift(lock)+.004)+o; q=np.array([m[2],0,-m[0]])
    def disc(r,z0,z1,mt,n=28):
        A=np.linspace(0,2*math.pi,n,endpoint=False); y=V(0,1,0); R_=[(r,z0),(r,z1-.0018),(r-.0018,z1),(0,z1)]; V_=[tuple(p+(q*math.cos(t)+y*math.sin(t))*a+m*z) for a,z in R_[:3] for t in A]; f=[(k*n+j,k*n+(j+1)%n,k*n+n+(j+1)%n,k*n+n+j) for k in range(2) for j in range(n)]+[tuple(range(2*n,3*n)),tuple(range(n))]; recalc(mesh('lock',V_,f,c.mt(mt),40,c.root))
    disc(.0310,-.004,.0095,'steel'); disc(.0245,.0095,.0165,'trim'); c.tube([tuple(p+m*.0185-q*.021),tuple(p+m*.0185+q*.021)],.0042,'steel',8)
