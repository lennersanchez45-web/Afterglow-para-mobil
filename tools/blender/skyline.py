"""Skyline towers (with their distance versions) and the bridge pylon: skyline.py <out.agp>. Facade uv is in metres."""
import sys, os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'assets.py')).read().split('# ---------------- models')[0])
reset()
FA=lambda:m_('facade','#2a2d38',.35,0,0,FAC); WL=lambda:m_('fwall','#2a2d38',.8,1,0,FAC); NE=lambda:m_('neonw','#ffffff',.4,0,1,NEON); RL=lambda:m_('red','#ff2010',.4,0,1,LIT)
def skin(name,rings,m,off=0,cap=True,smooth=None):
    """Closed outlines stacked upwards; u runs along the outline of the first ring, v is height."""
    n=len(rings[0][1]); P=np.array([[(x,y,z) for x,y in pts] for z,pts in rings],float); b=P[0]; L=np.r_[0,np.cumsum(np.linalg.norm(np.roll(b,-1,0)-b,axis=1))]; V=[];F=[];U=[]
    for k in range(len(rings)-1):
        for i in range(n):
            j=(i+1)%n; F.append(tuple(range(len(V),len(V)+4))); V+=[P[k,i],P[k,j],P[k+1,j],P[k+1,i]]; U+=[(off+L[i],P[k,i,2]),(off+L[i+1],P[k,j,2]),(off+L[i+1],P[k+1,j,2]),(off+L[i],P[k+1,i,2])]
    if smooth:
        me=bpy.data.meshes.new(name); W=[tuple(q) for r in P for q in r]; me.from_pydata(W,[],[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(len(rings)-1) for i in range(n)]); me.materials.append(m); u=me.uv_layers.new(); u.data.foreach_set('uv',np.array(U,np.float32).ravel()); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(smooth)); o=link(bpy.data.objects.new(name,me))
    else: o=mesh(name,V,F,m); u=o.data.uv_layers.new(); u.data.foreach_set('uv',np.array(U,np.float32).ravel())
    r=[o]
    if cap: q=mesh('cap',P[-1],[tuple(range(n))],WL()); r.append(q)
    return r
def rect(cx,cy,w,d,ch=0.):
    x,y=w/2,d/2
    if ch<=0: return [(cx-x,cy-y),(cx+x,cy-y),(cx+x,cy+y),(cx-x,cy+y)]
    return [(cx-x+ch,cy-y),(cx+x-ch,cy-y),(cx+x,cy-y+ch),(cx+x,cy+y-ch),(cx+x-ch,cy+y),(cx-x+ch,cy+y),(cx-x,cy+y-ch),(cx-x,cy-y+ch)]
def round_(cx,cy,w,d,r,k=5):
    out=[]
    for sx,sy,a0 in((1,-1,-90),(1,1,0),(-1,1,90),(-1,-1,180)): out+=[(cx+sx*(w/2-r)+r*math.cos(math.radians(a0+90*i/k)),cy+sy*(d/2-r)+r*math.sin(math.radians(a0+90*i/k))) for i in range(k+1)]
    return out
def oval(a,b,n=28,rot=0): return [(a*math.cos(t)*math.cos(rot)-b*math.sin(t)*math.sin(rot),a*math.cos(t)*math.sin(rot)+b*math.sin(t)*math.cos(rot)) for t in np.linspace(0,2*math.pi,n,endpoint=False)]
def pbox(c,s,rot=None): return box('p',c,s,WL(),.0,rot)
def band(pts,z,h,g): # ledge around an outline
    cx,cy=np.mean(pts,0); q=[(cx+(x-cx)*(1+g/max(abs(x-cx),abs(y-cy),1)),cy+(y-cy)*(1+g/max(abs(x-cx),abs(y-cy),1))) for x,y in pts]; r=skin('bd',[(z,q),(z+h,q)],WL()); r.append(mesh('u',[(x,y,z) for x,y in q],[tuple(range(len(q)))[::-1]],WL())); return r
def plant(cx,cy,w,d,z,seed,n=4): # machinery on the roof behind a screen
    r=np.random.default_rng(seed); o=[pbox((cx,cy-d/2+.1,z+.55),(w,.2,1.1)),pbox((cx,cy+d/2-.1,z+.55),(w,.2,1.1)),pbox((cx-w/2+.1,cy,z+.55),(.2,d,1.1)),pbox((cx+w/2-.1,cy,z+.55),(.2,d,1.1))]
    for _ in range(n): s=(r.uniform(2,5),r.uniform(1.5,4),r.uniform(1.4,3.4)); o.append(pbox((cx+r.uniform(-.3,.3)*w,cy+r.uniform(-.3,.3)*d,z+s[2]/2),s))
    return o
def mast(x,y,z,h): return [tobj('an',[(x,y,z),(x,y,z+h*.55),(x,y,z+h)],[.28,.16,.05],WL(),5),box('rl',(x,y,z+h),(.45,.45,.45),RL())]
def crown(pts,z): # a line of light around the top, set into its own ledge
    cx,cy=np.mean(pts,0); q=[(cx+(x-cx)*1.012,cy+(y-cy)*1.012) for x,y in pts]; return skin('cr',[(z,q),(z+.35,q)],NE(),cap=False)
def T0(lo): # flats with balconies all the way up
    a=rect(0,0,20,15); o=skin('w',[(-4,a),(46,a)],FA()); o+=skin('core',[(-4,rect(0,8.6,7,4)),(50,rect(0,8.6,7,4))],WL())
    if not lo:
        for k in range(14):
            z=3.3+k*3.1
            for s in(1,-1): o+=[pbox((s*4.9,-8.2,z),(8.6,1.5,.16)),pbox((s*4.9,-8.9,z+.55),(8.6,.08,1.0)),pbox((s*9.15,-8.2,z+.55),(.08,1.5,1.0))]
        o+=[pbox((0,-8.3,21),(.5,1.7,48)),pbox((9.4,-8.3,21),(.25,1.7,48)),pbox((-9.4,-8.3,21),(.25,1.7,48))]
    else: o+=[pbox((s*4.9,-8.2,21),(8.6,1.4,48)) for s in(1,-1)]
    return o+plant(0,0,19.6,14.6,46,1)+mast(1,8.6,50,6)
def T1(lo): # stepped tower with notched corners and a spire
    o=[]; Z=[(-4,24,24,22),(24,58,19,18),(58,82,14.5,13.5),(82,94,9,8.5)]
    for i,(z0,z1,w,d) in enumerate(Z):
        a=rect(0,0,w,d,1.6); o+=skin('w',[(z0,a),(z1,a)],FA(),off=i*64)+band(a,z1-.5,1.1,.35)
        if not lo:
            for k in range(-2,3):
                for s in(1,-1): o+=[pbox((k*w/6.2,s*(d/2+.18),(z0+z1)/2),(.42,.40,z1-z0)),pbox((s*(w/2+.18),k*d/6.2,(z0+z1)/2),(.40,.42,z1-z0))]
    a=rect(0,0,9,8.5,1.6); o+=skin('pk',[(94,a),(101,[(x*.12,y*.12) for x,y in a])],WL(),cap=False)+crown(rect(0,0,14.5,13.5,1.6),81)+mast(0,0,101,15); return o
def T2(lo): # slim glass slab, rounded ends, raked top
    a=round_(0,0,17,24,3.2,2 if lo else 5); top=[(x,y) for x,y in a]; o=skin('w',[(-4,a),(98,a)],FA(),smooth=40,cap=False); n=len(a); V=[(x,y,98) for x,y in a]+[(x,y,102+(y+12)*.42) for x,y in a]; o.append(mesh('rk',V,[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[tuple(range(n,2*n))],WL()))
    if not lo:
        for k in range(9):
            for s in(1,-1): o.append(pbox((s*8.75,-8.8+k*2.2,48),(.5,.16,103)))
    for z in(30,64): o+=band(a,z,1.4,.25)
    return o+crown(a,97.4)+mast(0,9,110,8)
def T3(lo): # podium, two slabs slid past each other, bridge between
    p=rect(0,0,32,24); o=skin('p',[(-4,p),(13,p)],FA())+band(p,12.6,1.0,.4); a=rect(-5.5,-2,13,18); b=rect(6.5,2.5,11,17); o+=skin('a',[(13,a),(66,a)],FA(),70)+skin('b',[(13,b),(50,b)],FA(),140)+plant(-5.5,-2,13,18,66,3)+plant(6.5,2.5,11,17,50,4)
    if not lo:
        for z in np.arange(16.4,64,3.3): o.append(pbox((-12.2,-2,z),(.5,18.3,.35)))
        for z in np.arange(16.4,49,3.3): o.append(pbox((12.2,2.5,z),(.5,17.3,.35)))
    return o+crown(a,65.4)+mast(-7,4,67,9)
def T4(lo): # oval tower that turns a little on its way up
    n=16 if lo else 32; K=5 if lo else 13; R=[]
    for i in range(K): t=i/(K-1); s=1-.24*t**1.8; R.append((-4+92*t,oval(12.5*s,9.2*s,n,.55*t)))
    o=skin('w',R,FA(),smooth=60)
    if not lo:
        for z in np.arange(10,88,12.6): t=(z+4)/92; s=1-.24*t**1.8; o+=band(oval(12.5*s,9.2*s,n,.55*t),z,.55,.35)
    a=R[-1][1]; o+=crown(a,87.4)+[lay_(lathe('hp',[(0,0),(6.6,0),(6.6,.5),(0,.5)],WL(),20),90)]+[pbox((0,0,89),(3,3,2.2))]+mast(3,2,88,11); return o
def lay_(o,z): o.rotation_euler=(math.pi/2,0,0); o.location=(0,0,z); return o
def T5(lo): # older office block: deep piers, cornice, water tanks
    a=rect(0,0,26,16); o=skin('w',[(-4,a),(33,a)],FA())+band(a,32.4,1.3,.7)+band(a,4.6,.6,.35)+plant(0,0,25,15,33.6,6,2)
    if not lo:
        for k in range(9):
            for s in(1,-1): o.append(pbox((-12.4+k*3.1,s*8.2,18.5),(.7,.5,28)))
        for k in range(5):
            for s in(1,-1): o.append(pbox((s*13.2,-7.4+k*3.7,18.5),(.5,.7,28)))
        for x,y in((7,2),(3.6,3)): o+=[lay_(lathe('wt',[(0,0),(1.4,0),(1.4,2.6),(0,3.4)],WL(),14),36)]; o[-1].location=(x,y,36.0); o+=[pbox((x+a_*.9,y+b_*.9,34.8),(.16,.16,2.6)) for a_ in(1,-1) for b_ in(1,-1)]
    return o+skin('hd',[(33,rect(-7,1,6,6)),(39,rect(-7,1,6,6))],WL())+mast(-7,1,39,6)
for i,f in enumerate((T0,T1,T2,T3,T4,T5)): put(f'tower{i}',f(False)); fresh(); put(f'tower{i}_l',f(True)); fresh()
# --- pylon: hollow steel legs in welded plates, portal beams, anchor boxes for the cables, ladder and rails, caissons in the water. Light lines are a mesh of their own, so only they take the colour.
def leg(z): return (np.interp(z,[-34,-2,30,62,66],[10.5,9.6,8.2,1.75,1.55]),np.interp(z,[-34,-2,30,62,66],[2.5,2.15,1.85,1.5,1.45]),np.interp(z,[-34,-2,30,62,66],[1.75,1.5,1.3,1.0,.95])) # y, half depth, half width
def pylon():
    ST=m_('pyl','#b9bbb8',.48); JT=m_('pylj','#5a5d60',.6); GS=m_('pylg','#7e8286',.45,.8); CB=m_('pylc','#8f8c85',.85,0,0,CONC); o=[]
    for s in(1,-1):
        Z=[-34,-2,8,19,30,41,52,62,66]; V=[]
        for z in Z:
            y,a,b=leg(z); c=.34
            for dx,dy in((-a,-b+c),(-a+c,-b),(a-c,-b),(a,-b+c),(a,b-c),(a-c,b),(-a+c,b),(-a,b-c)): V.append((dx,s*y+dy*1.,z))
        q=recalc(mesh('l',V,[tuple(f) for f in grid_faces(len(Z),8,True)]+[tuple(range(8)),tuple(range(len(V)-8,len(V)))],ST,28)); o.append(q)
        for z in np.arange(-1,64,3.6): # field joints: a proud splice plate with bolt rows on the road side
            y,a,b=leg(z); o.append(box('j',(0,s*y,z),(2*a+.05,2*b+.05,.10),JT,.0)); o.append(box('sp',(-a-.02,s*y,z),(.05,1.5*b,.62),ST,.0))
            if z<34:
                for by in(-.5,-.25,0,.25,.5): 
                    for bz in(-.18,.18): o.append(box('bt',(-a-.055,s*y+by*b*1.3,z+bz),(.04,.055,.055),GS))
        for z in np.arange(1,60,.45): y,a,b=leg(z); o.append(box('ld',(a+.16,s*y,z),(.03,.42,.03),GS))
        for e in(.21,-.21): o.append(tobj('lr',[(leg(z)[1]+.16,s*leg(z)[0]+e,z) for z in np.linspace(.6,60,9)],[.022]*9,GS,4))
        for j in range(1,10):
            z=34+j*3.1; y,a,b=leg(min(z,64))
            for e in(1,-1): q=box('ab',(e*(a+.16),s*(y+.12),z),(.60,.52,.72),ST,.03,seg=1); q.rotation_euler=(0,e*.5,0); o.append(q)
        o+=[box('cs',(0,s*10.6,-13.2),(9.5,7.5,4.2),CB,.35),box('ct',(0,s*10.6,-10.9),(8.2,6.2,.5),CB,.1),box('fl',(-3.0,s*9.2,.42),(.5,.5,.35),GS,.03,seg=1)]
        q=box('fe',(-3.0,s*9.2,.62),(.40,.40,.05),m_('pyle','#ffe2b8',.3,0,.5,LIT)); o.append(q)
    for z,h,d in((-4.2,2.6,3.2),(32,2.3,2.6),(50,1.5,2.0)):
        y=leg(z)[0]; o.append(box('b',(0,0,z),(d,2*y,h),ST,.12)); o+=[box('bj',(0,k*y/3,z),(d+.05,.10,h+.05),JT) for k in range(-2,3)]
        if z>0: o+=[box('wk',(-d/2-.55,0,z-h/2+.1),(1.1,2*y-1.5,.08),GS)]+[tobj('hr',[(-d/2-1.05,-y+.9,z-h/2+q),(-d/2-1.05,y-.9,z-h/2+q)],[.025,.025],GS,4) for q in(.65,1.15)]+[box('hp',(-d/2-1.05,k*1.4,z-h/2+.62),(.05,.05,1.1),GS) for k in range(-int((y-1)/1.4),int((y-1)/1.4)+1)]
    o+=[box('hd',(0,0,65.5),(3.4,5.2,3.4),ST,.25),box('hc',(0,0,67.4),(3.8,5.6,.3),JT,.05)]+[box('rl',(0,s*1.9,67.9),(.5,.5,.7),RL()) for s in(1,-1)]+mast(0,0,67.5,7)
    put('pylon',o,ao=6,dist=2.5); fresh()
    o=[]
    for s in(1,-1):
        P=[(-leg(z)[1]-.03,s*leg(z)[0],z) for z in(2.2,16,29.5)]+[]
        for (a,b) in zip(P,P[1:]): L=math.dist(a,b); q=box('ln',tuple((np.array(a)+b)/2),(.09,.20,L),NE()); q.rotation_euler=(-math.atan2(b[1]-a[1],b[2]-a[2]),math.atan2(b[0]-a[0],b[2]-a[2]),0); o.append(q)
        a,b=(-leg(34)[1]-.03,s*leg(34)[0],34),(-leg(61)[1]-.03,s*leg(61)[0],61); L=math.dist(a,b); q=box('ln',tuple((np.array(a)+b)/2),(.09,.18,L),NE()); q.rotation_euler=(-math.atan2(b[1]-a[1],b[2]-a[2]),math.atan2(b[0]-a[0],b[2]-a[2]),0); o.append(q)
    put('pylonglow',o); fresh()
pylon()
with open(OUT,'wb') as f:
    vb=b''.join(q[1] for q in PACK); f.write(b'AGP2'+struct.pack('<III',len(PACK),len(vb),0))
    for n,v,i,lo,hi in PACK: f.write(n.encode().ljust(16,b'\0')+struct.pack('<II6f',len(v)//32,len(i)//4,*lo,*hi))
    f.write(vb); [f.write(q[2]) for q in PACK]
print('PACK',len(PACK),'meshes',os.path.getsize(OUT)//1024,'KB')
