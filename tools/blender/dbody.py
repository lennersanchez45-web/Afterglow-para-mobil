"""The driver's body: measured proportions as an implicit surface, a skeleton, and the seated pose at the wheel.
Lengths are medians of the 4,082 men of the ANSUR II survey (sitting height 918, acromion to elbow 335, elbow to wrist 267, bideltoid 509, chest 1056,
hip breadth seated 378, head 154 by 200, hand 193 by 88 mm). Metres; x forward, y to the driver's left, z up; the origin lies between the hip joints."""
import numpy as np, math
V=lambda *a: np.array(a,float)
def sm(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def unit(v): v=np.asarray(v,float); return v/np.linalg.norm(v)
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
def cone(p,a,b,ra,rb):
    """Limb with a radius that changes along its length."""
    a,b=np.asarray(a,float),np.asarray(b,float); d=b-a; t=np.clip(((p-a)@d)/(d@d),0,1); return np.linalg.norm(p-a-t[:,None]*d,axis=1)-(ra+(rb-ra)*t)
def limb(p,a,b,keys):
    a,b=np.asarray(a,float),np.asarray(b,float); d=b-a; t=np.clip(((p-a)@d)/(d@d),0,1); return np.linalg.norm(p-a-t[:,None]*d,axis=1)-np.interp(t,*zip(*keys))
def egg(p,c,r): q=(p-c)/r; l=np.linalg.norm(q,axis=1); return (l-1)*l/np.maximum(np.linalg.norm(q/r,axis=1),1e-6)

# ------------------------------------------------------------------ skeleton, standing with the arms 45 degrees out
C45=math.sqrt(.5); ARM=V(0,C45,-C45)
SH=V(-.012,.180,.500); EL=SH+ARM*.305; WR=EL+ARM*.262; GR=WR+ARM*.082
HIP=V(0,.088,0); KN=HIP+V(.0,.012,-.415); AN=KN+V(-.012,.0,-.415); TOE=AN+V(.17,.02,-.045)
WAIST=V(-.018,0,.14); NECK=V(-.030,0,.575); HEAD=V(-.008,0,.665); CROWN=V(0,0,.85)
mir=lambda v: v*V(1,-1,1)
BONES={'pelvis':(V(-.01,0,-.02),WAIST,None),'chest':(WAIST,NECK,'pelvis'),'neck':(NECK,HEAD,'chest'),'head':(HEAD,CROWN,'neck')}
for s,f in(('L',lambda v:v),('R',mir)):
    BONES.update({'uarm'+s:(f(SH),f(EL),'chest'),'farm'+s:(f(EL),f(WR),'uarm'+s),'hand'+s:(f(WR),f(GR),'farm'+s),'thigh'+s:(f(HIP),f(KN),'pelvis'),'shin'+s:(f(KN),f(AN),'thigh'+s),'foot'+s:(f(AN),f(TOE),'shin'+s)})
# trunk sections: height, half breadth, half depth, centre forward, squareness
TR=np.array([(-.095,.110,.075,-.020,2.2),(-.03,.166,.112,-.022,2.4),(.03,.171,.116,-.022,2.5),(.09,.161,.108,-.014,2.5),(.15,.150,.104,-.006,2.4),(.22,.147,.108,-.004,2.3),(.30,.158,.118,-.006,2.4),(.38,.168,.124,-.008,2.5),(.44,.170,.116,-.014,2.6),(.49,.168,.092,-.020,2.5),(.53,.135,.070,-.026,2.3),(.565,.085,.060,-.030,2.1),(.60,.062,.060,-.030,2.)])
def trunk(p):
    z=np.clip(p[:,2],TR[0,0],TR[-1,0]); w,d,c,n=[np.interp(z,TR[:,0],TR[:,k]) for k in(1,2,3,4)]; x=(p[:,0]-c)/d; y=p[:,1]/w; r=(np.abs(x)**n+np.abs(y)**n)**(1/n)+1e-9; l=np.hypot(p[:,0]-c,p[:,1]); side=l*(1-1/r); over=np.maximum(np.abs(p[:,2]-z),0); return np.where(over>0,np.hypot(np.maximum(side,0),over),side)
def body(p,hands=False):
    q=p.copy(); q[:,1]=np.abs(q[:,1]); d=trunk(q)
    d=smin(d,limb(q,V(-.035,.035,.60),V(-.020,.175,.522),[(0,.055),(.5,.042),(1,.034)]),.05)            # trapezius
    d=smin(d,egg(q,V(.052,.080,.395),V(.066,.092,.070)),.05)                                            # chest
    d=smin(d,egg(q,V(-.080,.085,.40),V(.050,.085,.12)),.05)                                              # shoulder blades
    d=smin(d,egg(q,V(-.062,.080,-.045),V(.078,.088,.090)),.05)                                           # seat
    d=smin(d,egg(q,SH+V(.002,.010,-.014),V(.058,.054,.068)),.055)                                        # deltoid
    d=smin(d,limb(q,SH,EL,[(0,.053),(.2,.054),(.55,.051),(.85,.044),(1,.043)]),.035)
    d=smin(d,egg(q,SH+ARM*.165+V(.016,0,.002),V(.040,.066,.066)),.05)                                     # biceps
    d=smin(d,limb(q,EL,WR,[(0,.044),(.18,.049),(.45,.044),(.8,.032),(1,.028)]),.02)
    d=smin(d,limb(q,HIP+V(0,.012,0),KN,[(0,.092),(.18,.094),(.5,.083),(.85,.063),(1,.060)]),.05)
    d=smin(d,limb(q,KN,AN,[(0,.058),(.12,.054),(.34,.060),(.65,.046),(.9,.036),(1,.037)]),.03); d=smin(d,egg(q,KN+(AN-KN)*.30+V(-.022,0,0),V(.046,.048,.10)),.03)
    d=smin(d,limb(q,V(-.030,0,.56),V(-.012,0,.70),[(0,.066),(.5,.060),(1,.060)]),.04)                    # neck
    d=smin(d,egg(q,V(.004,0,.745),V(.100,.077,.115)),.03); d=smin(d,egg(q,V(.045,0,.690),V(.052,.052,.060)),.03)
    if hands: d=smin(d,limb(q,WR,GR,[(0,.030),(1,.036)]),.02)
    return d
def nets(f,lo,hi,h,cap=2_000_000):
    """Naive surface nets: the zero surface of f as smooth quads."""
    lo=np.asarray(lo,float); n=(np.ceil((np.asarray(hi)-lo)/h)+1).astype(int); G=[lo[k]+h*np.arange(n[k]) for k in range(3)]; D=np.empty(n,np.float32); m=max(1,cap//(n[1]*n[2]))
    for a in range(0,n[0],m): X=np.stack(np.meshgrid(G[0][a:a+m],G[1],G[2],indexing='ij'),-1).reshape(-1,3); D[a:a+m]=f(X).reshape(-1,n[1],n[2])
    S=D<0; c=np.zeros(n-1,int); P=np.zeros((*(n-1),3),np.float32); K=np.zeros(n-1,np.float32); O=[(i,j,k) for i in(0,1) for j in(0,1) for k in(0,1)]; at=lambda A,o: A[o[0]:n[0]-1+o[0],o[1]:n[1]-1+o[1],o[2]:n[2]-1+o[2]]
    for a in O:
        for ax in range(3):
            if a[ax]: continue
            b=list(a); b[ax]=1; A,B=at(D,a),at(D,b); x=at(S,a)!=at(S,b); t=np.where(x,A/np.where(x,A-B,1),0)
            for q in range(3): P[...,q]+=np.where(x,a[q]+(t if q==ax else 0),0)
            K+=x
    live=K>0; idx=np.full(n-1,-1); idx[live]=np.arange(live.sum()); vs=lo+h*(np.argwhere(live)+P[live]/K[live][:,None]); F=[]
    for ax in range(3):
        u,v=[(1,2),(2,0),(0,1)][ax]; sl=[slice(None)]*3; sl[ax]=slice(0,n[ax]-1); s2=list(sl); s2[ax]=slice(1,n[ax]); x=S[tuple(sl)]!=S[tuple(s2)]; I=np.argwhere(x); I=I[(I[:,u]>0)&(I[:,v]>0)&(I[:,u]<n[u]-1)&(I[:,v]<n[v]-1)]; ins=S[tuple(I.T)]; g=lambda du,dv: idx[tuple((I-np.eye(3,dtype=int)[u]*du-np.eye(3,dtype=int)[v]*dv).T)]
        q=np.stack([g(1,1),g(0,1),g(0,0),g(1,0)],1); F.append(np.where(ins[:,None],q,q[:,::-1]))
    return vs,np.concatenate(F)

# ------------------------------------------------------------------ seated at the wheel
RIM=.170; TILT=.42; HUB=V(.372,0,.352)      # steering wheel: radius, lean, centre seen from the hips
AX=V(-math.cos(TILT),0,math.sin(TILT)); UP=V(math.sin(TILT),0,math.cos(TILT))   # axis towards the driver, and up along the wheel
def turn(a,b):
    """Smallest rotation from direction a to b."""
    a,b=unit(a),unit(b); v=np.cross(a,b); c=a@b; K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+K+K@K/(1+c)
def ry(a): c,s=math.cos(a),math.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def about(k,a): k=unit(k); K=np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]); return np.eye(3)+math.sin(a)*K+(1-math.cos(a))*K@K
def grip(side,a=0.):
    """Where the hand holds the rim: frame (up along the rim, outward, towards the driver) and the point on the rim's centre line."""
    e=1 if side=='L' else -1; th=(math.pi if side=='L' else 0.)+a   # a: wheel turned to the right is positive, as the driver sees it
    out=V(0,1,0)*(-math.cos(th))+UP*(-math.sin(th)); tan=np.cross(out,AX)*e; return HUB+out*RIM,tan,out,AX
def ik(S,W,L1,L2,pole):
    d=W-S; l=min(np.linalg.norm(d),(L1+L2)*.999); u=unit(d); c=(L1*L1+l*l-L2*L2)/(2*L1*l); h=L1*math.sqrt(max(0,1-c*c)); q=pole-(pole@u)*u; return S+u*L1*c+unit(q)*h
RECL=dict(pelvis=math.radians(-34),chest=math.radians(-22),neck=math.radians(-4),head=math.radians(3))
def wrist(side,a=0.):   # the wrist sits behind and outside the rim, level with it, so that the forearm runs straight into the back of the hand
    P,t,o,n=grip(side,a); return P+n*.070+o*.041-t*.031
def pose(a=0.,yaw=0.,lean=0.):
    """World rotation and head of every bone when the wheel is turned by a."""
    R={};H={}; R['pelvis']=ry(RECL['pelvis']); H['pelvis']=R['pelvis']@BONES['pelvis'][0]
    def put(b,Rw): par=BONES[b][2]; R[b]=Rw; H[b]=H[par]+R[par]@(BONES[b][0]-BONES[par][0])
    put('chest',about(V(1,0,0),lean)@ry(RECL['chest'])); put('neck',about(V(1,0,0),lean*.4)@about(V(0,0,1),yaw*.4)@ry(RECL['neck'])); put('head',about(V(0,0,1),yaw)@ry(RECL['head']))
    for s in 'LR':
        e=1 if s=='L' else -1; b='uarm'+s; put(b,np.eye(3)); S=H[b]; W=wrist(s,a); E=ik(S,W,.305,.262,V(-.05,.52*e,-.86)); d0=ARM*V(1,e,1)
        # the elbow bends in one plane: turn the arm so that its hinge lies square to that plane
        def frame(d,h): z=unit(d); y=unit(h-(h@z)*z); return np.stack([np.cross(y,z),y,z],1)
        h1=unit(np.cross(E-S,W-E)); h0=unit(np.cross(d0,V(1,0,0)))
        R[b]=frame(E-S,h1)@frame(d0,h0).T; put('farm'+s,frame(W-E,h1)@frame(d0,h0).T); P,t,o,n=grip(s,a); put('hand'+s,np.eye(3)); R['hand'+s]=turn(d0,P-W)
        T=unit(V(math.cos(.33),.10*e,math.sin(.33))); put('thigh'+s,turn(V(0,.012*e,-.415),T)); q=unit(V(math.cos(.50),-.02*e,-math.sin(.50))); put('shin'+s,turn(V(-.012,0,-.415),q)); put('foot'+s,ry(math.radians(-54)))
    return R,H
def place(b,R,H,p): return (np.asarray(p)-BONES[b][0])@R[b].T+H[b]
# ------------------------------------------------------------------ bending a skin through the skeleton (dual quaternions keep the joints round)
def quat(M):
    M=np.asarray(M); w=math.sqrt(max(0,1+M[0,0]+M[1,1]+M[2,2]))/2
    if w>.05: return np.array([w,(M[2,1]-M[1,2])/(4*w),(M[0,2]-M[2,0])/(4*w),(M[1,0]-M[0,1])/(4*w)])
    i=int(np.argmax(np.diag(M))); j,k=(i+1)%3,(i+2)%3; t=math.sqrt(max(0,1+M[i,i]-M[j,j]-M[k,k])); q=np.zeros(4); q[1+i]=t/2; q[0]=(M[k,j]-M[j,k])/(2*t); q[1+j]=(M[j,i]+M[i,j])/(2*t); q[1+k]=(M[k,i]+M[i,k])/(2*t); return q
def qmul(a,b): a,b=np.asarray(a),np.asarray(b); w,v,W,U=a[...,:1],a[...,1:],b[...,:1],b[...,1:]; return np.concatenate([w*W-(v*U).sum(-1,keepdims=True),w*U+W*v+np.cross(v,U)],-1)
def qmat(q): w,x,y,z=q/np.linalg.norm(q); return np.array([[1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],[2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],[2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]])
def slerp(q,t): w=np.clip(q[0],-1,1); q=q if w>=0 else -q; a=math.acos(np.clip(q[0],-1,1)); n=q[1:]/(np.linalg.norm(q[1:])+1e-12); return np.concatenate([[math.cos(a*t)],n*math.sin(a*t)])
def between(t,R1):
    """The pose a share t of the way from standing to R1, joint by joint."""
    R={};H={}
    for b,(h,_,par) in BONES.items(): L=qmat(slerp(quat(R1[b] if par is None else R1[par].T@R1[b]),t)); R[b]=L if par is None else R[par]@L; H[b]=R[b]@h if par is None else H[par]+R[par]@(h-BONES[par][0])
    return R,H
def bend(p,W,R,H,n=None):
    """Positions (and normals) of a skin with weights W in the pose R,H."""
    Q=[];D=[]
    for b in BONES: q=quat(R[b]); t=H[b]-R[b]@BONES[b][0]; Q.append(q); D.append(.5*qmul(np.concatenate([[0],t]),q))
    Q=np.array(Q); D=np.array(D); piv=Q[W.argmax(1)]; s=np.sign(piv@Q.T); s[s==0]=1; w=W*s; q=w@Q; d=w@D; l=np.linalg.norm(q,axis=1)[:,None]; q/=l; d/=l; rot=lambda v: v+2*np.cross(q[:,1:],np.cross(q[:,1:],v)+q[:,:1]*v); t=2*(q[:,:1]*d[:,1:]-d[:,:1]*q[:,1:]+np.cross(q[:,1:],d[:,1:])); o=rot(p)+t
    return o if n is None else (o,rot(n))
if __name__=='__main__':
    R,H=pose()
    for b in BONES: print(f'{b:8}',np.round(H[b],3),'->',np.round(place(b,R,H,BONES[b][1]),3))
