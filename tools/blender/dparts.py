"""The driver's pieces at full detail, seated: every piece knows its shape, where each point lies on the uncut cloth, the hand or the shell, its bones and its paint."""
import sys, os, math, numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy, dbody as B, dhand as G, dhelm as H, dpaint as P
from dbody import V,sm,unit,smin
NB=list(B.BONES); ID={b:i for i,b in enumerate(NB)}
def subsurf(cols,f,lev):
    """Catmull-Clark for any number of columns that belong to the same faces."""
    out=[]; k=cols.shape[1]; C=np.concatenate([cols,np.zeros((len(cols),-k%3))],1)
    for i in range(0,C.shape[1],3):
        me=bpy.data.meshes.new('q'); me.from_pydata(C[:,i:i+3].tolist(),[],f.tolist()); o=bpy.data.objects.new('q',me); bpy.context.scene.collection.objects.link(o); m=o.modifiers.new('s','SUBSURF'); m.levels=lev; m.render_levels=lev; m.boundary_smooth='ALL'
        e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); a=np.empty(len(e.vertices)*3,np.float32); e.vertices.foreach_get('co',a); out.append(a.reshape(-1,3).astype(float)); F=np.empty(len(e.loops),np.int32); e.loops.foreach_get('vertex_index',F); F=F.reshape(-1,4); bpy.data.objects.remove(o)
    return np.concatenate(out,1)[:,:k],F
def normals(v,f):
    c=np.cross(v[f[:,2]]-v[f[:,0]],v[f[:,3]]-v[f[:,1]]); n=np.stack([np.bincount(f.ravel(),np.repeat(c[:,k],4),len(v)) for k in range(3)],1); return n/(np.linalg.norm(n,axis=1)[:,None]+1e-15)
def one(n,b): w=np.zeros((n,len(NB))); w[:,ID[b]]=1; return w
R0,H0=B.pose()
def posed(p,b): return H0[b]+(p-B.BONES[b][0])@R0[b].T
class Part:
    def __init__(s,name,v,f,q,w,paint,**k): s.name,s.v,s.f,s.q,s.w,s.paint=name,v,f,q,w,paint; s.k=k; s.n=normals(v,f)
    def coat(s): return s.paint(s.q)
def suitpaint(q):
    """q: place on the standing suit, then how much it belongs to an arm and to a leg."""
    p,a,l=q[:,:3],q[:,3],q[:,4]; o=P.torso(p)
    for m,fn in((a>.5,P.sleeve),(l>.5,P.leg)):
        if m.any(): c=fn(p[m]); o.c[m]=c.c; o.a[m]=c.a; o.r[m]=c.r; o.h[m]=c.h
    return o
def suit(D,lev=2):
    d=np.load(D+'/suit/suit.npz'); w=d['weights']; arm=w[:,[ID[k] for k in('uarmL','farmL','handL','uarmR','farmR','handR')]].sum(1); leg=w[:,[ID[k] for k in('thighL','shinL','footL','thighR','shinR','footR')]].sum(1)*(d['rest'][:,2]<.07)
    X,q,f=d['seated'].copy(),d['rest'].copy(),d['faces']; e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,3]],f[:,[3,0]]]); u,c=np.unique(np.sort(e,1),axis=0,return_counts=True); fr=np.zeros(len(q),bool); fr[u[c==1]]=True
    # even hems at wrist and ankle, turned in
    for s_,m in(('L',1),('R',-1)):
        for bn,a0,ax,end,lo in(('farm'+s_,B.EL*[1,m,1],B.ARM*[1,m,1],.2235,.17),('shin'+s_,B.KN*[1,m,1],B.unit(B.AN-B.KN)*[1,m,1],.373,.33)):
            t=(q-a0)@ax; k=fr&(t>lo)&(np.linalg.norm(q-a0-t[:,None]*ax,axis=1)<.12); q[k]+=(end-t[k])[:,None]*ax; X[k]+=((end-t[k])[:,None]*ax)@R0[bn].T; fr&=~k; hem=np.nonzero(k)[0]; mid=q[hem].mean(0); mx=X[hem].mean(0); r=np.linalg.norm(q[hem]-mid,axis=1).mean(); n0=len(q); mp=np.full(n0,-1)
            for h_,b_ in((.93,-.0005),(.90,-.012)):
                q=np.concatenate([q,mid+(q[hem]-mid)*h_+b_*ax]); X=np.concatenate([X,mx+(X[hem]-mx)*h_+b_*(R0[bn]@ax)]); arm=np.r_[arm,arm[hem]]; leg=np.r_[leg,leg[hem]]; w=np.concatenate([w,w[hem]]); fr=np.r_[fr,np.zeros(len(hem),bool)]
            mp[hem]=np.arange(len(hem)); es=e[(mp[e]>=0).all(1)]; ky=np.sort(es,1); _,iv,ct=np.unique(ky,axis=0,return_inverse=True,return_counts=True); es=es[ct[iv.ravel()]==1]; a_,b_=mp[es[:,0]],mp[es[:,1]]; nh=len(hem)
            f=np.concatenate([f,np.stack([es[:,1],es[:,0],n0+a_,n0+b_],1),np.stack([n0+b_,n0+a_,n0+nh+a_,n0+nh+b_],1)])
    d=dict(seated=X,rest=q,faces=f)
    C,F=subsurf(np.concatenate([d['seated'],d['rest'],arm[:,None],leg[:,None],w],1),d['faces'],lev); return Part('suit',C[:,:3],F,C[:,3:8],C[:,8:],suitpaint)
def gloves(D):
    d=np.load(D+'/hand/hand.npz'); o=[]
    k=1-sm(.012,.042,(d['local']-G.WR)@-G.FA)[:,None]   # the end of the cuff stays in the sleeve and goes with the forearm, however the hand turns
    for s,m in(('R',1),('L',-1)): v=d['seated']+B.grip('R')[0]; v=v*[1,m,1]; f=d['faces'] if m>0 else d['faces'][:,::-1]; o.append(Part('glove'+s,v,f,d['local'],k*one(len(v),'hand'+s)+(1-k)*one(len(v),'farm'+s),P.glove))
    return o
def helmet(na=720,ns=560):
    A=np.linspace(-math.pi,math.pi,na); S=np.concatenate([[.002],np.linspace(.006,1,ns)]); v,f,a,s=H.grid(A,S,H.relief); o=[Part('shell',posed(v,'head'),f,np.stack([a,s],1),one(len(v),'head'),P.shell,gloss=1)]
    na,nt=240,60; A=np.linspace(-H.VA+.02,H.VA-.02,na); a,t=np.meshgrid(A,np.linspace(0,1,nt),indexing='ij'); s=H.smooth1(H.vis_top,a)*(1-t)+H.smooth1(H.vis_bot,a)*t; v,n=H.shell(a,s,np.full(a.shape,.0006)); i=np.arange(na-1)[:,None]*nt+np.arange(nt-1)[None]; f=np.stack([i,i+1,i+nt+1,i+nt],-1).reshape(-1,4)
    o.append(Part('visor',posed(v.reshape(-1,3),'head'),f,np.stack([a.ravel(),t.ravel()],1),one(na*nt,'head'),visor,gloss=2)); return o
def visor(q):
    o=P.Coat(len(q),(.004,.0045,.006),.04); a,t=q.T; k=t<.20; st=P.strip(np.clip(a*.118/.24+.5,0,1),1-t/.20,.24/.017); m=k&(np.abs(a)<1.05)
    for x,y in((o.c,st.c),(o.a,st.a),(o.r,st.r)): x[m]=y[m]
    return o
# ------------------------------------------------------------------ what is strapped, buckled and laced on
from mathutils.bvhtree import BVHTree

def frame(b): return R0[b],H0[b]-R0[b]@B.BONES[b][0]
def tree(*ps): 
    v=[];f=[];n=0
    for p in ps: v.append(p[0]); f.append(p[1]+n); n+=len(p[0])
    return BVHTree.FromPolygons(np.concatenate(v).tolist(),np.concatenate(f).tolist())
def hit(t,o,d,far=.6): h=t.ray_cast(o.tolist(),d.tolist(),far); return None if h[0] is None else np.array(h[0])
def smooth(a,it):
    a=a.copy()
    for _ in range(it): a[1:-1]=.25*a[:-2]+.5*a[1:-1]+.25*a[2:]
    return a
def taut(P,ctr):
    """A strap pulled tight: only the outermost points of the path carry it."""
    st=[]
    for i,p in enumerate(P):
        while len(st)>1:
            a,b=P[st[-2]],P[st[-1]]; e=p-a; g=b-a; k=g-e*(g@e)/(e@e)
            if k@(b-ctr)>0: break
            st.pop()
        st.append(i)
    Q=P[st]; l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]; n=max(8,int(l[-1]/.006)); t=np.linspace(0,l[-1],n); return smooth(np.stack([np.interp(t,l,Q[:,k]) for k in range(3)],1),6)
def webbing(name,P,side,w,bone,th=.0022,out=None):
    """A flat strap along P, w wide towards `side`; the texture runs along it."""
    n=len(P); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; S=np.broadcast_to(side,P.shape); S=S-(S*T).sum(1)[:,None]*T; S=S/np.linalg.norm(S,axis=1)[:,None]; N=np.cross(S,T); 
    if out is not None and (N*(P-out)).sum()<0: N=-N
    prof=np.array([(-.5,0),(-.5,.7),(-.47,1.),(-.25,1.),(0,1.),(.25,1.),(.47,1.),(.5,.7),(.5,0),(.25,0),(0,0),(-.25,0)]); m=len(prof); v=(P[:,None]+S[:,None]*prof[None,:,:1]*w+N[:,None]*prof[None,:,1:]*th).reshape(-1,3); i=np.arange(n-1)[:,None]*m+np.arange(m)[None]; j=np.arange(n-1)[:,None]*m+(np.arange(m)[None]+1)%m; f=np.stack([i,j,j+m,i+m],-1).reshape(-1,4)
    c=np.cross(v[f[:,2]]-v[f[:,0]],v[f[:,3]]-v[f[:,1]]); ce=v[f].mean(1); mid=np.repeat(P[:-1]+N[:-1]*th*.5,m,0); f=f if (c*(ce-mid)).sum()>0 else f[:,::-1]
    l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; q=np.stack([np.repeat(l,m),np.tile((prof[:,0]+.5),n)],1); return Part(name,v,f,q,one(len(v),bone),lambda q: P_web(q))
def P_web(q):
    o=P.Coat(len(q),(.022,.023,.026),.55); o.lay(P.band(np.abs(q[:,1]-.5)-.33,.028,.004),P.ACC,1.); e=np.minimum(q[:,1],1-q[:,1]); o.h+=.00028*np.sin(q[:,0]*2*math.pi/.0030)*np.sign(np.sin(q[:,1]*2*math.pi*7)); o.c*=(.80+.20*sm(.02,.09,e))[:,None]; o.h-=.0004*sm(.09,.05,np.abs(e-.10)*2); return o
def sdf(name,f,lo,hi,h,b,paint,to=None,**k):
    v,F=B.nets(f,lo,hi,h); n=normals(v,F); e=1e-4*h/.002; F=F if (f(v+n*h*.4)-f(v-n*h*.4)).sum()>0 else F[:,::-1]; return Part(name,(to or (lambda p: posed(p,b)))(v),F,v,one(len(v),b),paint,**k)
def smax(a,b,k): return -smin(-a,-b,k)
def cloth0(p):
    """The suit where it lies flat, standing."""
    return B.body(p,True)-.0105
NC=V(-.030,0,0)
def hans(p):
    q=p.copy(); q[:,1]=np.abs(q[:,1]); d=cloth0(q); z=q[:,2]; x=q[:,0]; yc=np.interp(z,[.38,.47,.56],[.080,.078,.088]); leg=smax(np.abs(q[:,1]-yc)-.0265,.385-z,.012); leg=smax(leg,np.abs(d-.0125)-.0052,.004); leg=smax(leg,-x-.155,.01)
    e=np.hypot((x+.026)/1.13,q[:,1]); wall=np.abs(e-.1080)-.0040; top=z-(.648-.10*sm(-.02,-.13,-x*-1.)*0-.33*np.clip(x+.055,0,.2)); col=smax(smax(wall,top,.005),x+.030,.012); col=smax(col,.512-z,.008); col=smax(col,-(d-.006),.004)
    return smin(leg,col,.014)
def P_hans(q):
    o=P.Coat(len(q),P.DARK,.22); u=(q[:,1]+q[:,2])/.0056; w=(q[:,1]-q[:,2]+q[:,0])/.0056; i,j=np.floor(u).astype(int),np.floor(w).astype(int); t=((i+j)//2)%2; f=np.where(t>0,np.sin((u%1)*math.pi),np.sin((w%1)*math.pi)); o.c=np.outer(.009+.034*f*np.where(t>0,1.,.5),np.ones(3)); return o
def collar(S):
    """Standing collar over the raw neck edge."""
    r=S['rest']; f=S['faces']; e=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,3]],f[:,[3,0]]]),1); u,c=np.unique(e,axis=0,return_counts=True); b=np.unique(u[c==1]); b=b[(r[b,2]>.45)&(np.abs(r[b,1])<.2)]; X=S['seated'][b]; R,t=frame('chest'); L=(X-t)@R; a=np.arctan2(L[:,1],L[:,0]+.028); rr=np.hypot(L[:,0]+.028,L[:,1])
    A=np.linspace(-math.pi,math.pi,193); F=lambda a: np.stack([np.ones_like(a)]+[g(k*a) for k in range(1,5) for g in(np.cos,np.sin)],1); cr=np.linalg.lstsq(F(a),rr,rcond=None)[0]; cz=np.linalg.lstsq(F(a),L[:,2],rcond=None)[0]; r0=F(A)@cr; z0=F(A)@cz
    prof=[(-.020,.0125),(-.012,.0068),(-.002,.0050),(.010,.0050),(.022,.0052),(.032,.0052),(.0385,.0046),(.0405,.0025),(.0400,.0004),(.036,-.0006),(.020,-.0006),(.004,-.0004)]; k=len(prof); v=np.zeros((len(A),k,3)); q=np.zeros((len(A),k,2))
    for j,(h,o) in enumerate(prof): g=sm(-.02,.030,h); rad=r0*(1-g)+(.0790+.004*np.cos(A)**2)*g+o; v[:,j]=np.stack([-.028+rad*np.cos(A),rad*np.sin(A),z0+h],1); q[:,j]=np.stack([A,np.full(len(A),h if j<9 else .08)],1)
    n=len(A); i=np.arange(n-1)[:,None]*k+np.arange(k-1)[None]; f=np.stack([i,i+k,i+k+1,i+1],-1).reshape(-1,4); C,F_=subsurf(np.concatenate([v.reshape(-1,3),q.reshape(-1,2)],1),f,2); w=one(len(C),'chest')
    def paint(q):
        o=P.Coat(len(q),P.GRAPH,.82); a,h=q.T; m=h<.05; P.piping(o,np.where(m,h-.0365,9),a*.08,.0020); P.thread(o,np.where(m,h-.0365,9),a*.08,.0058); tab=np.maximum(np.abs(a+.10)*.085-.034,np.abs(h-.017)-.0125); k=sm(.0008,-.0008,tab)*m; o.lay(k,P.ACC,1.); o.h+=.0018*k; P.thread(o,np.where(m,tab,9),a*.08+h,.0030,P.DARK); return o
    return Part('collar',C[:,:3]@R.T+t,F_,C[:,3:],w,paint)
def neck(S):
    d=np.load(S); r=d['rest']; f=d['faces']; m=(r[:,2]>.545)&(r[:,2]<.735)&(np.hypot(r[:,0]+.02,r[:,1])<.115); f=f[m[f].all(1)]; u=np.unique(f); mp=np.full(len(r),-1); mp[u]=np.arange(len(u)); n=d['weights'][u]; C,F=subsurf(np.concatenate([d['seated'][u],r[u],n],1),mp[f],1); nn=normals(C[:,:3],F); 
    def paint(q): o=P.Coat(len(q),(.50,.49,.465),.9); a=np.arctan2(q[:,1],q[:,0]+.02); o.h+=.0005*np.sin(a*110)-.0022*np.exp(-((np.sin(q[:,2]*95+1.2*np.sin(a*2+.6)+.5*np.sin(a*3)))/.35)**2); return o
    return Part('neck',C[:,:3]+nn*.004,F,C[:,3:6],C[:,6:],paint)
def boot(p):
    """Foot pointing along x, ankle joint at the origin, sole at z=-.082."""
    q=p; d=B.limb(q,V(-.004,0,.0),V(.004,0,.105),[(0,.046),(.35,.0445),(1,.0500)]); d=smin(d,egg_(q,V(-.022,0,-.040),V(.046,.037,.046)),.03); d=smin(d,B.limb(q,V(.01,0,-.020),V(.125,-.004,-.052),[(0,.047),(.5,.041),(1,.034)]),.03); d=smin(d,egg_(q,V(.140,-.006,-.057),V(.072,.0485,.034)),.03); d=smax(d,-(q[:,2]+.076),.006); d=smax(d,q[:,2]-.100,.003)
    e=np.minimum(((q[:,0]+.028)/.050)**2+(q[:,1]/.040)**2,((q[:,0]-.125)/.098)**2+((q[:,1]+.004)/.051)**2)
    so=smin(egg2(q,-.024,0,.047,.0395),egg2(q,.128,-.004,.092,.0510),.05); so=smax(so,np.abs(q[:,2]+.0765)-.0065,.003); return np.minimum(d,so)
def egg_(p,c,r): return B.egg(p,c,r)
def egg2(p,x,y,a,b): u=np.hypot((p[:,0]-x)/a,(p[:,1]-y)/b); return (u-1)*min(a,b)
def P_boot(q):
    o=P.Coat(len(q),P.GRAPH,.6); x,y,z=q.T; toe=(x-.135)+.35*(z+.05); o.lay(sm(-.0005,.0005,toe),P.WHITE,0.,.65); P.piping(o,np.where(z>-.07,toe,9),y,.0016); s=np.abs((x+.030)*.55-(z+.012)*.83)-.008; o.lay(sm(.0006,-.0006,s)*(z>-.066)*(x<.12),P.ACC,1.,.6); st=np.maximum(np.abs(z-.078)-.0125,0); o.lay(sm(.0006,-.0006,np.abs(z-.078)-.0125),P.ACC,1.,.7); o.h+=.0014*sm(.0006,-.0006,np.abs(z-.078)-.0125)
    lace=(np.abs(y)<.016)&(x>.01)&(x<.10)&(z>-.03); o.lay(lace*1.,P.DARK,0.,.8); o.h+=lace*.0012*np.abs(np.sin(x*2*math.pi/.013)); o.lay(sm(-.0695,-.0702,z),P.DARK,0.,.75); o.h+=(z<-.081)*.0008*np.sin(x*700); return o
def boots():
    o=[]
    for s,m in(('L',1),('R',-1)):
        a=B.BONES['foot'+s][0]; k=B.unit(B.BONES['shin'+s][0]-a)
        def to(v,s=s,m=m): return posed(v*[1,m,1]+B.BONES['foot'+s][0],'foot'+s)
        v,F=B.nets(boot,V(-.09,-.07,-.095),V(.24,.07,.115),.0032); n=normals(v,F); F=F if (boot(v+n*.001)-boot(v-n*.001)).sum()>0 else F[:,::-1]; F=F if m>0 else F[:,::-1]; o.append(Part('boot'+s,to(v),F,v,one(len(v),'foot'+s),P_boot))
    return o
def camlock(p):
    r=np.hypot(p[:,1],p[:,2]); d=smax(r-.0335,np.abs(p[:,0]-.006)-.0060,.002); d=np.minimum(d,smax(r-.0270,np.abs(p[:,0]-.012)-.0060,.0025)); bar=smax(np.abs(p[:,2])-.0055,smax(np.abs(p[:,1])-.0290,np.abs(p[:,0]-.0195)-.0035,.002),.0025); d=np.minimum(d,bar)
    for a in(90,-90): t=math.radians(a); d=np.minimum(d,smax(np.abs(p[:,1]*math.cos(t)+p[:,2]*math.sin(t)-.0)-.018,smax(r-.046,np.abs(p[:,0]-.005)-.0028,.002),.002))
    return d
def P_lock(q): o=P.Coat(len(q),(.26,.26,.27),.32); r=np.hypot(q[:,1],q[:,2]); o.lay((q[:,0]>.0185)*1.,P.ACC,1.,.4); o.lay(((r<.0265)&(q[:,0]<.0185)&(q[:,0]>.012))*1.,(.012,.012,.013),0.,.35); return o
def turn(ax,up): ax=unit(ax); up=unit(up-(up@ax)*ax); return np.stack([ax,np.cross(up,ax),up],1)
def belts(S,Hn,Sl=None):
    """Six-point harness: over the neck restraint, across the hips and between the legs, pulled tight on the seated driver."""
    trunk_=S.q[S.f][:,:,3].max(1)<.3; body_=tree((S.v,S.f[trunk_])); leg=~((Hn.q[Hn.f][:,:,2].max(1)>.555)|((Hn.q[Hn.f][:,:,2].max(1)>.50)&(np.hypot(Hn.q[Hn.f][:,:,0].mean(1)+.026,Hn.q[Hn.f][:,:,1].mean(1))<.112))); both=tree((S.v,S.f[trunk_]),(Hn.v,Hn.f[leg])); R,t=frame('chest'); loc=lambda p:(p-t)@R; out=[]
    ax=V(1,0,.55); ax/=np.linalg.norm(ax); lock=hit(body_,V(.40,.0,.32),-ax)+ax*.007; T=turn(ax,V(0,0,1)); out.append(sdf('lock',camlock,V(-.006,-.055,-.055),V(.030,.055,.055),.0013,'pelvis',P_lock,to=lambda p: p@T.T+lock,metal=1))
    for s in(1,-1):
        # over the shoulder: seen in the frame of the chest, from the lock up and round to the slot in the seat
        L=loc(lock); pts=[]
        for z in np.linspace(L[2]+.035,.47,50):
            y=s*np.interp(z,[L[2],L[2]+.10,.36,.44,.60],[.022,.044,.074,.080,.084]); c=[hit(both,R@V(.5,y+o,z)+t,R@V(-1,0,0),.7) for o in(-.018,0,.018)]; c=[loc(h) for h in c if h is not None]; pts.append(V(max(h[0] for h in c),y,z))
        cy=.085*s; ce=V(-.035,cy,.47)
        for a in np.linspace(.06,2.7,60):
            d=V(math.cos(a),0,math.sin(a)); h=[hit(both,R@(ce+V(0,o,0)+d*.35)+t,R@-d,.4) for o in(-.018,0,.018)]; h=[np.linalg.norm(loc(x)-ce-V(0,o,0)) for x,o in zip(h,(-.018,0,.018)) if x is not None]
            if h: pts.append(ce+d*(max(h)))
        slot=V(-.215,cy,.520); pts=[p for p in pts if p[0]>-.12 or p[2]>.5][:len(pts)]; pts=[p for p in pts if p[0]>slot[0]+.03]+[slot]
        Q=taut(np.array(pts),V(-.05,cy*.6,.35)); c=Q.mean(0); n_=np.gradient(Q,axis=0); n_=np.cross(V(0,1,0),n_); n_/=np.linalg.norm(n_,axis=1)[:,None]; n_*=np.sign((n_*(Q-V(-.05,0,.35))).sum()); Q=Q+n_*.0035; W=Q@R.T+t; W=np.concatenate([[lock+T@V(-.002,s*.012*1.,.030)],W]); W=smooth(W,3); out.append(webbing('strap%+d'%s,W,V(0,1,0),.0475,'chest',out=R@V(-.05,0,.35)+t))
        k=int(len(W)*.24); ad=W[k]; tn=unit(W[k+2]-W[k-2]); nn=unit(np.cross(V(0,1,0),tn)); nn*=np.sign(nn@(ad-(R@V(-.05,0,.35)+t))); Ta=turn(nn,tn); out.append(sdf('adj%+d'%s,adjuster,V(-.004,-.036,-.027),V(.010,.036,.027),.0013,'chest',P_steel,to=lambda p,Ta=Ta,ad=ad: p@Ta.T+ad,metal=1))
        out.append(webbing('tail%+d'%s,smooth(np.array([ad+nn*.004+tn*.012,ad+nn*.0065-tn*.01,ad+nn*.0055-tn*.045,ad+nn*.0050-tn*.085,ad+nn*.0045-tn*.12]),1),V(0,1,0),.044,'chest',out=R@V(-.05,0,.35)+t))
        # across the hip
        pts=[]
        kn=np.array([(.00,.02,.08,.7,0,.7),(-.02,.06,.07,.6,.25,.75),(-.045,.10,.045,.45,.6,.65),(-.08,.12,.0,.1,.95,.25),(-.115,.11,-.055,-.15,1,0)])
        for a in np.linspace(0,4,60):
            k=np.array([np.interp(a,range(5),kn[:,i]) for i in range(6)])*[1,s,1,1,s,1]; ce=k[:3]; d=unit(k[3:]); h=hit(body_,ce+d*.40,-d,.45)
            if h is not None: pts.append(h+d*.0045)
        Q=taut(np.array(pts),V(-.075,0,.06)); Q=np.concatenate([[lock+T@V(-.002,s*.030*-1. if T[1,1]<0 else s*.030,-.004)],Q]); Q=smooth(Q,4); out.append(webbing('lap%+d'%s,Q,V(0,0,1),.0475,'pelvis',out=V(-.075,0,.06)))
        if s<0: continue
        pts=[lock+T@V(-.002,0,-.030)]
        for x in np.linspace(lock[0]+.028,.150,10): h=[hit(body_,V(x,o,.5),V(0,0,-1),.7) for o in(-.006,0,.006)]; z=min([k_[2] for k_ in h if k_ is not None] or [-.05]); pts.append(V(x,0,min(z,pts[-1][2]-.004)+.004))
        Q=smooth(np.array(pts),4); Q=np.stack([np.interp(np.linspace(0,len(Q)-1,40),np.arange(len(Q)),Q[:,i]) for i in range(3)],1); out.append(webbing('leg%+d'%s,smooth(Q,6),V(0,1,0),.040,'pelvis',out=V(.0,0,-.2)))
    return out
def adjuster(p):
    d=smax(np.abs(p[:,1])-.031,smax(np.abs(p[:,2])-.0205,np.abs(p[:,0]-.0030)-.0016,.0012),.003)
    for z in(-.0095,.0095): d=np.maximum(d,-np.maximum(np.abs(p[:,1])-.0245,np.abs(p[:,2]-z)-.0048))
    return np.minimum(d,smax(np.abs(p[:,1])-.027,np.hypot(p[:,0]-.0050,p[:,2])-.0030,.001))
def P_steel(q): return P.Coat(len(q),(.30,.30,.31),.30)
def tethers(Hn):
    o=[]; R,t=frame('chest')
    for s in(1,-1):
        P0,n=H.shell(np.array([H.HANSA*s]),np.array([H.HANSS]),np.array([.004])); a=posed(P0[0],'head'); nw=R0['head']@n[0]; b=R@V(-.075,s*.1120,.610)+t; b2=R@V(-.110,s*.094,.605)+t; m=(a+b)/2+nw*.003; Q=smooth(np.array([np.interp(np.linspace(0,3,24),range(4),c) for c in np.array([a,m,b,b2]).T]).T,3); o.append(webbing('tether%+d'%s,Q,V(0,0,1),.017,'neck',.0018,out=V(-.2,0,.6)))
        T=turn(nw,V(0,0,1)); o.append(sdf('post%+d'%s,lambda p: np.minimum(smax(np.hypot(p[:,1],p[:,2])-.0125,np.abs(p[:,0]-.001)-.0040,.002),smax(np.hypot(p[:,1],p[:,2])-.0060,np.abs(p[:,0]-.004)-.0055,.002)),V(-.006,-.016,-.016),V(.013,.016,.016),.0010,'head',P_steel,to=lambda p,T=T,a=a: p@T.T+a,metal=1))
    return o
def pivots():
    o=[]
    for s in(1,-1):
        a,s_=H.HA,H.HS; P0,n=H.shell(np.array([a*s]),np.array([s_]),np.array([.0010])); T=turn(R0['head']@n[0],R0['head']@V(0,0,1)); at=posed(P0[0],'head'); d=lambda p: np.maximum(smax(np.hypot(p[:,1],p[:,2])-.0190,np.abs(p[:,0]-.0015)-.0030,.0025),-np.maximum(np.abs(p[:,2])-.0014,np.maximum(np.abs(p[:,1])-.010,.0032-p[:,0]))); o.append(sdf('pivot%+d'%s,d,V(-.004,-.023,-.023),V(.008,.023,.023),.0011,'head',lambda q: P.Coat(len(q),P.DARK,.35),to=lambda p,T=T,at=at: p@T.T+at))
    return o
SP=[(math.radians(a)) for a in(0,180,270)]
def wheel(p):
    """Dished three-spoke wheel; x right... here: x across, y up, z towards the driver, rim centre in z=0."""
    x,y,z=p.T; r=np.hypot(x,y); d=np.hypot(r-B.RIM,z)-G.GRIP; dish=-.052*sm(.150,.045,r); th=np.full(len(p),9.)
    for a in SP: u=x*math.cos(a)+y*math.sin(a); w=-x*math.sin(a)+y*math.cos(a); sp=smax(np.abs(w)-(.017+.012*sm(.10,.04,u)),smax(u-.168,-u,.002),.004); sl=np.maximum(np.abs(w)-.0065,np.abs(u-.098)-.032); sp=smax(sp,-sl,.002); th=np.minimum(th,sp)
    hub=r-.046; pl=smax(smin(th,hub,.016),np.abs(z-dish)-.0022,.0014); d=smin(d,pl,.004); bt=smax(r-.026,np.abs(z+.044)-.010,.004); rg=smax(np.abs(r-.0345)-.0045,np.abs(z+.0475)-.0035,.002); d=np.minimum(d,np.minimum(bt,rg))
    a=np.arctan2(y,x); k=np.round(a/(math.pi/3))*math.pi/3; d=np.minimum(d,smax(np.hypot(x-.0400*np.cos(k),y-.0400*np.sin(k))-.0030,np.abs(z+.0480)-.0032,.001)); col=smax(r-.030,np.abs(z+.098)-.046,.004); return np.minimum(d,col)
def P_wheel(q):
    o=P.Coat(len(q),(.013,.013,.0145),.93); x,y,z=q.T; r=np.hypot(x,y); rim=np.hypot(r-B.RIM,z)<G.GRIP+.0016; a=np.arctan2(y,x); o.lay(~rim*1.,(.018,.018,.020),0.,.38); m=rim&(np.abs(a-math.pi/2)*B.RIM<.011); o.lay(m*1.,P.ACC,1.,.8); o.h+=rim*.00012*np.sin(a*1900)*np.sin(z*2100); back=rim&(r<B.RIM); s=np.where(back,np.abs(z-.004),9); on=np.abs((a*B.RIM/.0062)%1-.5)<.33; k=sm(.0013,.0005,s)*on; o.lay(k,P.ACC,1.,.6); o.h+=.0005*k-.0006*sm(.0020,.0006,s)*~on
    bt=(r<.0262)&(z>-.056); o.lay(bt*1.,(.010,.010,.011),0.,.30); w=bt&(z>-.0345); rr=np.hypot(x,y+.001); sun=(rr<.0145)&((y>-.001)|(((-y-.001)/.0040)%1<.62)); o.lay((w&sun)*1.,P.ACC,1.,.35); bo=(np.abs(r-.0400)<.0034)&(z>-.0470); o.lay(bo*1.,(.34,.34,.35),0.,.28); return o
def steering():
    M=np.stack([V(0,-1,0),B.UP,B.AX],1)*1.; v,F=B.nets(wheel,V(-.20,-.20,-.150),V(.20,.20,.024),.0022); n=normals(v,F); F=F if (wheel(v+n*.0008)-wheel(v-n*.0008)).sum()>0 else F[:,::-1]
    if np.linalg.det(M)<0: F=F[:,::-1]
    w=np.zeros((len(v),len(NB))); p=Part('wheel',v@M.T+B.HUB,F,v,w,P_wheel); p.k['wheel']=1; return p
def extras(D):
    S=suit(D,1); d=np.load(D+'/suit/suit.npz'); Hn=sdf('hans',hans,V(-.20,-.16,.36),V(.16,.16,.68),.0030,'chest',P_hans,gloss=1)
    return [collar(d),neck(D+'/suit/body.npz'),Hn]+belts(S,Hn)+tethers(Hn)+boots()+pivots()+[steering()]
