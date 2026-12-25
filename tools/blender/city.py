"""Tokyo street kit: city.py <out.agp> [name ...]. Each model is built twice, in full and as a light version (<name>_l).
Street front faces -Y, X runs along the pavement, Z up; the ground floor starts at z=0 and plinths reach below it."""
import sys, os
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'assets.py')).read().split('# ---------------- models')[0])
reset(); ONLY=sys.argv[sys.argv.index('--')+2:]; SIGN,ROOM=21,22; LO=False
def M(n,h,r=.6,me=0,e=0,id=STD): m_(n,h,r,me,e,id); return n
def wall(h,tiled=False): return M('w'+h[1:]+'t'*tiled,h,.55 if tiled else .85,1. if tiled else 0,0,CONC)
DKM=M('dkm','#17191d',.45,.7); ALU=M('alu','#9da2a8',.35,.85); WHT=M('wht','#d6d8d6',.5); GRY=M('gry','#74787c',.6); BLK=M('blk','#08090a',.7); WOD=M('wod','#4a2c1a',.62); PIP=M('pip','#a9aaa4',.55); RUS=M('rus','#5a4434',.8); GLS=M('gls','#0a0d10',.05,0,0,GLASS); TIL=M('til','#23272c',.42)
def sg(page,e=1.): return M(f'sg{page}{e}','#ffffff',.25,page/255,e,SIGN)
def room(k=0,e=1.): return M(f'rm{k}{e}','#ffffff',.06,k/255,e,ROOM)     # 0 upstairs windows, 1..8 a certain shop, 255 any shop
def neon(h,e=1.): return M('ne'+h[1:]+str(e),h,.4,0,e,NEON)
def lit(h,e=1.): return M('li'+h[1:]+str(e),h,.5,0,e,LIT)
class Acc:
    def __init__(s): s.V=[];s.F=[];s.U=[];s.MI=[];s.N=[];s.S=[]
    def add(s,v,f,m,uv=None,smooth=False):
        b=len(s.V); s.V+=v; 
        if m not in s.N: s.N.append(m)
        k=s.N.index(m)
        for q in f: s.F.append(tuple(b+i for i in q)); s.U+=[uv[i] if uv else (0,0) for i in q]; s.MI.append(k); s.S.append(smooth)
    def box(s,x0,x1,y0,y1,z0,z1,m,skip=''):
        v=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]; f=dict(d=(3,2,1,0),u=(4,5,6,7),f=(0,1,5,4),r=(1,2,6,5),b=(2,3,7,6),l=(3,0,4,7)); s.add(v,[q for k,q in f.items() if k not in skip],m)
    def front(s,x0,x1,z0,z1,y,m,u0=0,u1=1,v0=0,v1=1): s.add([(x0,y,z0),(x1,y,z0),(x1,y,z1),(x0,y,z1)],[(0,1,2,3)],m,[(u0,v0),(u1,v0),(u1,v1),(u0,v1)])
    def back(s,x0,x1,z0,z1,y,m,u=0): s.add([(x1,y,z0),(x0,y,z0),(x0,y,z1),(x1,y,z1)],[(0,1,2,3)],m,[(u,0),(u+1,0),(u+1,1),(u,1)])
    def side(s,x,y0,y1,z0,z1,sgn,m,u=0):
        a,b=(y0,y1) if sgn>0 else (y1,y0); s.add([(x,a,z0),(x,b,z0),(x,b,z1),(x,a,z1)],[(0,1,2,3)],m,[(u,0),(u+1,0),(u+1,1),(u,1)])
    def tube(s,pts,r,m,n=6):
        P=[np.array(p,float) for p in pts]; v=[]
        for i,p in enumerate(P):
            d=P[min(i+1,len(P)-1)]-P[max(i-1,0)]; d/=np.linalg.norm(d); a=np.cross(d,(0,0,1) if abs(d[2])<.9 else (1,0,0)); a/=np.linalg.norm(a); b=np.cross(d,a); q=r[i] if isinstance(r,(list,tuple)) else r
            v+=[tuple(p+q*(a*math.cos(t)+b*math.sin(t))) for t in np.linspace(0,2*np.pi,n,endpoint=False)]
        f=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(P)-1) for j in range(n)]; s.add(v,f+[tuple(range(n))[::-1],tuple(range((len(P)-1)*n,len(P)*n))],m,smooth=True)
    def spin(s,c,prof,m,n=10):
        """Profile [(radius,z)] about a vertical axis through c."""
        v=[(c[0]+r*math.cos(t),c[1]+r*math.sin(t),c[2]+z) for r,z in prof for t in np.linspace(0,2*np.pi,n,endpoint=False)]; s.add(v,[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(prof)-1) for j in range(n)],m,smooth=True)
    def obj(s):
        o=mesh('o',s.V,s.F,[bpy.data.materials[q] for q in s.N],mi=s.MI); u=o.data.uv_layers.new(name='u'); u.data.foreach_set('uv',np.array(s.U,np.float32).ravel()); o.data.polygons.foreach_set('use_smooth',s.S); return o
def both(name,fn,ao=7,dist=1.6):
    global LO
    if ONLY and name not in ONLY: return
    for LO in(False,True): a=Acc(); fn(a); put(name+('_l' if LO else ''),[a.obj()],ao=5 if LO else ao,dist=dist); fresh()
R=np.random.default_rng(1)
SLOT=[0]
def slot(): SLOT[0]+=1; return SLOT[0]
# ---- parts
def ac(a,x,y,z):
    a.box(x-.40,x+.40,y-.30,y-.02,z,z+.58,WHT)
    if LO: return
    n=10; a.add([(x-.10+.21*math.cos(t),y-.306,z+.29+.21*math.sin(t)) for t in np.linspace(0,2*np.pi,n,endpoint=False)],[tuple(range(n))],BLK); a.box(x-.36,x-.30,y-.32,y,z-.05,z,DKM); a.box(x+.30,x+.36,y-.32,y,z-.05,z,DKM); a.tube([(x+.40,y-.12,z+.15),(x+.50,y-.06,z+.10),(x+.50,y-.06,z-1.2)],.022,PIP,4)
def window(a,x0,x1,z0,z1,y,fr,cols=2,e=1.):
    """Pane set back in the wall with frame, mullions and sill."""
    d=.10; n=slot()
    a.front(x0,x1,z0,z1,y+d,room(0,e),n,n+1)
    if LO: return
    for q in((x0,x0+.05,z0,z1),(x1-.05,x1,z0,z1),(x0,x1,z0,z0+.05),(x0,x1,z1-.05,z1)): a.box(q[0],q[1],y+.02,y+d+.02,q[2],q[3],fr,'b')
    for i in range(1,cols): x=x0+(x1-x0)*i/cols; a.box(x-.025,x+.025,y+.04,y+d+.02,z0,z1,fr,'bud')
    a.box(x0-.05,x1+.05,y-.06,y+d,z0-.07,z0,fr,'b')
def floor_wall(a,x0,x1,z0,z1,y,w,holes):
    """Front wall between z0 and z1 with rectangular holes [(xa,xb,za,zb)] sorted by x, all sharing za and zb."""
    if not holes: a.front(x0,x1,z0,z1,y,w); return
    za,zb=holes[0][2:]; a.front(x0,x1,z0,za,y,w); a.front(x0,x1,zb,z1,y,w); e=[x0]+[q for h in holes for q in h[:2]]+[x1]
    for i in range(0,len(e),2): a.front(e[i],e[i+1],za,zb,y,w)
    if not LO:
        for h in holes: a.side(h[0],y,y+.12,za,zb,1,w); a.side(h[1],y,y+.12,za,zb,-1,w); a.add([(h[0],y,zb),(h[0],y+.12,zb),(h[1],y+.12,zb),(h[1],y,zb)],[(0,1,2,3)],w)
def blade(a,x,z0,h,w=.95,y=0.,t=.24,u=None,e=1.):
    """Projecting vertical sign, readable from both directions along the street."""
    y1=y-.18; y0=y1-w; a.box(x-t/2,x+t/2,y0-.04,y1+.04,z0-.04,z0+h+.04,DKM)
    n=max(1,round(h/(w*4.))); u=slot() if u is None else u
    for i in range(n):
        for s in(1,-1): a.side(x+s*(t/2+.006),y0,y1,z0+h*i/n,z0+h*(i+1)/n-(.05 if n>1 else 0),s,sg(0,e),u+i)
    if not LO:
        for z in(z0+.25,z0+h-.25): a.box(x-.03,x+.03,y1,y+.02,z-.03,z+.03,DKM)
def board(a,x0,x1,z0,z1,y,d=.22,e=1.,n=None):
    a.box(x0,x1,y-d,y,z0,z1,DKM,'b'); n=n or max(1,round((x1-x0)/((z1-z0)*4.6)))
    for i in range(n): a.front(x0+.04+(x1-x0-.08)*i/n,x0+.04+(x1-x0-.08)*(i+1)/n,z0+.04,z1-.04,y-d-.006,sg(1,e),*(lambda q:(q,q+1))(slot()))
def lantern(a,x,y,z,s=1.,c='#ff3a14'):
    n=6 if LO else 10; a.spin((x,y,z),[(.10*s,-.30*s),(.17*s,-.24*s),(.21*s,-.08*s),(.21*s,.08*s),(.17*s,.24*s),(.10*s,.30*s)],lit(c,.75),n)
    if not LO: a.spin((x,y,z),[(0,-.33*s),(.11*s,-.33*s),(.11*s,-.28*s)],BLK,8); a.spin((x,y,z),[(.11*s,.28*s),(.11*s,.33*s),(0,.33*s)],BLK,8)
def shopfront(a,w,kind,fr=ALU,sill=.0,h=2.75,door=None,stall=.12,e=1.):
    """Glazed ground floor from wall to wall with door, frames, threshold and soffit lights."""
    x=w/2-.22; n=2 if 2*x>6.6 else 1; Y=.35
    for i in range(n): a.front(-x+2*x*i/n,-x+2*x*(i+1)/n,sill,h,Y,room(kind,e),i,i+1)
    a.box(-x,x,Y-.08,Y+.02,sill,sill+stall,fr,'bd'); a.box(-x,x,Y-.08,Y+.02,h-.10,h,fr,'b')
    if LO: return
    k=max(3,round(2*x/1.15))
    for i in range(k+1): q=-x+2*x*i/k; a.box(q-.03,q+.03,Y-.07,Y+.02,sill,h,fr,'bud')
    a.box(-x,x,Y-.05,Y+.02,2.12,2.18,fr,'b'); a.box(-x,x,.02,.30,h+.02,h+.06,lit('#fff2dc',.8)); d=door if door is not None else -x+2*x*(k//2)/k; [a.box(d+s*.12-.015,d+s*.12+.015,Y-.13,Y-.07,.85,1.35,ALU) for s in(1,-1)]
    for i in range(R.integers(1,3)): p=-x+2*x*(R.integers(0,k)+.22)/k; q=slot(); a.front(p,p+.62,1.0,1.62,Y-.03,sg(2,.16),q,q+1)
def shell(a,w,d,h,W,z0=3.6,side=True):
    """Party walls, back, roof slab with parapet, plinth."""
    x=w/2; a.box(-x,x,0,d,-1.6,.0,wall('#6f6d68'),'d'); a.side(x,0,d,0,h,1,W); a.side(-x,0,d,0,h,-1,W); a.back(-x,x,0,h,d,W); a.add([(-x,0,h-.55),(x,0,h-.55),(x,d,h-.55),(-x,d,h-.55)],[(0,1,2,3)],wall('#4c4c4a'))
    # flank walls: stair and bathroom windows, vents, drainpipes, painted or lit wall signs
    for s in(1,-1):
        X=s*(x+.012); big=R.random()<.6
        if big and h>10: t=min(h-6.5,8.); u=slot(); wd=t/4; a.box(min(X,X+s*.16),max(X,X+s*.16),1.0,1.0+wd+.1,4.6,4.7+t,DKM); a.side(X+s*.17,1.05,1.05+wd,4.65,4.65+t,s,sg(0,.75),u)
        for f in range(max(1,int((h-4.4)/3.2))):
            z=4.5+f*3.2
            for i,y in enumerate((4.6,6.6) if d<10 else (4.6,7.2,9.4)):
                if R.random()<.22: continue
                u=slot(); wdt=.55 if i==1 else 1.0; a.side(X,y,y+wdt,z+.1,z+1.2,s,room(0,.9),u)
                if not LO:
                    for q in((y-.05,y,z+.05,z+1.25),(y+wdt,y+wdt+.05,z+.05,z+1.25),(y-.08,y+wdt+.08,z,z+.07),(y,y+wdt,z+1.2,z+1.26)): a.box(min(X-s*.02,X+s*.06),max(X-s*.02,X+s*.06),q[0],q[1],q[2],q[3],ALU)
                    if R.random()<.3: a.box(min(X,X+s*.34),max(X,X+s*.34),y-.1,y+.75,z-.75,z-.15,WHT)
        if not LO: a.tube([(X+s*.06,3.9,0),(X+s*.06,3.9,h-.7)],.05,PIP,5); a.tube([(X+s*.06,d-.6,0),(X+s*.06,d-.6,h-.7)],.05,PIP,5); a.box(min(X,X+s*.12),max(X,X+s*.12),3.2,3.6,1.2,1.9,GRY)
    a.box(-x-.05,x+.05,-.06,.16,h-.7,h,W); a.box(-x-.05,-x+.14,.16,d,h-.7,h,W); a.box(x-.14,x+.05,.16,d,h-.7,h,W); a.box(-x-.05,x+.05,d-.14,d+.05,h-.7,h,W)
    a.box(-x,-x+.22,0,.45,0,z0,W,'b'); a.box(x-.22,x,0,.45,0,z0,W,'b'); a.box(-x,x,0,.40,2.75,z0,W,'b')
def roof(a,w,d,h,tank=True,ad=False):
    if tank: a.spin((-w*.2,d*.55,h),[(0,2.6),(.75,2.5),(.95,2.3),(.95,.75),(0,.75)][::-1],M('tnk','#b9b2a0',.6),8 if LO else 14); [a.box(-w*.2+sx*.6-.05,-w*.2+sx*.6+.05,d*.55+sy*.6-.05,d*.55+sy*.6+.05,h-.6,h+.8,DKM) for sx in(1,-1) for sy in(1,-1)]
    a.box(w*.12,w*.40,d*.45,d*.8,h-.6,h+1.9,wall('#8a8780'))
    if not LO:
        for i in range(3): x=-w*.35+i*1.1; a.box(x,x+.85,d*.2,d*.2+.8,h-.5,h+.55,WHT); a.box(x+.05,x+.8,d*.2+.05,d*.2+.75,h+.55,h+.60,BLK)
        a.tube([(w*.3,d*.6,h+1.9),(w*.3,d*.6,h+5.2)],.03,ALU,4); [a.box(w*.3-.5,w*.3+.5,d*.6-.015,d*.6+.015,h+z,h+z+.03,ALU) for z in(4.4,4.8,5.1)]
    if ad:
        s=min(w-.6,6.4); z=h+.9; q=slot(); a.box(-s/2-.12,s/2+.12,.25,.55,z-.12,z+s*.62+.12,DKM); a.front(-s/2,s/2,z,z+s*.62,.24,sg(4,1.),q,q+1,.19,.81)
        for x in np.linspace(-s/2+.3,s/2-.3,2 if LO else 5): a.box(x-.05,x+.05,.55,.65,h-.6,z+s*.6,DKM); LO or a.tube([(x,.6,z+s*.5),(x,2.4,h-.5)],.035,DKM,4)
def pipes(a,x,z1,n=2):
    if LO: return
    for i in range(n): a.tube([(x+i*.16,-.07,.0),(x+i*.16,-.07,z1)],.045,PIP,6); [a.box(x+i*.16-.07,x+i*.16+.07,-.10,0,z,z+.05,GRY) for z in np.arange(1.,z1,2.2)]
def noren(a,w,z,c,y=-.02):
    n=5; [a.front(-w/2+w*i/n+.02,-w/2+w*(i+1)/n-.02,z-.62,z,y,M('nr'+c[1:],c,.9)) for i in range(n)]; LO or a.tube([(-w/2-.1,y,z),(w/2+.1,y,z)],.02,WOD,5)
def awning(a,w,z,c,d=1.1,h=.55):
    k=1 if LO else int(w/.5); 
    for i in range(k): x0,x1=-w/2+w*i/k,-w/2+w*(i+1)/k; m=M('aw'+(c if i%2==0 else '#e8e2d4')[1:],c if i%2==0 else '#e8e2d4',.8); a.add([(x0,-d,z-h),(x1,-d,z-h),(x1,0,z),(x0,0,z)],[(0,1,2,3),(3,2,1,0)],m); a.front(x0,x1,z-h-.2,z-h,-d,m); a.back(x0,x1,z-h-.2,z-h,-d+.005,m)
def rail(a,x0,x1,y,z,h=1.05,m=DKM):
    a.box(x0,x1,y-.025,y+.025,z+h-.04,z+h,m)
    if LO: return
    a.box(x0,x1,y-.02,y+.02,z+.08,z+.12,m); n=int((x1-x0)/.14); [a.box(x0+(x1-x0)*i/n-.009,x0+(x1-x0)*i/n+.009,y-.009,y+.009,z+.1,z+h-.02,m,'ud') for i in range(n+1)]
G0,FH=3.9,3.2
def upper(a,w,n,W,fr,cols,zb=.75,zt=2.55,skip=(),e=1.,gap=.35,acs=.3):
    """Regular floors of windows."""
    for f in range(n):
        z=G0-.3+f*FH; k=len(cols); H=[]
        for (x0,x1) in cols: H.append((x0,x1,z+zb,z+zt))
        if f in skip: a.front(-w/2,w/2,z,z+FH,0,W); continue
        floor_wall(a,-w/2,w/2,z,z+FH,0,W,H)
        for h in H: window(a,*h,0,fr,max(2,round((h[1]-h[0])/1.1)),e); 
        for h in H:
            if R.random()<acs: ac(a,(h[0]+h[1])/2,0,z+.05)
        LO or a.box(-w/2,w/2,-.05,.0,z-.06,z+.06,W,'b')
def even(w,n,g=.4,m=.45): t=(w-2*m-(n-1)*g)/n; return [(-w/2+m+i*(t+g),-w/2+m+i*(t+g)+t) for i in range(n)]
# ---- buildings
def b0(a): # tenant block: a floor per bar, its signs stacked on the corner
    w,d,n=8,11,6; h=G0-.3+n*FH+.5; W=wall('#a39a8c',True); shell(a,w,d,h,W); shopfront(a,w,255); board(a,-3.9,3.9,2.82,3.62,0); upper(a,w,n,W,DKM,[(-3.5,.2),(.6,2.7)],.55,2.7,e=1.2)
    for f in range(n): blade(a,3.72,G0+.1+f*FH,2.7,.86) if f%2==0 else blade(a,3.72,G0+.1+f*FH,2.7,1.05)
    for f in(1,2,4): z=G0-.3+f*FH; q=slot(); a.front(-3.45,.15,z+2.02,z+2.62,.07,sg(1,.55),q,q+1)
    pipes(a,-3.85,h-1); roof(a,w,d,h,ad=True)
def b1(a): # old concrete walk-up over a ramen counter
    w,d,n=6,9,3; h=G0-.3+n*FH+.5; W=wall('#8d8b84'); shell(a,w,d,h,W); shopfront(a,w,2,WOD,door=.4); board(a,-2.9,2.9,2.85,3.6,0); noren(a,3.6,2.62,'#1c2f5e'); [lantern(a,x,-.32,2.45) for x in(-2.5,2.5)]
    upper(a,w,n,W,ALU,even(w,2),.8,2.45,acs=1.); blade(a,-2.75,4.3,3.6,.9); pipes(a,2.5,h-.8,3); roof(a,w,d,h)
def b2(a): # glass office block over a convenience store
    w,d,n=11,13,9; h=G0-.3+n*FH+.6; W=wall('#c3c4c2',True); shell(a,w,d,h,W); shopfront(a,w,1,WHT,e=1.25); a.box(-5.45,5.45,-.35,0,2.86,3.55,WHT,'b'); [a.front(-5.4,5.4,z0,z1,-.356,lit(c,.8)) for z0,z1,c in((2.90,3.08,'#ff7a18'),(3.08,3.36,'#fff6e8'),(3.36,3.52,'#18a05a'))]; q=slot(); a.front(-1.6,1.6,2.92,3.5,-.37,sg(1,.8),q,q+1)
    for f in range(n):
        z=G0-.3+f*FH; a.front(-w/2,w/2,z,z+.55,-.02,W); a.front(-w/2,w/2,z+2.95,z+FH,-.02,W); k=6
        for i in range(k): x0=-w/2+.15+(w-.3)*i/k; x1=x0+(w-.3)/k; s=slot(); a.front(x0,x1,z+.55,z+2.95,.08,room(0,.9),s,s+1); LO or a.box(x0-.04,x0+.04,-.08,.1,z+.55,z+2.95,ALU,'budd')
        LO or a.box(-w/2,w/2,-.12,0,z+.48,z+.56,ALU,'b')
    [a.box(s*w/2-.15 if s>0 else -w/2,w/2 if s>0 else -w/2+.15,-.1,.1,G0-.3,h,W) for s in(1,-1)]; blade(a,5.1,4.4,4.2,1.05); roof(a,w,d,h,False,True)
def b3(a): # electronics store with a screen over the front
    w,d,n=13,13,6; h=G0-.3+n*FH+.6; W=wall('#50565e',True); shell(a,w,d,h,W); shopfront(a,w,255,DKM,e=1.2); board(a,-6.4,6.4,2.82,3.75,0,.35,n=2); floor_wall(a,-w/2,w/2,G0-.3,h-.7,0,W,[]); s=slot(); a.box(-4.6,4.6,-.45,0,5.0,11.2,DKM,'b'); a.front(-4.45,4.45,5.15,11.05,-.46,sg(4,1.2),s,s+1,.17,.83)
    [a.box(x0,x1,-.5,-.38,z0,z1,neon('#ff3c8c',.8)) for x0,x1,z0,z1 in((-4.75,-4.65,4.85,11.35),(4.65,4.75,4.85,11.35),(-4.75,4.75,11.3,11.4),(-4.75,4.75,4.8,4.9))]; board(a,-5.8,5.8,12.0,13.9,0,.3,n=1)
    for x in(-6.1,6.1): blade(a,x,4.4,7.4,1.1); 
    for f in(3,4,5): z=G0-.3+f*FH; [window(a,x0,x1,z+1.4,z+2.8,-.12,DKM) for x0,x1 in((-6.0,-4.0),(4.0,6.0))] if f>3 else None
    roof(a,w,d,h,ad=False)
def b4(a): # timber izakaya, two floors and a tiled roof
    w,d=6.4,8; h=6.6; W=wall('#c9bda4'); D=WOD; x=w/2; a.box(-x,x,0,d,-1.6,0,wall('#6f6d68'),'d'); a.side(x,0,d,0,h-.6,1,W); a.side(-x,0,d,0,h-.6,-1,W); a.back(-x,x,0,h-.6,d,W); shopfront(a,w,8,WOD,h=2.5); a.box(-x,x,0,.4,2.5,3.4,D,'b'); a.box(-x,-x+.22,0,.45,0,3.4,D); a.box(x-.22,x,0,.45,0,3.4,D)
    floor_wall(a,-x,x,3.4,h-.6,0,W,[(-2.7,-.2,4.1,5.5),(.2,2.7,4.1,5.5)]); [window(a,x0,x1,4.1,5.5,0,WOD,3,1.3) for x0,x1 in((-2.7,-.2),(.2,2.7))]
    if not LO: [a.box(x0+i*.13,x0+i*.13+.035,-.10,-.06,4.0,5.6,WOD) for x0 in(-2.7,.2) for i in range(20)]
    for z,y0,y1,dz in((3.35,-1.1,.05,.55),(h-.75,-.9,d/2,2.1)): # roofs: battened tiles
        a.add([(-x-.3,y0,z),(x+.3,y0,z),(x+.3,y1,z+dz),(-x-.3,y1,z+dz)],[(0,1,2,3),(3,2,1,0)],TIL); a.box(-x-.3,x+.3,y0-.04,y0+.05,z-.10,z+.04,TIL)
        if not LO:
            for i in range(24): q=-x-.28+(w+.56)*i/23; a.tube([(q,y0-.02,z+.03),(q,y1,z+dz+.03)],.045,TIL,5)
    a.add([(-x-.3,d/2,h+1.35),(x+.3,d/2,h+1.35),(x+.3,d+.9,h-.75),(-x-.3,d+.9,h-.75)],[(0,1,2,3)],TIL); [a.add([(s*x,0,h-.6),(s*x,d,h-.6),(s*x,d/2,h+1.2)],[(0,1,2) if s>0 else (2,1,0)],W) for s in(1,-1)]
    [lantern(a,-2.6+i*.87,-1.0,2.72,.9) for i in range(7)]; noren(a,4.2,2.42,'#7a1f16'); q=slot(); a.box(-1.7,1.7,-.18,0,2.62,3.25,WOD); a.front(-1.65,1.65,2.66,3.21,-.186,sg(1,.6),q,q+1)
def b5(a): # tiled hotel, small regular windows, full-height sign
    w,d,n=9,12,9; h=G0-.3+n*FH+.6; W=wall('#8a5a48',True); shell(a,w,d,h,W); shopfront(a,w,6,DKM,e=.9); a.box(-4.5,4.5,-1.3,0,2.85,3.15,DKM); a.box(-4.4,4.4,-1.2,-.05,2.82,2.85,lit('#ffe2b8',.7)); q=slot(); a.front(-2.4,2.4,3.2,3.9,-1.0,sg(1,.8),q,q+1); a.back(-2.4,2.4,3.2,3.9,-.98,DKM); upper(a,w-1.6,n,W,DKM,even(w-1.6,4,.6),.9,2.35,acs=0); a.front(-w/2,-w/2+.8,G0-.3,h,0,W); a.front(w/2-.8,w/2,G0-.3,h,0,W); u=slot(); blade(a,-4.1,5.2,8.4,1.05); blade(a,-4.1,14.4,8.4,1.05); roof(a,w,d,h,True,True)
def b6(a): # karaoke tower in neon tubes
    w,d,n=9,11,7; h=G0-.3+n*FH+.5; W=wall('#2a2733',True); shell(a,w,d,h,W); shopfront(a,w,3,DKM,e=1.2); board(a,-4.3,4.3,2.82,3.85,0,.3); upper(a,w,n,W,DKM,[(-3.9,-.2),(.2,2.3)],.5,2.75,skip=(3,),acs=0,e=1.3)
    for i,c in enumerate(('#ff3c8c','#28d7ff','#965aff')):
        k=.16*i; [a.box(x0,x1,-.10,-.04,z0,z1,neon(c,.9)) for x0,x1,z0,z1 in((-4.35+k,-4.29+k,4.2+k,h-.9-k),(2.65-k,2.71-k,4.2+k,h-.9-k),(-4.35+k,2.71-k,h-.96-k,h-.9-k))]
    z=G0-.3+3*FH; board(a,-3.6,2.1,z+.6,z+2.0,0,.25); [blade(a,3.7,4.3+i*3.9,3.7,1.0) for i in range(5)]; roof(a,w,d,h,False,True)
def b7(a): # pencil building with an outside stair
    w,d,n=6.6,10,6; h=G0-.3+n*FH+.5; W=wall('#b5b0a2'); shell(a,w,d,h,W); shopfront(a,w,255); awning(a,w-.5,3.45,'#b3261c'); upper(a,w,n,W,ALU,[(-2.95,.5)],.7,2.5,acs=.7)
    for f in range(n):
        z=G0-.3+f*FH; a.box(1.0,3.2,-1.15,0,z-.10,z,GRY); rail(a,1.0,3.2,-1.12,z); LO or [a.box(1.05+i*.21,1.05+i*.21+.24,-.62,-.10,z+.28*i,z+.28*i+.05,DKM) for i in range(1,10)]
        LO or a.box(3.12,3.2,-1.15,-1.07,z-FH,z,DKM)
    blade(a,-2.95,4.3,3.6,.85); blade(a,-2.95,8.2,3.6,.85); board(a,-2.9,.5,h-2.5,h-1.6,0) ; roof(a,w,d,h)
def b8(a): # game arcade, low and very bright
    w,d,n=14,14,3; h=G0-.3+n*FH+.8; W=wall('#34313c',True); shell(a,w,d,h,W); shopfront(a,w,3,DKM,e=1.35); board(a,-6.9,6.9,2.85,3.9,0,.5,n=3); floor_wall(a,-w/2,w/2,G0-.3,h-.7,0,W,[])
    for i in range(8 if LO else 15): x=-6.6+13.2*i/(7 if LO else 14); a.box(x-.05,x+.05,-.16,-.05,4.2,h-1.2,neon(['#ff3c8c','#28d7ff','#ffb43c'][i%3],.65))
    board(a,-5.2,5.2,6.4,8.9,-.16,.3,n=1); [blade(a,s*6.6,4.4,7.2,1.15) for s in(1,-1)]; q=slot(); a.front(-2.8,2.8,9.4,12.2,-.35,sg(4,1.2),q,q+1,.25,.75); a.box(-2.9,2.9,-.34,0,9.3,12.3,DKM,'b'); roof(a,w,d,h,False)
def b9(a): # apartments with balconies above a drugstore
    w,d,n=10,11,8; h=G0-.3+n*FH+.5; W=wall('#b9a88f',True); shell(a,w,d,h,W); shopfront(a,w,4,WHT,e=1.1); board(a,-4.9,4.9,2.82,3.62,0); upper(a,w,n,W,ALU,[(-4.5,-2.3),(-2.0,-.3),(.3,2.0),(2.3,4.5)],.1,2.3,acs=0,e=1.05)
    for f in range(n):
        z=G0-.3+f*FH; a.box(-4.9,4.9,-1.05,0,z-.12,z,W)
        if f%2: rail(a,-4.9,4.9,-1.02,z)
        else: a.box(-4.9,4.9,-1.05,-.97,z,z+1.0,W)
        a.box(-.06,.06,-1.02,0,z,z+FH-.12,W); LO or ac(a,-3.9,-.35,z+.02); LO or ac(a,3.9,-.35,z+.02)
        if not LO and f%3==1: [a.box(1.0+i*.42,1.34+i*.42,-.86,-.83,z+1.15,z+1.95,M('cl%d'%i,['#d8d4ca','#3a5a8a','#c8c4b8','#8a3a3a'][i],.9)) for i in range(4)]; a.tube([(.6,-.85,z+1.97),(3.2,-.85,z+1.97)],.015,ALU,4)
    blade(a,4.75,4.6,3.8,.95,-1.05); roof(a,w,d,h)
def seeded(f,i):
    def g(a): global R; R=np.random.default_rng(100+i); SLOT[0]=0; f(a)
    return g
for i,f in enumerate((b0,b1,b2,b3,b4,b5,b6,b7,b8,b9)): both(f'shop{i}',seeded(f,i))
# ---- street furniture
def pole(a): # concrete pole, transformer, cross arms, meter boxes; wires leave at 7.2, 8.0 and 8.8
    a.tube([(0,0,-.6),(0,0,4.5),(0,0,9.6)],[.17,.15,.11],wall('#9a9892'),7 if LO else 12)
    for z in(7.2,8.0,8.8): a.box(-.06,.06,-.95,.95,z-.05,z+.05,GRY); LO or [a.spin((0,y,z+.05),[(.05,0),(.06,.05),(.035,.08),(.05,.13),(0,.16)],WHT,6) for y in(-.85,-.45,.45,.85)]
    a.spin((.0,.42,5.9),[(0,-.02),(.27,0),(.29,.10),(.29,.85),(.25,.95),(0,1.0)],GRY,7 if LO else 12)
    if LO: return
    a.box(-.08,.08,.12,.4,6.1,6.2,DKM); a.box(-.08,.08,.12,.4,6.6,6.7,DKM); a.box(-.16,.16,-.30,-.12,1.5,2.1,GRY); a.box(-.12,.12,-.27,-.12,2.4,2.8,WHT); a.tube([(-.13,-.10,0),(-.13,-.10,6.8)],.03,PIP,5); a.spin((0,0,.5),[(.172,0),(.172,1.1)],M('hz','#d8a800',.6),12); q=slot(); a.front(-.13,.13,2.9,4.0,-.165,sg(0,.12),q,q+1); [a.box(-.02,.02,s*.15-.015,s*.15+.015,z,z+.03,ALU) for z in np.arange(2.4,7,.45) for s in(1,-1)]
def vend(a):
    for i in(0,1): x=-.98+i*1.0; a.box(x,x+.96,0,.72,.04,1.90,M('vb%d'%i,['#b9bcc0','#a01218'][i],.35)); q=slot(); a.front(x+.01,x+.95,.05,1.89,-.005,sg(3,.62),q,q+1); a.box(x+.05,x+.91,.05,.65,0,.04,BLK)
def stand(a): # lit pavement sign
    a.box(-.30,.30,-.16,.16,0,.10,DKM); a.box(-.27,.27,-.11,.11,.10,1.55,DKM); q=slot(); a.front(-.24,.24,.16,1.50,-.116,sg(0,.8),q,q+1,.0,1.); a.back(-.24,.24,.16,1.50,.116,sg(0,.8),q)
def bikes(a):
    for i in range(3):
        x=i*.62-.62; T=lambda p,r=.016,m=DKM: a.tube([(x+q[1]*.06,q[0],q[2]) for q in p],r,m,3 if LO else 5)
        for y in(-.52,.52): n=8 if LO else 16; T([(y+.33*math.cos(t),0,.34+.33*math.sin(t)) for t in np.linspace(0,2*np.pi,n+1)],.018,BLK)
        c=M('bk%d'%i,['#8a1c18','#c8ccd0','#1c3a66'][i],.35,.3); T([(-.52,0,.34),(-.12,0,.30),(.35,0,.78),(-.22,0,.72),(-.12,0,.30)],.02,c); T([(.52,0,.34),(.33,0,.98)],.018,c); T([(-.22,0,.72),(-.25,0,.92)],.014,ALU); a.box(x-.28,x+.28,.24,.28,.98,1.01,ALU); a.box(x-.08,x+.08,-.40,-.12,.92,.98,BLK); LO or a.box(x-.17,x+.17,.42,.72,.74,.98,GRY)
def signal(a): # mast arm reaching over the road along -Y, lamps face -X
    a.tube([(0,0,-.3),(0,0,6.4)],[.12,.09],WHT,6 if LO else 10); a.tube([(0,0,5.6),(0,-1.5,5.95),(0,-5.2,6.05)],[.06,.05,.045],WHT,5 if LO else 8)
    for y in(-4.6,): 
        a.box(-.12,.10,y-.62,y+.62,5.55,5.98,WHT); 
        for k,c in enumerate(('#20ffb0','#40300a','#400806')): t=np.linspace(0,2*np.pi,8 if LO else 14,endpoint=False); a.add([(-.126,y+.40-.40*k+.15*math.sin(q),5.765+.15*math.cos(q)) for q in t],[tuple(range(len(t)))[::-1]],lit(c,1. if k==0 else .1)); LO or a.box(-.34,-.12,y+.40-.40*k-.17,y+.40-.40*k+.17,5.92,5.94,WHT)
    a.box(-.10,.10,-.35,-.12,2.5,3.2,GRY); a.box(-.106,-.10,-.31,-.16,2.88,3.14,lit('#ff2a14',.3)); a.box(-.106,-.10,-.31,-.16,2.56,2.82,lit('#28ffb0',.9))
def lampc(a): # twin street lamp with a banner
    a.tube([(0,0,-.3),(0,0,3),(0,0,6.6)],[.10,.075,.055],DKM,6 if LO else 10)
    a.tube([(0,0,6.3),(0,-.9,6.75),(0,-1.9,6.8)],[.045,.04,.035],DKM,5); a.box(-.14,.14,-2.35,-1.45,6.74,6.84,DKM); a.box(-.11,.11,-2.3,-1.5,6.72,6.74,lit('#ffe6c4',1.)); a.tube([(0,0,4.7),(0,.75,4.7)],.02,DKM,4); a.tube([(0,0,3.0),(0,.75,3.0)],.02,DKM,4); q=slot(); a.side(.008,.10,.70,3.03,4.67,1,sg(0,.10),q); a.side(-.008,.10,.70,3.03,4.67,-1,sg(0,.10),q)
def gate(a): # neon arch over the street, spans 16.6 m along Y
    W_=8.35
    for s in(1,-1): a.box(-.28,.28,s*W_-.28,s*W_+.28,-.6,6.4,M('gt','#7a120e',.4)); a.box(-.38,.38,s*W_-.38,s*W_+.38,-.1,.7,wall('#8d8c88')); [a.box(q-.03,q+.03,s*W_+k-.03,s*W_+k+.03,1.0,6.2,neon('#ffb43c',.8)) for q in(-.30,.30) for k in(-.2,.2)]
    n=10 if LO else 20; P=[(-W_+2*W_*i/n,6.3+1.5*math.sin(math.pi*i/n)) for i in range(n+1)]
    for i in range(n):
        (y0,z0),(y1,z1)=P[i],P[i+1]; 
        for dz,c,x in((0,'#ff323c',.32),(2.15,'#ffb43c',.32),(2.32,'#ff3c8c',.32)): [a.tube([(sx*x,y0,z0+dz),(sx*x,y1,z1+dz)],.045,neon(c,.9),4) for sx in(1,-1)]
        a.add([(-.28,y0,z0),(-.28,y1,z1),(-.28,y1,z1+2.1),(-.28,y0,z0+2.1),(.28,y0,z0),(.28,y1,z1),(.28,y1,z1+2.1),(.28,y0,z0+2.1)],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(7,6,2,3)],M('gp','#1c1014',.4))
    for s in(1,-1): q=1; a.side(s*.34,-4.2,4.2,8.0-.35,9.75-.05,s,sg(4 if False else 1,1.),q)
    [lantern(a,0,y,z-.35,.8) for y,z in P[1:-1:1 if LO else 2]]
def garland(a): # lanterns on a line, 16 m along Y
    P=[(0,-8.+16*i/16,-1.0*math.sin(math.pi*i/16)) for i in range(17)]; a.tube(P,.012,BLK,3); [lantern(a,0,p[1],p[2]-.30,.85,['#ff3a14','#fff0d0'][i%2]) for i,p in enumerate(P[1:-1])]
def planter(a):
    a.box(-.7,.7,-.22,.22,0,.42,wall('#8d8c88')); r=np.random.default_rng(4); m=M('lf','#24381c',.7)
    for _ in range(30 if LO else 150): c=np.array([r.uniform(-.62,.62),r.uniform(-.2,.2),r.uniform(.42,.85)]); u=r.normal(size=3); u/=np.linalg.norm(u); v=np.cross(u,r.normal(size=3)); v/=np.linalg.norm(v); s=.11 if LO else .06; a.add([tuple(c-u*s),tuple(c+v*s*.5),tuple(c+u*s),tuple(c-v*s*.5)],[(0,1,2,3),(3,2,1,0)],m)
def post(a): a.tube([(0,0,-.2),(0,0,.80)],.035,WHT,6); a.spin((0,0,.80),[(.036,0),(.03,.03),(0,.04)],WHT,6)
for n,f,k in(('pole',pole,8),('vend',vend,8),('stand',stand,8),('bikes',bikes,6),('signal',signal,5),('lampc',lampc,5),('gate',gate,6),('garland',garland,0),('planter',planter,6),('gpost',post,5)): both(n,seeded(f,7),k)
with open(OUT,'wb') as f:
    vb=b''.join(q[1] for q in PACK); f.write(b'AGP2'+struct.pack('<III',len(PACK),len(vb),0))
    for n,v,i,lo,hi in PACK: f.write(n.encode().ljust(16,b'\0')+struct.pack('<II6f',len(v)//32,len(i)//4,*lo,*hi))
    f.write(vb); [f.write(q[2]) for q in PACK]
print('PACK',len(PACK),'meshes',os.path.getsize(OUT)//1024,'KB')
