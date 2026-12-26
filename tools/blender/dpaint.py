"""What the driver wears, as colour: panels, piping, quilting, stitches, prints. Every function takes places on the standing suit, the hand or the shell (metres)
and gives colour (linear), share of the car's accent colour, roughness and relief in metres."""
import numpy as np, math, os
import dbody as B, dhelm as H, dhand as G
from dbody import sm,V
WHITE=np.array([.66,.645,.61]); GRAPH=np.array([.020,.021,.024]); DARK=np.array([.0075,.0075,.0085]); ACC=np.array([.80,.80,.80])
HERE=os.path.dirname(os.path.abspath(__file__))
def letters(txt,size=160):
    """Lettering in the game's own typeface as a mask, soft at the edge."""
    import bpy
    c=bpy.data.curves.new('t','FONT'); c.font=bpy.data.fonts.load(os.path.abspath(HERE+'/../../web/afterglow.ttf'),check_existing=True); c.body=txt; c.resolution_u=6; o=bpy.data.objects.new('t',c); bpy.context.scene.collection.objects.link(o)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); v=np.array([q.co[:2] for q in e.vertices]); T=v[np.array([t.vertices[:] for t in e.loop_triangles])]; bpy.data.objects.remove(o); lo,hi=v.min(0),v.max(0); k=2; g=size*k/(hi[1]-lo[1]); T=(T-lo)*g+12*k; w,h=[int((hi-lo)[i]*g)//k*k+24*k for i in(0,1)]; M=np.zeros((h,w),bool)
    for t in T:
        a,b=np.floor(t.min(0)).astype(int),np.ceil(t.max(0)).astype(int)+1; x,y=np.meshgrid(np.arange(a[0],b[0])+.5,np.arange(a[1],b[1])+.5); s=[(t[(i+1)%3,0]-t[i,0])*(y-t[i,1])-(t[(i+1)%3,1]-t[i,1])*(x-t[i,0]) for i in range(3)]; q=np.stack(s); M[a[1]:b[1],a[0]:b[0]]|=((q>=0).all(0)|(q<=0).all(0))[:h-a[1],:w-a[0]]
    return M[::-1].reshape(h//k,k,w//k,k).mean((1,3))
def stamp(M,u,v):
    """Mask M over the unit square, v up."""
    h,w=M.shape; x=u*(w-1); y=(1-v)*(h-1); ok=(x>=0)&(y>=0)&(x<w-1)&(y<h-1); x=np.where(ok,x,0); y=np.where(ok,y,0); i,j=y.astype(int),x.astype(int); a,b=y-i,x-j; return ok*((M[i,j]*(1-b)+M[i,j+1]*b)*(1-a)+(M[i+1,j]*(1-b)+M[i+1,j+1]*b)*a)
class Coat:
    def __init__(s,n,c=WHITE,r=.82): s.c=np.tile(np.asarray(c,float),(n,1)); s.a=np.zeros(n); s.r=np.full(n,r); s.h=np.zeros(n)
    def lay(s,k,c,acc=0.,r=None):
        k=np.clip(k,0,1); s.c=s.c*(1-k[:,None])+np.asarray(c)*k[:,None]; s.a=s.a*(1-k)+acc*k; s.r=s.r if r is None else s.r*(1-k)+r*k
def band(d,w,e=.0007): return sm(w+e,w-e,np.abs(d))
def thread(s,d,along,off,col=(.30,.30,.30)):
    """A row of stitches at distance `off` from a line: short raised dashes in a shallow groove."""
    q=np.abs(np.abs(d)-off); on=sm(.0009,.0003,q)*sm(.42,.32,np.abs((along/.0042)%1-.5)); s.h+=.00035*on-.00045*sm(.0020,.0004,q)*(1-on); s.lay(on*.8,col,0.,.55)
def piping(s,d,along,w=.0024): k=sm(w+.0004,w-.0006,np.abs(d)); s.lay(k,ACC,1.,.6); s.h+=.0013*np.sqrt(np.clip(1-(d/w)**2,0,1)); s.h-=.0006*np.exp(-((np.abs(d)-w-.0010)/.0009)**2)
def quilt(s,q,pitch,k=1.,depth=.0011):
    """Sewn through all three layers: soft pillows between rows of stitching."""
    u=(q/pitch)%1-.5; s.h+=k*depth*(1-np.exp(-((.5-np.abs(u))*pitch/.0065)**2)-.6)
def torso(p):
    x,y,z=p.T; Y=np.abs(y); front=x>-.022-.05*sm(.45,.55,z); n=len(p); s=Coat(n); yc=y-.010
    chev=np.where(front,.300+.62*Y,.352+.10*Y); d=(z-chev)*np.where(front,.85,.995); flank=sm(.0008,-.0008,(.128+.10*sm(.36,.46,z))-Y)*(z<.47)
    s.lay(sm(.0007,-.0007,d),GRAPH); s.lay(flank,GRAPH); s.lay(band(d+.026,.0155)*(1-flank),ACC,1.)
    quilt(s,Y+.012,.046,1-band(z-.150,.030)); piping(s,np.where(flank>.5,9,d),Y); e=(Y-(.128+.10*sm(.36,.46,z))); m=(z<.47)&(z>.175); piping(s,np.where(m,e,9),z); thread(s,np.where(m,e,9),z,.0062); thread(s,d,Y,.0062)
    # shoulders: a yoke with the grab straps sewn on
    yk=(z-.505)-.10*(Y-.10); k=sm(-.0007,.0007,yk); s.lay(k,GRAPH); piping(s,np.where(Y>.03,yk,9),Y,.0018); st=np.maximum(np.abs(Y-.137)-.021,np.abs(x+.020)-.075); g=sm(.0008,-.0008,st)*(z>.45); s.h+=g*.0024; s.lay(g,ACC*.92,1.); thread(s,np.where(z>.45,st,9),x+Y,.0045,DARK)
    # front closure: a flap over the zip, sewn twice
    f=front*(z<.56); fl=np.abs(yc)-.0195; s.h+=f*.0017*sm(.0010,-.0010,fl); thread(s,np.where(f>0,fl,9),z,.0035); thread(s,np.where((f>0)&(fl<0),fl,9),z,.0088)
    # belt
    b=np.abs(z-.150)-.0215; k=sm(.0009,-.0009,b)*(Y<.26); s.h=s.h*(1-k)+.0026*k; s.lay(k,DARK,0.,.75); thread(s,np.where(Y<.26,b,9),y+x,.0036); tab=np.maximum(np.abs(z-.150)-.0175,np.abs(y-.035)-.048); k=sm(.0008,-.0008,tab)*front; s.h+=.0022*k; s.lay(k,ACC,1.); thread(s,np.where(front,tab,9),y+z,.0032,DARK)
    # pockets below the belt
    pk=(z-(.095-.55*(Y-.10))); m=(Y>.075)&(Y<.165)&front; thread(s,np.where(m,pk,9),Y,.0030); s.h-=np.where(m,.0012*np.exp(-(pk/.0012)**2),0); s.lay((z<.126)*1.,GRAPH); return s
def limb(p,arm):
    q=p.copy(); q[:,1]=np.abs(q[:,1]); a0,ax=(B.SH,B.ARM) if arm else (B.HIP,B.unit(B.AN-B.HIP)); t=(q-a0)@ax; r=q-a0-t[:,None]*ax; up=V(0,B.C45,B.C45) if arm else V(0,1,0); fw=V(1,0,0); up=B.unit(up-(up@ax)*ax); fw=B.unit(fw-(fw@ax)*ax-(fw@up)*up); an=np.arctan2(r@fw,r@up); return t,an,np.linalg.norm(r,axis=1)
def sleeve(p):
    t,an,r=limb(p,True); s=Coat(len(p)); w=an*.058; edge=.275+.055*np.cos(an-.5)+.050*np.abs(np.sin(an*.5+.4)); d=(edge-t)*.9
    low=sm(.0008,-.0008,(np.pi*.5+.50-np.abs(an+.12))*.058); s.lay(low,GRAPH); s.lay(sm(.0007,-.0007,d),GRAPH); quilt(s,t+.006,.046); st=(an+.08)*.058; k=band(st,.0115)*sm(-.0005,.0005,d-.0024)*(t>.035); s.lay(k,ACC,1.); m=(d>0)&(t>.035); piping(s,np.where(m,st-.0165,9),t,.0016); piping(s,np.where(m,st+.0165,9),t,.0016)
    piping(s,np.where(t>.035,d,9),w); e=(np.pi*.5+.50-np.abs(an+.12))*.058; piping(s,np.where(d>0,e,9),t,.0018); thread(s,np.where(d>0,e,9),t,.0058)
    # the name along the outside of the forearm
    M=LET; H_=.0185; W_=H_*M.shape[1]/M.shape[0]; k=stamp(M,(np.where(p[:,1]>0,-1,1)*(t-.405)/W_+.5),np.where(p[:,1]>0,1,-1)*(st+.012)/H_+.5)*(np.abs(an)<1.5); s.lay(k,WHITE,0.,.55); s.h+=.00025*k
    # armhole
    e=t-.040-.012*np.cos(an); s.h-=.0014*np.exp(-(e/.0018)**2); thread(s,e,w,.0048); sh=e<-.0012; s.lay(sh*1.,GRAPH)
    # the game's own sun, embroidered on the upper arm
    u,v=st-.0,t-.118; rr=np.hypot(u,v); disc=sm(.0270,.0262,rr); s.lay(disc,DARK,0.,.6); s.h+=.0008*disc; bars=np.where(v<.002,1,sm(.0006,-.0006,.0007-np.abs(((v-.002)/.0052)%1-.62)*.0052)); sun=sm(.0202,.0196,rr)*bars; s.lay(sun,ACC,1.,.5); s.lay(band(rr-.0246,.0010),WHITE,0.,.55); s.h+=.0003*sun
    k=sm(.500,.503,t); s.lay(k,DARK,0.,.9); s.h+=k*.0010*np.sin(an*70); return s
def leg(p):
    t,an,r=limb(p,False); s=Coat(len(p),GRAPH); st=(an+.12)*.075; s.lay(band(st,.0135)*(t>.05),ACC,1.); m=t>.05; piping(s,np.where(m,st-.0195,9),t,.0017); piping(s,np.where(m,st+.0195,9),t,.0017); quilt(s,t,.050); kn=np.abs(t-.415)<.085; e=(np.abs(an-math.pi/2)-.95)*.066; m=kn&(e<0); s.h+=m*.0010*np.abs(np.sin((t-.33)/.017*math.pi)); k=sm(.745,.752,t); s.lay(k,DARK,0.,.9); s.h+=k*.0010*np.sin(an*80); return s
def glove(p):
    """Local hand coordinates: suede where the hand meets the leather, knitted fabric on the back."""
    n=len(p); s=Coat(n,WHITE,.85); out=np.hypot(p[:,0]+G.B.RIM,p[:,1])-G.B.RIM; along=np.arctan2(p[:,1],p[:,0]+G.B.RIM)*G.B.RIM; rim=np.hypot(out,p[:,2]); d=np.full(n,9.); ax=np.zeros(n); an=np.zeros(n); who=np.zeros(n,int)
    for k in range(5): e,a,b,_=G.finger(p,k,True); m=e<d; d=np.where(m,e,d); ax=np.where(m,a,ax); an=np.where(m,b,an); who=np.where(m,k,who)
    cu=(p-G.WR)@-G.FA; u=unit_(V(0,1,0)-(V(0,1,0)@G.FA)*G.FA); sd=np.cross(G.FA,u); a_=np.arctan2((p-G.WR)@sd,(p-G.WR)@u); inner=sm(.0325,.0310,rim)*(cu<-.004); f4=who<4
    kn=np.array([f[2][0] for f in G.FING]+[9.])[who]-.0015; s.lay((f4&(ax>kn+.004)&(cu<-.01))*1.,GRAPH); s.lay(f4*band(ax-kn,.0042)*(cu<-.01)*(d<.004),ACC,1.); s.h+=f4*band(ax-kn,.0042)*.0004*(cu<-.01)
    s.lay(inner,DARK*1.1,0.,.93); g=.0078; i=np.round(along/g); w=np.arctan2(p[:,2],out)*.026/g+.5*(i%2); dot=np.hypot(along-i*g,(w-np.round(w))*g); k=sm(.0023,.0019,dot)*inner; s.lay(k,ACC*.9,1.,.38); s.h+=.0005*k
    bk=(cu<-.008)&(rim>.033); X=(p[:,1]*.9+(-cu-.045)*.55); k=band(X-.004,.0085)*bk*(-cu>.018)*(ax<np.where(who==3,.018,np.where(who==4,.07,.03)))*(d>-.03); s.lay(k,ACC,1.); X2=X-.021; k=band(X2,.0026)*bk*(-cu>.018)*(ax<np.where(who==3,.018,np.where(who==4,.07,.03))); s.lay(k,GRAPH)
    c=sm(.027,.028,cu); s.lay(c,GRAPH,0.,.86); s.h+=c*.0005*np.sin(cu*2600)*(1-sm(.07,.075,cu)); s.lay(sm(.0745,.0753,cu),ACC,1.,.7); thread(s,np.where(cu>.06,cu-.0750,9),a_*.042,.0024,DARK)
    st=sm(.0008,-.0008,np.abs(cu-.0165)-.0118); s.lay(st,DARK,0.,.7); tb=st*(np.abs(a_+.55)*.031<.0185)*(np.abs(cu-.0165)<.0102); s.lay(tb,ACC*.95,1.,.5); s.h+=.00010*np.sin(p[:,1]*5200)*np.sin(cu*5200)*(1-inner); return s
def unit_(v): return v/np.linalg.norm(v)
def shell(q):
    """a runs front to back, s crown to edge."""
    a,s_=q[:,0],q[:,1]; P=H.base(a,s_); x,y,z=P.T; o=Coat(len(q),(.80,.785,.75),.20); L=.42; A=np.abs(a)
    lo=.735-.205*sm(1.25,2.55,A)+.030*sm(2.6,3.1,A); d=(s_-lo)*L; o.lay(sm(-.0004,.0004,d),(.012,.0125,.0145),0.,.17); o.lay(band(d+.0145,.0078,.0004),ACC,1.,.18); o.lay(band(d+.0265,.0014,.0004),(.012,.0125,.0145),0.,.18)
    # crown: a dark blade that starts above the visor and narrows towards the back, edged in the accent colour
    w=.050*sm(-.13,.10,x)+.012; e=np.abs(y)-w; top=sm(.40,.385,s_)*(z>.74); o.lay(sm(.0004,-.0004,e)*top,(.012,.0125,.0145),0.,.17); o.lay(band(e-.0058,.0026,.0004)*top,ACC,1.,.18)
    c=np.hypot(A*.13,(s_-.780)*L*1.6); m=sm(.0268,.0262,c); o.lay(m,DARK,0.,.6); o.h+=m*.0006*np.sign(np.sin(y*1500)*np.sin(z*1500)); u=(A-.62)*.125; v=(s_-.800)*L; m=sm(.0036,.0028,np.maximum(np.abs(u)-.018,0)+np.abs(v-u*.25)); o.lay(m,DARK,0.,.7)
    q_=np.where(A<H.VA+.02,H.port(A,s_)*L,-1.); o.lay(sm(-.0052,-.0046,q_),DARK,0.,.55); o.lay(sm(.947,.950,s_),DARK,0.,.6)
    g=np.hypot((A-H.HANSA)*.125,(s_-H.HANSS)*L); o.lay(sm(.0185,.0180,g),DARK,0.,.5); return o
def patch(k,u,v,size):
    """Small repeating samples: webbing, carbon weave, knitted fabric, moulded plastic."""
    o=Coat(len(u),ACC,.62)
    if k==0: o.a[:]=1.; o.c[:]=ACC*.92; y=v*size; x=u*size; o.h+=.00035*np.sin(x*2*math.pi/ (size/36))*np.sign(np.sin(y*2*math.pi/(size/8))); e=np.minimum(v,1-v); o.lay(sm(.10,.085,np.abs(v-.12))*0.,ACC); o.h-=.0004*sm(.055,.02,e); o.c*=(.86+.14*sm(.0,.10,e))[:,None]
    if k==1: n=8; i=np.floor(u*n*2).astype(int); j=np.floor(v*n*2).astype(int); t=((i+j)//2)%2; f=np.where(t>0,np.sin((u*n*2%1)*math.pi),np.sin((v*n*2%1)*math.pi)); o.c=np.outer(.010+.030*f*np.where(t>0,1.,.55),np.ones(3)); o.r[:]=.22; o.h+=.00012*f
    if k==2: o.c[:]=DARK*1.5; o.r[:]=.92; o.h+=.0004*np.abs(np.sin(u*24*math.pi))-.0001*np.abs(np.sin(v*32*math.pi))
    if k==3: o.c[:]=(.012,.012,.0135); o.r[:]=.50
    return o
def strip(u,v,ratio):
    """Band across the top of the visor with the game's name."""
    o=Coat(len(u),(.010,.0105,.012),.16); M=letters('AFTERGLOW'); h=.60; w=h*M.shape[1]/M.shape[0]/ratio; k=stamp(M,(u-.5)/w+.5,(v-.5)/h+.5); o.lay(k,(.80,.785,.75),0.,.2); o.lay(sm(.14,.11,v),ACC,1.,.2); return o
def ready():
    global LET
    LET=letters('AFTERGLOW')
