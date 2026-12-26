"""The helmet: outline taken from side photographs of closed car-racing helmets, scaled to the measured head inside (154 by 200 mm plus 45 mm of foam and shell).
Everything sits on one surface shell(a, s): a runs from the front round to the back, s from the crown down to the lower edge. No maker's shape details or marks."""
import sys, os, math, numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from dbody import V,sm,unit
K=.00061; X=lambda px: -.141+(628-px)*K; Z=lambda py: .897-(py+5)*K
# outline in the photograph: front, back, half width and its height
FR=[(400,-5),(345,3),(290,31),(248,73),(218,118),(196,160),(173,205),(147,255),(121,303),(110,345),(114,395),(128,440),(142,462)]
BK=[(400,-5),(468,10),(525,45),(566,88),(597,135),(617,180),(627,225),(627,268),(619,310),(607,348),(591,385),(573,412),(560,427)]
SD=[(0,.897),(.044,.888),(.078,.864),(.101,.834),(.1155,.802),(.1235,.770),(.1262,.739),(.1262,.709),(.1245,.683),(.1212,.659),(.1160,.637),(.1090,.619),(.1020,.609)]
FR=np.array([(X(a),Z(b)) for a,b in FR]); BK=np.array([(X(a),Z(b)) for a,b in BK]); SD=np.array(SD); NK=len(FR)
def spl(P,s):
    """Smooth curve through the rows of P, s from 0 to 1."""
    t=np.clip(np.asarray(s,float),0,1)*(len(P)-1); i=np.minimum(t.astype(int),len(P)-2); u=(t-i)[...,None]; Q=np.concatenate([(2*P[:1]-P[1:2])*[1,0]+P[1:2]*[0,1],P,2*P[-1:]-P[-2:-1]]); a,b,c,d=Q[i],Q[i+1],Q[i+2],Q[i+3]; return .5*(2*b+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*b-a-3*c+d)*u**3)
def base(a,s):
    f,b,w=spl(FR,s),spl(BK,s),spl(SD,s); a=np.asarray(a,float); ca,sa=np.cos(a),np.sin(a); fr=ca>=0; low=sm(.55,.80,s); n=2.10+.20*low*np.clip(ca,0,1)**2; xm=-.004-.004*low; p=np.abs(ca)**(2/n); q=np.abs(sa)**(2/n); e=np.where(fr[...,None],f,b); return np.stack([xm*(1-p)+e[...,0]*p,np.sign(sa)*w[...,0]*q,w[...,1]*(1-p**1.3)+e[...,1]*p**1.3],-1)
def shell(a,s,h=0.):
    e=1e-3; P=base(a,s); s1,s0=np.minimum(s+e,1),np.maximum(s-e,.004); da=base(np.asarray(a)+e,np.maximum(s,.004))-base(np.asarray(a)-e,np.maximum(s,.004)); ds=base(a,s1)-base(a,s0); n=np.cross(ds,da); n/=np.linalg.norm(n,axis=-1)[...,None]+1e-12; return P+n*np.asarray(h)[...,None],n
# ------------------------------------------------------------------ places on the shell
def along(q): return np.array([(x,z) for x,z in q])
PIV=(X(378),Z(168))   # visor hinge, seen from the side
def side(a,s): P=base(a,s); return P[...,0],P[...,2]
def find(x,z,tail=False):
    """Shell coordinates of a point seen from the side."""
    a,s=(2.2 if tail else 1.2),.5
    for _ in range(60):
        P=base(np.array(a),np.array(s)); r=np.array([x-P[0],z-P[2]]); e=1e-4; J=np.stack([(base(np.array(a+e),np.array(s))-P)[[0,2]]/e,(base(np.array(a),np.array(s+e))-P)[[0,2]]/e],1); d=np.linalg.lstsq(J+1e-6*np.eye(2),r,rcond=None)[0]; a=float(np.clip(a+np.clip(d[0],-.15,.15),.02,math.pi-.02)); s=float(np.clip(s+np.clip(d[1],-.08,.08),.01,.995))
    return a,s
# visor edges as s over the angle a: upper and lower
VA=1.60; HA,HS=find(*PIV)
def vis_top(a): a=np.abs(a); return np.interp(a,[0,.5,.95,1.25,1.45,VA],[.395,.392,.382,.372,.376,.42])
def vis_bot(a): a=np.abs(a); return np.interp(a,[0,.35,.7,.95,1.15,1.30,1.45,VA],[.675,.672,.662,.648,.625,.570,.500,.43])
def smooth1(f,a,w=.07): return sum(k*f(a+d*w) for d,k in((-1.5,.1),(-.75,.22),(0,.36),(.75,.22),(1.5,.1)))
def port(a,s):
    """Signed distance (in s) inside the visor outline, positive inside."""
    return np.minimum(s-smooth1(vis_top,a),smooth1(vis_bot,a)-s)
def relief(a,s):
    """Pressed and moulded detail of the shell, metres outward."""
    A=np.abs(a); L=.42; h=np.zeros(np.broadcast(a,s).shape); P=base(A,s); x,y,z=P[...,0],P[...,1],P[...,2]
    q=np.where(A<VA+.02,port(A,s)*L,-1.); h-=.0032*sm(-.0065,-.0035,q)                                             # the shell steps back around the visor
    h-=.0016*sm(-.0005,.0005,q)
    d=np.abs(s-(.90+.02*np.cos(a)))*L; h+=.0022*sm(.70,1.6,A)*np.exp(-(np.maximum(0,d-.010)/.006)**2)*sm(math.pi+.2,2.4,A)   # reinforced edge
    k=np.hypot((A-.0)*.13,(s-.780)*L*1.6); h-=.0060*sm(.030,.020,k)                         # chin intake
    for a0,s0 in((.62,.800),): u=(A-a0)*.125; v=(s-s0)*L; h-=.0040*sm(.0045,.0025,np.maximum(np.abs(u)-.018,0)+np.abs(v-u*.25)*1.)
    h+=.0014*np.exp(-((np.abs(y)-(.024+.030*sm(.06,-.10,x)))/.0026)**2)*sm(.16,.24,s)*sm(.86,.76,s)*sm(.055,.01,x)*(z>.70)       # two ridges that run back over the crown
    h+=.0040*sm(1.9,2.6,A)*np.exp(-((s-.700)/.030)**2)*(1-sm(.70,.735,s)*.6)                   # lip across the back that lets the air go cleanly
    for a0,s0,r in((2.15,.735,.0036),(1.02,.815,.0040)): h+=.0018*sm(r+.0008,r-.0004,np.hypot((A-a0)*.125,(s-s0)*L))
    g=np.hypot((A-HANSA)*.125,(s-HANSS)*L); h-=.0010*sm(.019,.018,g)
    return h
HANSA,HANSS=2.02,.845
def grid(A,S,f):
    a,s=np.meshgrid(A,S,indexing='ij'); P,n=shell(a,s,f(a,s)); na,ns=len(A),len(S); i=np.arange(na-1)[:,None]*ns+np.arange(ns-1)[None]; q=np.stack([i,i+1,i+ns+1,i+ns],-1).reshape(-1,4); return P.reshape(-1,3),q,a.ravel(),s.ravel()
def lines():
    """Ring positions, tighter where the shell has edges."""
    S=np.concatenate([[.003],np.linspace(.03,.33,13),np.linspace(.35,.72,34),np.linspace(.735,1,24)]); A=np.linspace(0,math.pi,97); return A,S
