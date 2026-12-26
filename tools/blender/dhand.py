"""A gloved hand closed around the rim of the wheel. Coordinates: r outward from the hub, u up along the rim, n towards the driver; the rim's centre line is the u axis.
The other hand is its mirror picture. dhand.py <out folder> -> hand.npz"""
import sys, os, math, numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import dbody as B
from dbody import V,sm,smin,unit
GRIP=.0165   # half thickness of the leather rim
# Bones in mm from the tip inwards, tip flesh first: means of 66 adults on X-ray (Buryanov and Kotiuk 2010). MAN: a man's hand is a little larger; KNIT: the glove at the tip.
REAL=dict(thumb=(5.67,21.67,31.57,46.22),index=(3.84,15.82,22.38,39.78),middle=(3.95,17.40,26.33,44.63),ring=(3.95,17.30,25.65,41.37),little=(3.73,15.96,18.11,32.74)); MAN=1.03; KNIT=1.5
def bones(name,cap):
    """Lengths from the knuckle outwards. The last one stops where the round end (cap) takes over, so that the finger is as long as a real one in a glove."""
    q=[x*MAN*1e-3 for x in REAL[name]]; return tuple(q[:1:-1])+(q[0]+q[1]+KNIT*1e-3-cap,)
# finger: place of the knuckle along the rim, how far round it stands, thickness at knuckle, middle and tip, glove included
FING=[(u,a,bones(n,r[2]*.94),r) for n,u,a,r in(('index',.0330,-2,(.0112,.0100,.0088)),('middle',.0118,-6,(.0114,.0102,.0090)),('ring',-.0093,-4,(.0109,.0097,.0087)),('little',-.0295,5,(.0099,.0086,.0079)))]
SPOKE=.0032  # from the middle of the rim to the far side of a spoke
def curl(u,deg,L,rad):
    """Close a finger as far as the rim lets it: every bone lies tangent to the leather."""
    R0=GRIP+.0008; a=math.radians(deg); p=np.array([math.cos(a),math.sin(a)])*(.0360); P=[p]
    for l,r in zip(L,((rad[0]+rad[1])/2,(rad[1]+rad[2])/2,rad[2])):
        R=R0+r*.93; d=np.linalg.norm(p); d=max(d,R+1e-5); g=math.asin(min(1,R/d)); inw=-p/np.linalg.norm(p); c,s=math.cos(g),math.sin(g); q=np.array([inw[0]*c-inw[1]*s,inw[0]*s+inw[1]*c]); alt=np.array([inw[0]*c+inw[1]*s,-inw[0]*s+inw[1]*c])
        cr=lambda v: p[0]*v[1]-p[1]*v[0]; q=q if cr(q)<0 else alt; p=p+q*l; P.append(p)
    # level with a spoke the fingertip rests against its far side
    top=-(rad[2]+SPOKE)
    if abs(u)<.024 and P[-1][1]>top: h=top-P[-2][1]; P[-1]=P[-2]+np.array([-math.sqrt(L[-1]**2-h*h),h])
    return P
WR=V(.041,-.031,.070)
def frame():
    P,t,o,n=B.grip('R'); Rr,H=B.pose(); M=np.stack([o,t,n]); return M@(H['farmR']-P)   # elbow, in hand coordinates
ELB=frame(); FA=unit(WR-ELB)      # forearm, pointing at the hand
CH=[]                            # chains of joints
for k,(u,deg,L,rad) in enumerate(FING): lean=[-.0008,-.0018,-.0030,-.0040][k]; CH.append(([V(q[0],u+lean*j,q[1]) for j,q in enumerate(curl(u,deg,L,rad))],rad))
def rim(f,th,R):
    """A point R away from the middle of the leather: f metres along the rim, th degrees round it (0 outside, 90 towards the driver). The rim is a circle, so it bends away under a straight thumb."""
    a=f/B.RIM; e=V(math.cos(a),math.sin(a),0); return e*B.RIM-V(B.RIM,0,0)+R*(math.cos(math.radians(th))*e+math.sin(math.radians(th))*V(0,0,1))
def reach(p,th,R,l):
    """The next joint of the thumb: l from the last one, resting R from the middle of the rim."""
    a,b=p[1]*.6,.13
    for _ in range(50): m=(a+b)/2; a,b=(m,b) if np.linalg.norm(rim(m,th,R)-p)<l else (a,m)
    return rim(a,th,R)
# the thumb bends at both joints and lays its pad on the driver's side of the rim
TR=(.0150,.0124,.0110,.0096); MC,PP,DP=bones('thumb',TR[3])
T0=V(.0395,-.0060,.0560); T1=T0+unit(rim(.0280,56,.0380)-T0)*MC; T2=reach(T1,82,GRIP+TR[2]+.0012,PP); T3=reach(T2,114,GRIP+TR[3]*.88,DP)
TH=([T0,T1,T2,T3],TR)
def bone(p,a,b,ra,rb): d=b-a; t=np.clip(((p-a)@d)/(d@d),0,1); q=p-a-t[:,None]*d; l=np.linalg.norm(q,axis=1); return l-(ra+(rb-ra)*t),t,q,l
def finger(p,k,full=False):
    J,rad=CH[k] if k<4 else TH; r=[rad[0],rad[1],rad[2],rad[2]*.94] if k<4 else list(rad); d=np.full(len(p),9.); ax=np.zeros(len(p)); an=np.zeros(len(p)); s0=0; tot=sum(np.linalg.norm(b-a) for a,b in zip(J[:-1],J[1:]))
    for j,(a,b) in enumerate(zip(J[:-1],J[1:])):
        e,t,q,l=bone(p,a,b,r[j],r[j+1]); L=np.linalg.norm(b-a); side=unit(np.cross(b-a,V(0,1,0))) if k<4 else unit(np.cross(b-a,V(1,0,.3))); up=unit(np.cross(side,b-a)); m=e<d; ax=np.where(m,s0+t*L,ax); an=np.where(m,np.arctan2(q@side,q@up),an); d=np.minimum(d,e) if j==0 else smin(d,e,.0025 if k<4 else .0070); s0+=L
    if not full: return d
    return d,ax,an,tot
def web(p,k):
    """The skin between thumb and index finger: a thin sheet, hollow along its free edge, that ends below the side of the finger, so the knuckle stays the outline."""
    a,b,c=V(.0385,-.006,.054),k+V(-.0040,-.0078,.0050),TH[0][1]+V(.0015,-.0050,-.0010); n=unit(np.cross(b-a,c-a)); q=p-a; h=np.abs(q@n); e1,e2=b-a,c-a; A=np.array([[e1@e1,e1@e2],[e1@e2,e2@e2]]); w=np.linalg.solve(A,np.stack([q@e1,q@e2])); u,v=np.clip(w[0],0,None),np.clip(w[1],0,None); t=u+v; hol=1-.10*np.clip(4*u*v/np.maximum(t*t,1e-9),0,1); o=np.maximum(t/hol,1); u,v=u/o,v/o
    return np.linalg.norm(q-u[:,None]*e1-v[:,None]*e2,axis=1)-(.0085-.0015*np.clip(t,0,1))
def glove(p):
    d=np.full(len(p),9.)
    for k in range(4):
        f,ax,an,tot=finger(p,k,True)
        seam=np.exp(-((np.abs(np.abs(an)-.12))/.13)**2)*sm(.010,.022,ax)*.0009                       # seams run along both sides, outside as on race gloves
        J=CH[k][0]; L=[np.linalg.norm(b-a) for a,b in zip(J[:-1],J[1:])]; pad=sum(np.exp(-((ax-c)/w)**2)*h for c,w,h in((L[0]*.52,.0135,.0011),(L[0]+L[1]*.5,.0085,.0008)))*(np.cos(an-math.pi/2)<-.35)
        cre=sum(np.exp(-((ax-c)/.0016)**2)*h for q in(L[0],L[0]+L[1]) for c,h in((q-.0042,.0007),(q,.0010),(q+.0042,.0007)))
        d=smin(d,f-seam-pad+cre,.0022)
    J=[c[0][0] for c in CH]; palm=np.full(len(p),9.)
    for k,(q,rr,tw) in enumerate(zip(J,(.0098,.0108,.0104,.0094),(.010,.003,-.004,-.011))): palm=smin(palm,bone(p,WR+V(-.001,tw*1.3,-.006),q+V(.0010,(-.0022,0,0,.0012)[k],0),.0175,rr)[0],.009)
    palm=smin(palm,bone(p,V(.037,-.036,.062),V(.028,-.030,.028),.0165,.0125)[0],.012)                # heel of the hand
    d=smin(d,palm,.0095); t=finger(p,4); t=smin(t,bone(p,V(.040,-.012,.058),T1,.0165,.0140)[0],.010); d=smin(d,t,.0075)
    d=smin(d,web(p,J[0]),.0090)
    # wrist and gauntlet: a strap over the wrist, a cuff that opens over the sleeve
    s=(p-WR)@-FA; rad=np.linalg.norm(p-WR+s[:,None]*FA,axis=1); up=unit(V(0,1,0)-(V(0,1,0)@FA)*FA); sd=np.cross(FA,up); a_=np.arctan2((p-WR)@sd,(p-WR)@up); sq=1+.10*np.cos(2*a_)*-(1-sm(.0,.05,s))
    rr=np.interp(s,[-.012,.004,.020,.036,.058,.086],[.0265,.0285,.0292,.0315,.0335,.0345])*sq; tube=np.maximum(rad-rr,np.maximum(-s-.010,s-.086)); wr_=.0008*np.sin(s*330+2*np.sin(a_*2))*sm(.026,.036,s)*(1-sm(.07,.08,s)); tube+=wr_
    strap=np.maximum(np.abs(s-.0165)-.0115,np.abs(rad-rr-.0010)-.0011); tab=np.maximum(np.maximum(np.abs(s-.0165)-.0100,np.abs(a_+.55)*.031-.018),np.abs(rad-rr-.0030)-.0012); hem=np.maximum(np.abs(s-.0800)-.0050,np.abs(rad-rr+.0012)-.0026)
    d=smin(d,tube,.010); d=smin(d,strap,.0012); d=smin(d,tab,.0008); d=smin(d,hem,.0012)
    hole=np.maximum(rad-rr+.0040,.050-s); return np.maximum(d,-hole)
if __name__=='__main__':
    O=os.path.abspath(sys.argv[sys.argv.index('--')+1]); os.makedirs(O,exist_ok=True); h=float(os.environ.get('CELL','.0012')); lo=np.minimum(WR,WR-FA*.092)-.052; hi=np.maximum(WR,WR-FA*.092)+.052; lo=np.minimum(lo,V(-.056,-.055,-.052)); hi=np.maximum(hi,V(.066,.105,.10))
    v,f=B.nets(glove,lo,hi,h); f=f[:,::-1]; print('HAND',len(v),len(f),np.round(v.min(0),3),np.round(v.max(0),3)); M=np.stack(B.grip('R')[1:]); W_=np.stack([v[:,1],v[:,0],v[:,2]],1)@M   # world, around the rim
    c=W_[f]; vol=(np.cross(c[:,0],c[:,1])*c[:,2]).sum()+(np.cross(c[:,0],c[:,2])*c[:,3]).sum(); f=f if vol>0 else f[:,::-1]
    np.savez_compressed(O+'/hand.npz',local=v,seated=W_,faces=f)
