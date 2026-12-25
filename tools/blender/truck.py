"""The medium box truck in traffic. Sizes come from solving the camera of a real photograph (wheel, number plate and the box's own
edges fix the scale); features drawn on that photograph are laid onto the cab through the same camera. No badges or names.
Origin while modelling: ground under the front axle, x forward, y to the vehicle's left. Run: truck.py -- export <dir> | preview <png prefix>"""
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import cars; from cars import *
AV=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
for k_,v_ in dict(panel='#c3c8cc',frame='#a9aeb2',white='#d9d8d2').items(): COL[k_]=v_; cars.COL[k_]=v_
WT=.403; WB=4.20; OFF=2.557; XB1=-.80; XB0=-6.36; BW=1.181; BZ0,BZ1=.863,3.336; FT,RT=.981,1.140   # wheelbase and box of the shorter standard body, all else as measured
# ---- the photograph's camera
_q=dict(f=2907.519,yaw=-2.381,pit=.023,rol=.02,t=(-1.899,1.633,17.495))
def _cam():
    a,b,c=_q['yaw'],_q['pit'],_q['rol']; f=np.array([np.cos(a)*np.cos(b),np.sin(a)*np.cos(b),-np.sin(b)]); r=np.cross(f,[0,0,1.]); r/=np.linalg.norm(r); u=np.cross(r,f); return np.stack([r*np.cos(c)+u*np.sin(c),-(u*np.cos(c)-r*np.sin(c)),f])
CR=_cam(); CC=-CR.T@np.array(_q['t'])
A_=lambda x,y:(x/2.4+71.1,y/2.4+305.8); B_=lambda x,y:(x/2.4+71.1,y/2.4+540.4)   # the two enlarged crops that were traced
def pick(sk,uv):
    d=CR.T@np.array([(uv[0]-640)/_q['f'],(uv[1]-480)/_q['f'],1.]); p,_,_,_=sk.b.ray_cast(Vector(CC),Vector(d).normalized()); return None if p is None else np.array(p)
# ---- cab: plan outlines stacked from the bumper's lower edge to the roof
ZX=[(.29,1.235),(.33,1.262),(.42,1.285),(.56,1.300),(.70,1.303),(.775,1.297)]                                   # bumper, on the centre line
ZP=[(.83,1.243),(.90,1.262),(1.13,1.279),(1.415,1.264),(1.52,1.238),(1.60,1.198),(2.0,1.096),(2.40,.996),(2.47,.966)]   # panel, screen, visor
def side_y(z): return float(interp([(.29,1.030),(.42,1.050),(.8,1.062),(1.5,1.062),(2.0,1.028),(2.47,.985)],np.array([z]))[0])
def plan(x0,Y,xb,rc,rb,bow=.165):
    """Right half and left half of one outline, always the same number of points."""
    ye=Y-rc; f=lambda y: x0-bow*y*y; X=f(ye)-.55*rc; h=[(f(y),y) for y in np.linspace(0,ye,15)[:-1]]
    a=np.array([f(ye),ye]); t=np.array([-2*bow*ye,1.]); t/=np.linalg.norm(t); e=np.array([X-.75*rc,Y]); b=a+t*((Y-a[1])/t[1]); h+=[tuple((1-s)**2*a+2*s*(1-s)*b+s*s*e) for s in np.linspace(0,1,10)[:-1]]
    h+=[(x,Y) for x in np.linspace(e[0],xb+rb,20)[:-1]]; c0=np.array([xb+rb,Y-rb]); h+=[(c0[0]-rb*math.sin(s),c0[1]+rb*math.cos(s)) for s in np.linspace(0,math.pi/2,6)[:-1]]; h+=[(xb,y) for y in np.linspace(Y-rb,0,9)]
    return np.array(h+[(x,-y) for x,y in h[-2:0:-1]])
def cab_shell():
    R=[]; zx=lambda K,z: float(interp(K,np.array([z]))[0]); XB=-.490
    def row(z,x0,Y=None,d=0.,rc=.13,rb=.055): Y=side_y(z) if Y is None else Y; P=plan(x0-d,Y-d,XB+min(d,.4),max(rc-d*.5,.03),max(rb,min(d,.15))); R.append(np.column_stack([P,np.full(len(P),z)]))
    row(.268,1.170,side_y(.29)-.05); row(.276,1.212,side_y(.29)-.018); row(.290,1.235)
    for z in(.31,.33,.36,.40,.45,.50,.56,.62,.68,.73,.760): row(z,zx(ZX,z))
    n0=len(R); w=lambda P,d: (lambda k: np.column_stack([P[:,0]-d*k,P[:,1]*(1-.012*k),P[:,2]]))(sm(.80,1.0,P[:,0]))   # the ledge between bumper and panel dies out along the side
    for z,d in((.775,.004),(.783,.012),(.787,.026),(.789,.075),(.822,.080),(.824,.012),(.828,.003)):
        x=zx(ZX,.775) if z<.8 else zx(ZP,.83); row(z,x); R[-1]=w(R[-1],d)
    for z in list(np.arange(.85,1.60,.05))+list(np.arange(1.60,2.44,.07)): row(float(z),zx(ZP,z))
    r=.105; z0=2.462; x0=zx(ZP,2.462); Y0=side_y(2.462)
    for t in np.linspace(0,math.pi/2,10): row(z0+r*math.sin(t),x0,Y0,r*(1-math.cos(t))+.0001,.13,.10)
    for d in(.14,.20,.30,.42,.55,.68): u=(d-r)/.6; row(z0+r+.022*(1-(1-min(u,1))**2),x0,Y0,d,.13,.10)
    n,K=len(R),len(R[0]); V=np.array(R).reshape(-1,3); F=[tuple(f) for f in grid_faces(n,K,True).tolist()]; top=(n-1)*K; h=(K+2)//2
    cap=lambda b,rev: [(lambda q: q[::-1] if rev else q)(tuple(dict.fromkeys((b+i,b+i+1,b+(K-i-1)%K,b+(K-i)%K)))) for i in range(h-1)]
    return V,F+[q for q in cap(top,False)+cap(0,True) if len(q)>2]
def truck_wheel(c,wh,rear):
    """Steel disc wheel with a rib tyre; outer face at y=0, tyre towards -y. The front disc stands out, the rear pair is dished in."""
    m=c.mt; W=.225; R0=WT
    def tyre(o):
        P=[(.226,o-W+.016),(.240,o-W+.004),(.290,o-W-.012),(.340,o-W-.010),(.380,o-W+.003),(R0-.008,o-W+.018),(R0,o-W+.030)]
        for g in(-.170,-.1125,-.055): P+=[(R0,o+g-.007),(R0-.012,o+g-.004),(R0-.012,o+g+.004),(R0,o+g+.007)]
        P+=[(R0,o-.030),(R0-.008,o-.018),(.380,o-.003),(.366,o+.004),(.364,o+.0065),(.355,o+.007),(.353,o+.005),(.330,o+.011),(.290,o+.012),(.262,o+.006),(.240,o-.004),(.226,o-.016)]; lathe('tire',P,m('rubber'),72,wh,smooth=40)
        lathe('rimo',[(.224,o-W+.01),(.236,o-W+.004),(.236,o-W+.012),(.214,o-W+.03),(.206,o-.05),(.214,o-.024),(.224,o-.010),(.236,o-.002),(.2385,o+.004),(.233,o+.006),(.224,o+.002),(.2100,o-.012),(.2040,o-.040),(.2040,o-.070)],m('frame'),72,wh,smooth=40)
        for k in range(44):   # shoulder notches
            a=k*2*math.pi/44; q=[(r*math.cos(a+e),y,r*math.sin(a+e)) for r,y in((R0+.0005,o-.034),(R0-.007,o-.0165),(.383,o-.0015)) for e in(-.010,.010)]; mesh('sipe',q,[(0,2,3,1),(2,4,5,3)],m('dark'),None,wh)
    tyre(0.); [tyre(-.265)] if rear else None
    if not rear: D=[(.204,-.040),(.192,-.034),(.178,-.012),(.166,.014),(.150,.030),(.128,.036),(.098,.036),(.094,.040),(.090,.052),(.070,.060)]
    else: D=[(.204,-.040),(.196,-.052),(.186,-.085),(.176,-.112),(.160,-.128),(.130,-.132),(.098,-.132),(.094,-.128),(.090,-.060),(.078,-.030),(.062,-.022)]
    # hand holes are cut as real openings: the disc is laid out as a grid with gaps
    N=80; prof=np.array(D); P=[]; 
    for a_,b_ in zip(prof[:-1],prof[1:]): k=max(1,int(np.hypot(*(b_-a_))/.008)); P+=[a_+(b_-a_)*i/k for i in range(k)]
    P=np.array(P+[prof[-1]]); a=np.linspace(0,2*np.pi,N,endpoint=False); V=np.stack([P[:,0][:,None]*np.cos(a),np.broadcast_to(P[:,1][:,None],(len(P),N)),P[:,0][:,None]*np.sin(a)],-1).reshape(-1,3); F=[]; rm=(.180 if not rear else .184); hw=.0155
    for f in grid_faces(len(P),N,True).tolist():
        g=V[f].mean(0); r=math.hypot(g[0],g[2]); an=math.atan2(g[2],g[0]); k=round(an/(math.pi/5)); da=(an-k*math.pi/5)*r
        if (da/.029)**2+((r-rm)/hw)**2>1: F.append(f)
    o=mesh('disc',V,np.array(F),m('frame'),45,wh); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.008; s.offset=0; recalc(o)
    lathe('back',[(0,-.150),(.206,-.150)],m('dark'),32,wh); y0=.036 if not rear else -.132; yc=.060 if not rear else -.022
    lathe('hubc',[(0,yc+.012),(.040,yc+.011),(.052,yc+.004),(.056,yc-.010),(.070 if not rear else .062,yc-.012)],m('steel'),36,wh)
    for i in range(6):
        t=i*math.pi/3+.26; x,z=.111*math.cos(t),.111*math.sin(t)
        for nm,pr,n in(('nut',[(0,y0+.030),(.0085,y0+.030),(.0085,y0+.026),(.0165,y0+.024),(.0185,y0+.020),(.0185,y0)],6),('was',[(.0185,y0+.004),(.0245,y0+.003),(.0250,y0)],16)): b=lathe(nm,pr,m('steel'),n,wh); b.location=(x,0,z)
    if rear:
        for i in range(8): t=i*math.pi/4; b=lathe('bolt',[(0,yc+.010),(.007,yc+.010),(.007,yc-.004)],m('steel'),6,wh); b.location=(.047*math.cos(t),0,.047*math.sin(t))
def build_truck(lite=False,steer=0.):
    d=dict(two=None,doors=2,stock=True); c=Car(d); c.lite=True; R=c.root; V,F=cab_shell(); c.sk=Skin(V,F); body=recalc(mesh('body',V,F,c.mt('paint'),None,R)); c.body=body; s=c.solid; mt=c.mt
    P=lambda uv: pick(c.sk,uv); fr=F_front(); fs=lambda sg: F_side(sg)
    sidepts=lambda L: [tuple(P(q)[[0,2]]) for q in L]; frontpts=lambda L: [tuple(P(q)[[1,2]]) for q in L]; mir=lambda L: [(-y,z) for y,z in L]
    # wheel opening: through the whole cab, with the floor above it
    arch=[(.86,.10),(.79,.30),(.70,.375),(.600,.455),(.545,.565),(.505,.68),(.440,.780),(.345,.865),(.225,.922),(.100,.950),(-.20,.962),(-.80,.968),(-.80,.10)]; c.cut(prism('arch',arch,'y',(-1.4,1.4),mt('dark'),parent=R))
    # windscreen
    W=soft([(-.905,1.600),(-.60,1.562),(0,1.545),(.60,1.562),(.905,1.600),(.872,2.375),(.835,2.425),(0,2.448),(-.835,2.425),(-.872,2.375)],.05); c.pocket(W,fr,.085,'trim'); c.patch(inset(W,.004),fr,'trim',-.0135,.05); c.patch(inset(W,.022),fr,'glass',-.012,.05); c.rim(W,inset(W,.004),fr,'trim',.0005,-.013)
    for y0,y1,z1 in((.62,.06,1.80),(-.05,-.61,1.80)):   # wipers
        p0=c.at(y0*.9,1.52,fr,-.022); p1=c.at(y1+.12,1.665,fr,-.012); c.tube([p0,(p0+p1)/2+[.02,0,.012],p1],[.011,.008,.006],'trim',8); b0=c.at(y1+.33,1.585,fr,-.004); b1=c.at(y1-.05,1.735,fr,-.004); c.tube([b0,(b0+b1)/2,b1],.007,'trim',6); c.tube([p0-[.03,0,0],p0+[.012,0,0]],.017,'trim',12)
    # front panel, its grips and shut lines
    c.line([(-.99,1.395),(-.80,1.425),(-.40,1.438),(0,1.442),(.40,1.438),(.80,1.425),(.99,1.395)],fr,.006)
    for sg in(1,-1):
        c.line([(sg*.800,1.424),(sg*.803,1.20),(sg*.775,1.10),(sg*.715,.965),(sg*.690,.835)],fr,.006)
    for y in(.0,):
        q=rp([(y-.30,1.462),(y+.30,1.462),(y+.27,1.505),(y-.27,1.505)],.018); c.pocket(q,fr,.030,'dark'); o=c.tube([c.at(y+t,1.487,fr,-.010) for t in np.linspace(-.255,.255,9)],.0125,'trim',10)
    G=soft([(-.690,1.128),(-.30,1.150),(0,1.158),(.30,1.150),(.690,1.128),(.655,.985),(.592,.880),(0,.868),(-.592,.880),(-.655,.985)],.045); c.pocket(G,fr,.075,'dark'); c.rim(G,inset(G,.012),fr,'trim',.0015,-.010); c.rim(inset(G,.012),inset(G,.013),fr,'trim',-.010,-.055)
    for z,h in((.918,.034),(.974,.034),(1.030,.034),(1.086,.034)):
        ye=.60 if z<.95 else .655 if z<1.0 else .672; Y=np.linspace(-ye,ye,31); V_=[]
        for y in Y: p=c.at(y,z+.012*(1-(y/.69)**2),fr); V_+=[p+[-.018,0,h/2],p+[-.013,0,h/2-.004],p+[-.022,0,-h/2],p+[-.040,0,-h/2],p+[-.040,0,h/2]]
        recalc(mesh('slat',V_,[tuple(f) for f in grid_faces(31,5,True).tolist()],mt('trim'),35,R))
    c.tube([c.at(y,1.012+.012*(1-(y/.69)**2),fr,.012) for y in np.linspace(-.655,.655,31)],.0075,'steel',8)
    # bumper: three openings above, two below, each with a mesh floor
    for q in([(-.076,.672),(.076,.672),(.068,.588),(-.068,.588)],[(.150,.670),(.440,.662),(.412,.580),(.162,.586)],[(.262,.470),(.608,.466),(.585,.392),(.280,.392)]):
        for sg in(1,-1) if q[0][0]>0 else(1,): Q=rp([(sg*y,z) for y,z in q],.016); c.pocket(Q,fr,.06,'dark'); c.rim(Q,inset(Q,.004),fr,'paint',.0002,-.008); [c.tube([c.at(sg*float(y),z,fr,.035) for y in np.linspace(abs(q[0][0])*(1 if q[0][0]>0 else -1)+.02,q[1][0]-.03,7)],.0035,'trim',6) for z in np.arange(q[2][1]+.018,q[0][1]-.012,.021)]
    c.line([(-1.02,.488),(-.60,.500),(0,.505),(.60,.500),(1.02,.488)],fr,.005)
    # head lamps low in the bumper, turn lamps on the cab's corners
    for sg in(1,-1):
        L3=[(1.17,sg*.572,.685),(1.05,sg*.900,.692),(1.05,sg*.905,.655),(1.05,sg*.895,.585),(1.12,sg*.70,.570),(1.17,sg*.560,.575),(1.2,sg*.545,.610)]; c.unit(L3,.018,[(1.15,.655,.628,.040),(1.08,.800,.632,.036)],'bowl',sg,.060)
        q=[(1.00,sg*1.035,1.290),(1.10,sg*.985,1.262),(1.12,sg*.925,1.205),(1.15,sg*.860,1.120),(1.16,sg*.806,.985),(1.17,sg*.760,.952),(1.10,sg*.90,.940),(.98,sg*1.052,.944)]; q=[tuple(c.sk.b.find_nearest(Vector(p))[0]) for p in q]; fh,Q,to=F_at(c,q); Q=soft(Q,.02); c.pocket(Q,fh,.030,'dark'); c.line(Q,fh,.005,'dark',True); I=inset(Q,.004); c.patch(I,fh,'amber',-.003,.03)
        lo=min(p_[1] for p_ in I); hi=max(p_[1] for p_ in I)
        for z in np.linspace(lo+.14,hi-.03,5):   # ribs behind the cover
            X=[p_ for p_ in dense(I,.006) if abs(p_[1]-z)<.0055]; a,b=min(x[0] for x in X)+.008,max(x[0] for x in X)-.008
            if b-a>.03: c.tube([c.at(u,z,fh,.002) for u in np.linspace(a,b,6)],.0035,'amber',6)
        # doors
        f=fs(sg); D_=[(1.005,.60),(1.012,.90),(1.006,1.35),(.985,1.64),(.915,2.19),(.875,2.36),(.810,2.415),(.70,2.430),(-.130,2.436),(-.205,2.400),(-.222,2.32),(-.214,1.85),(-.202,1.13),(-.222,.995)]; c.line(D_,f,.0055)
        c.line([(-.202,1.122),(-.486,1.130)],f,.005)
        w=soft([(.905,1.632),(.878,2.150),(.845,2.300),(.775,2.352),(-.075,2.374),(-.128,2.330),(-.110,1.885),(-.030,1.800)],.05); c.pocket(w,f,.020,'trim'); c.rim(w,inset(w,.016),f,'trim',.003,-.006); c.patch(inset(w,.014),f,'glass',-.0135,.05)
        w=soft([(.912,1.332),(.905,1.012),(.860,1.004),(.520,1.044),(.385,1.110),(.300,1.225),(.200,1.425),(.250,1.450)],.03); c.pocket(w,f,.016,'trim'); c.rim(w,inset(w,.012),f,'trim',.001,-.005); c.patch(inset(w,.010),f,'glass',-.0115,.05)
        h=rp([(-.050,1.350),(.075,1.342),(.075,1.425),(-.050,1.433)],.03); c.pocket(h,f,.030,'paint'); c.tube([c.at(x,z,f,-.018) for x,z in((.095,1.381),(.06,1.384),(-.10,1.396),(-.150,1.400))],[.013,.014,.014,.012],'trim',10); q=c.at(-.165,1.300,f); lk=lathe('lock',[(0,.003),(.011,.003),(.013,0)],mt('steel'),16,R); lk.location=q; lk.rotation_euler=(0,0,0 if sg>0 else math.pi)
        q=rp([(.775,.835),(.945,.835),(.945,.905),(.775,.905)],.012); y_=sg*(side_y(.87)+.012); s((.860,y_-sg*.004,.870),(.165,.030,.070),'trim',.008); s((.845,y_+sg*.010,.870),(.110,.022,.046),'amber',.007)
        c.line([(1.02,.572),(.545,.563)],f,.012); q=[(1.02,.552),(.566,.545),(.582,.468),(1.02,.474)]; c.patch(rp(q,.006),f,'trim',.002); c.patch(rp([(.90,.536),(.70,.533),(.70,.492),(.90,.494)],.006),f,'amber',.006); c.rim(rp([(.90,.536),(.70,.533),(.70,.492),(.90,.494)],.006),rp([(.908,.543),(.692,.540),(.692,.485),(.908,.487)],.006),f,'dark',.006,.002)
        c.line([(1.025,.76),(1.028,.55),(1.020,.31)],f,.005)
        # rubber lip round the wheel opening, and the guard behind the wheel
        a=[np.array(p) for p in arch[3:12]]; a[-1]=np.array((-.500,.966)); a=spline(np.array([dense(a,.05,False)]),np.full((1,len(dense(a,.05,False))),.5),fix=[0,-1])[0]; V_=[]; t=np.gradient(a,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; nn=np.stack([-t[:,1],t[:,0]],1); nn*=np.sign((nn@np.array([0,1.])+.6))[:,None]; nn=np.where((nn[:,1:]<-.05),-nn,nn); nn[:,0]=np.abs(nn[:,0]); y_=side_y(.9)
        for p,n_ in zip(a,nn):
            for k,y in((-.004,-.16),(-.006,.026),(.004,.036),(.030,.034),(.058,.020),(.064,-.010)): q=p+n_*k; V_.append((q[0],sg*(y_+y),q[1]))
        recalc(mesh('flare',V_,[tuple(f_) for f_ in grid_faces(len(a),6).tolist()],mt('lower'),45,R)); recalc(mesh('inner',[(p[0],sg*y,p[1]-.006) for p in a for y in(y_-.10,.55)],[tuple(f_) for f_ in grid_faces(len(a),2).tolist()],mt('dark'),None,R))
        s((-.545,sg*.930,.600),(.035,.300,.740),'lower',.012,(0,.05,0)); s((-.500,sg*.930,.955),(.16,.300,.03),'lower',.010); s((-.566,sg*.930,.300),(.012,.285,.22),'rubber',.003,(0,.04,0))
        # step and its tread below the door
        # mirrors on their tubular arms
        a0=np.array((.905,sg*1.010,2.345)); a1=np.array((1.185,sg*1.215,2.385)); a2=np.array((1.200,sg*1.225,1.640)); a3=np.array((1.040,sg*.985,1.500)); Q=fillet([a0,a1,a2,a3],[0,.09,.09,0],7); c.tube(Q,.0115,'trim',10); [s(p_,(.06,.03,.07),'trim',.010) for p_ in(a0,a3)]
        for z,h_,w_,y in((2.165,.390,.205,1.225),(1.815,.200,.200,1.225)):
            b_=box('mir',(1.196,sg*y,z),(.105,w_,h_),mt('trim'),.035,(0,0,sg*.10),R,5); g=mesh('mg',[(0,-w_/2+.018,-h_/2+.018),(0,w_/2-.018,-h_/2+.018),(0,w_/2-.018,h_/2-.018),(0,-w_/2+.018,h_/2-.018)],[(0,3,2,1)],mt('lens'),None,R); g.location=(1.196-.0545*math.cos(.1),sg*y-sg*.0545*math.sin(.1),z); g.rotation_euler=(0,0,sg*.10)
    if True:   # the round mirror that shows the kerb in front, on the far-kerb side only (left-hand traffic)
        c.tube([(1.190,1.200,2.360),(1.290,1.110,2.330),(1.330,1.020,2.300)],.009,'trim',8); o=lathe('km',[(0,.050),(.06,.046),(.10,.030),(.118,.004),(.116,-.004),(.108,-.006)],mt('trim'),32,R,smooth=60); o.location=(1.340,.990,2.200); o.rotation_euler=(.5,0,-math.pi/2+.4); o2=lathe('kmg',[(0,-.022),(.06,-.016),(.108,-.004)],mt('lens'),32,R,smooth=70); o2.location=o.location; o2.rotation_euler=o.rotation_euler
    # air deflector: a hollow shell rising from the roof to the top of the box
    top=lambda x: c.sk.hit((x,0,4.),(0,0,-1))[0][2]; XS=np.linspace(.70,-.470,20); rows=[]
    for x in XS:
        u=(.70-x)/1.17; h=.030+.560*sm(-.05,1.02,u)**.9*1.0; w=.62+.30*u**.45 if u>0 else .62; r=min(.17,h*.75); zb=top(x)-.03; T=[(-w,zb),(-w,zb+h-r+.03)]+[(-w+r-r*math.cos(t),zb+.03+h-r+r*math.sin(t)) for t in np.linspace(.2,math.pi/2,7)]; T=T+[(y,T[-1][1]+.018*(1-(y/(w-r))**2)) for y in np.linspace(-(w-r),w-r,13)[1:-1]]+[(-y,z) for y,z in T[::-1]]; rows.append([(x,y,z) for y,z in T])
    k=len(rows[0]); o=recalc(mesh('spoiler',np.array(rows).reshape(-1,3),[tuple(f) for f in grid_faces(20,k).tolist()]+[tuple(range(k))[::-1]],mt('paint'),40,R)); q=o.modifiers.new('s','SOLIDIFY'); q.thickness=.012; q.offset=-1
    # roof marker lamps and aerial
    c.tube([(.80,.86,2.50),(.70,.93,2.90),(.60,.98,3.18)],[.004,.003,.002],'trim',6)
    # ---- frame
    xr=-WB
    for sg in(1,-1):
        s((-2.85,sg*.40,.745),(6.95,.075,.230),'trim',.010); s((-2.85,sg*.455,.850),(6.95,.10,.02),'trim',0); s((-2.85,sg*.455,.640),(6.95,.10,.02),'trim',0)
    for x in(-.75,-1.7,-2.6,-3.4,-5.0,-5.9): s((x,0,.745),(.09,.76,.16),'trim',.01)
    for x in np.arange(XB0+.18,XB1-.1,.41): s((x,0,.858-.022),(.055,2*BW-.10,.046),'frame',.006)
    s((.15,0,.72),(1.15,.78,.40),'dark',.06); s((-.35,0,.62),(.9,.50,.34),'trim',.08); c.tube([(-.75,0,.60),(-2.5,0,.58),(xr+.18,0,.48)],.045,'trim',14)
    lathe_=lambda pr,loc,rot,m,n=28: (lambda o:(setattr(o,'location',loc),setattr(o,'rotation_euler',rot),o)[2])(lathe('l',pr,mt(m),n,R,smooth=45))
    lathe_([(0,.17),(.10,.15),(.17,.07),(.18,0),(.17,-.07),(.10,-.15),(0,-.17)],(xr,0,.41),(0,0,0),'trim',32); c.tube([(xr,-.95,WT),(xr,0,WT),(xr,.95,WT)],[.075,.10,.075],'trim',16); c.tube([(0,-.90,.36),(0,-.72,.31),(0,.72,.31),(0,.90,.36)],.045,'trim',10)
    for sg in(1,-1):
        for i in range(4): L=.72-i*.12; c.tube([(xr-L,sg*.47,.555+.02*i-.0*L),(xr,sg*.47,.500+.016*i),(xr+L,sg*.47,.555+.02*i)],.011,'trim',6)
        for i in range(3): L=.62-i*.13; c.tube([(-L,sg*.42,.455-.010*i),(0,sg*.42,.400-.008*i),(L,sg*.42,.455-.010*i)],.011,'trim',6)
    # fuel tank and battery on the left, air tanks and silencer on the right
    o=box('tank',(-1.72,.80,.545),(.92,.52,.46),mt('steel'),.09,None,R,6); [box('strap',(-1.72+e*.27,.80,.545),(.045,.535,.475),mt('trim'),.095,None,R,6) for e in(1,-1)]; lathe_([(0,.05),(.045,.05),(.05,.04),(.05,0)],(-1.45,1.055,.62),(0,0,0),'trim',20)
    box('batt',(-2.62,.82,.60),(.56,.42,.36),mt('trim'),.015,None,R); s((-2.62,1.034,.60),(.50,.012,.30),'lower',.01)
    for y,z in((-.72,.66),(-.98,.66)): lathe_([(0,.46),(.07,.45),(.115,.40),(.120,.36),(.120,-.36),(.115,-.40),(.07,-.45),(0,-.46)],(-1.55,y,z),(0,0,-math.pi/2),'trim',28)
    lathe_([(0,.44),(.10,.44),(.155,.42),(.165,.38),(.165,-.38),(.155,-.42),(.10,-.44),(0,-.44)],(-2.72,-.80,.56),(0,0,-math.pi/2),'frame',32); c.tube([(-3.12,-.80,.56),(-3.30,-.86,.52),(-3.40,-1.02,.46)],.045,'steel',14)
    # spare wheel under the tail
    sp=link(bpy.data.objects.new('spare',None),R); sp.location=(-5.60,0,.58); sp.rotation_euler=(-math.pi/2,0,0); lathe('tire',[(.226,-.20),(.29,-.235),(.385,-.225),(WT,-.19),(WT,-.035),(.385,0),(.29,.01),(.226,-.02)],mt('rubber'),40,sp,smooth=40); lathe('disc',[(.226,-.02),(.205,-.05),(.18,-.10),(.10,-.12),(0,-.12)],mt('frame'),36,sp,smooth=40)
    # side guards: tubes on hangers, with markers; rear wings, flaps
    for sg in(1,-1):
        y=sg*(BW-.055)
        for (a,b),zs in(((-.66,-3.55),(.655,.500,.350)),((-4.86,-6.02),(.655,.500))):
            for z in zs: c.tube(fillet([(a,y-sg*.07,z),(a-.05,y,z),(b+.05,y,z),(b,y-sg*.07,z)],[0,.04,.04,0],4),.0165,'frame',10)
            for x in np.linspace(a-.28,b+.28,4 if a>-1 else 2): s((x,y-sg*.028,(.845+zs[-1]-.03)/2),(.045,.022,.845-zs[-1]+.03),'frame',.004); s((x,y-sg*.10,.845),(.06,.16,.03),'frame',.004)
        for x in(-1.20,-3.05,-5.45): q=lathe_([(0,.020),(.020,.018),(.030,.008),(.032,0)],(x,sg*(BW-.035),.792),(0,0,0 if sg>0 else math.pi),'amber',20); s((x,sg*(BW-.052),.80),(.085,.03,.085),'trim',.01)
        A=np.linspace(math.radians(12),math.radians(168),20); r=.475; V_=[(xr+r*math.cos(t),sg*yy,WT+r*math.sin(t)*.86+.0) for t in A for yy in(.66,1.165)]; o=mesh('wing',V_,[tuple(f) for f in grid_faces(20,2).tolist()],mt('lower'),60,R); q=o.modifiers.new('s','SOLIDIFY'); q.thickness=.010; s((xr-.53,sg*.915,.36),(.012,.50,.42),'rubber',.003); s((xr-.53,sg*.915,.60),(.03,.50,.05),'frame',.004)
        s((xr,sg*1.02,.835),(.95,.05,.05),'frame',.004)
    # ---- box: riveted aluminium sheets in an extruded frame
    XL=XB1-XB0; zr=.105; pan=lambda P0,U,V_,nu,nv,n_,seed: None
    def sheet(o0,U,Vv,n_,seed,bul=.0028):
        """One panel, pulled in a little at its rivets and standing proud between them, never perfectly flat."""
        rg=np.random.default_rng(seed); o0,U,Vv,n_=[np.array(q,float) for q in(o0,U,Vv,n_)]; nu,nv=5,9; u,v=np.meshgrid(np.linspace(0,1,nu),np.linspace(0,1,nv),indexing='ij'); c0=rg.uniform(-.5,1.,3); f=lambda u,v: bul*(np.sin(np.pi*u)*(c0[0]*np.sin(np.pi*v)+.6*c0[1]*np.sin(2*np.pi*v+seed)+.5*c0[2]*np.sin(3*np.pi*v)))
        h=f(u,v); e=1e-3; hu=(f(u+e,v)-h)/e/np.linalg.norm(U); hv=(f(u,v+e)-h)/e/np.linalg.norm(Vv); W_=o0+u[...,None]*U+v[...,None]*Vv+h[...,None]*n_; N_=n_-hu[...,None]*U/np.linalg.norm(U)-hv[...,None]*Vv/np.linalg.norm(Vv); N_/=np.linalg.norm(N_,axis=-1)[...,None]; F_=grid_faces(nu,nv)
        o=mesh('panel',W_.reshape(-1,3),F_ if np.dot(np.cross(Vv,U),n_)>0 else F_[:,::-1],mt('panel'),None,R); o.data.shade_smooth(); o.data.normals_split_custom_set_from_vertices(N_.reshape(-1,3).tolist())
    def rivets(L,n_,r=.0062):
        n_=np.array(n_,float); a=np.array([0,0,1.]) if abs(n_[2])<.5 else np.array([1.,0,0]); b=np.cross(n_,a); V_=[];F_=[]
        for p in L:
            k=len(V_); p=np.array(p,float); V_+=[p+n_*.0042]+[p+(a*math.cos(t)+b*math.sin(t))*r*.7+n_*.0032 for t in np.arange(6)*math.pi/3]+[p+(a*math.cos(t)+b*math.sin(t))*r for t in np.arange(6)*math.pi/3]; F_+=[(k,k+1+i,k+1+(i+1)%6) for i in range(6)]+[(k+1+i,k+7+i,k+7+(i+1)%6) for i in range(6)]+[(k+1+i,k+7+(i+1)%6,k+1+(i+1)%6) for i in range(6)]
        return recalc(mesh('rivet',V_,F_,mt('frame'),70,R))
    np_=9; pw=(XL-.10)/np_; z0,z1=BZ0+.095,BZ1-.075
    for sg in(1,-1):
        y=sg*(BW-.012)
        for i in range(np_): x=XB1-.05-i*pw; sheet((x,y,z0),(-pw,0,0),(0,0,z1-z0),(0,sg,0),i+(0 if sg>0 else 40))
        for i in range(1,np_): x=XB1-.05-i*pw; s((x,y+sg*.0010,(z0+z1)/2),(.030,.004,z1-z0),'panel',.0014); rivets([(x,y+sg*.003,z) for z in np.arange(z0+.05,z1,.075)],(0,sg,0))
        # rails and posts
        s(((XB0+XB1)/2,sg*(BW-.020),BZ0+.048),(XL,.040,.096),'frame',.007); s(((XB0+XB1)/2,sg*(BW-.004),BZ0+.012),(XL,.012,.020),'frame',.003); rivets([(x,sg*(BW),BZ0+.070) for x in np.arange(XB0+.10,XB1-.05,.11)],(0,sg,0))
        box('rail',((XB0+XB1)/2,sg*(BW-.030),BZ1-.038),(XL,.060,.076),mt('frame'),.022,None,R,4); rivets([(x,sg*(BW),BZ1-.060) for x in np.arange(XB0+.10,XB1-.05,.11)],(0,sg,0))
        box('post',(XB1-.040,sg*(BW-.040),(BZ0+BZ1)/2),(.080,.080,BZ1-BZ0),mt('frame'),.030,None,R,5); box('postr',(XB0+.030,sg*(BW-.030),(BZ0+BZ1)/2),(.060,.062,BZ1-BZ0),mt('frame'),.006,None,R); rivets([(XB1-.079,sg*(BW),z) for z in np.arange(BZ0+.14,BZ1-.1,.11)],(0,sg,0))
        s((XB1+.004,sg*.93,BZ1-.120),(.020,.20,.042),'amber',.006); s((XB1-.002,sg*.93,BZ1-.120),(.016,.215,.056),'trim',.006)
    for i in range(4): sheet((XB1-.006,-BW+.08+i*(2*BW-.16)/4,z0),(0,(2*BW-.16)/4,0),(0,0,z1-z0),(1,0,0),80+i)
    for i in range(1,4): y=-BW+.08+i*(2*BW-.16)/4; s((XB1-.005,y,(z0+z1)/2),(.004,.030,z1-z0),'panel',.0014); rivets([(XB1-.003,y,z) for z in np.arange(z0+.05,z1,.075)],(1,0,0))
    for z,h in((BZ0+.048,.096),(BZ1-.038,.076)): s((XB1-.018,0,z),(.036,2*BW-.10,h),'frame',.008)
    for i in range(6): x=XB1-.05-i*(XL-.1)/6; sheet((x,-BW+.05,BZ1-.012),(-(XL-.1)/6,0,0),(0,2*BW-.10,0),(0,0,1),120+i); s((x,0,BZ1-.010),(.035,2*BW-.12,.006),'panel',.002)
    mesh('floor',[(XB0+.01,-BW+.02,BZ0+.004),(XB1-.01,-BW+.02,BZ0+.004),(XB1-.01,BW-.02,BZ0+.004),(XB0+.01,BW-.02,BZ0+.004)],[(3,2,1,0)],mt('trim'),None,R)
    # rear: steel portal, two doors, hinges, lock bars with handles
    xb=XB0; s((xb+.030,0,BZ1-.045),(.062,2*BW-.06,.090),'frame',.006); s((xb+.030,0,BZ0+.050),(.070,2*BW-.06,.100),'frame',.006); dz0,dz1=BZ0+.106,BZ1-.096
    for sg in(1,-1):
        y0,y1=.006,BW-.066; ym=(y0+y1)/2; mesh('dg',[(xb+.018,sg*.0,dz0-.01),(xb+.018,sg*(BW-.05),dz0-.01),(xb+.018,sg*(BW-.05),dz1+.01),(xb+.018,sg*.0,dz1+.01)],[(0,1,2,3) if sg<0 else (3,2,1,0)],mt('dark'),None,R)
        sheet((xb-.004,sg*(y0+.03),dz0+.03),(0,sg*(y1-y0-.06),0),(0,0,dz1-dz0-.06),(-1,0,0),200+sg,.002)
        for yy in(y0+.016,y1-.016): box('df',(xb-.002,sg*yy,(dz0+dz1)/2),(.034,.034,dz1-dz0),mt('frame'),.005,None,R)
        for z in(dz0+.016,dz1-.016): box('df',(xb-.002,sg*ym,z),(.034,y1-y0,.034),mt('frame'),.005,None,R)
        rivets([(xb-.019,sg*yy,z) for yy in(y0+.016,y1-.016) for z in np.arange(dz0+.06,dz1,.12)],(-1,0,0)); s((xb-.006,sg*(y1+.004),(dz0+dz1)/2),(.012,.010,dz1-dz0),'rubber',.002)
        for z in np.linspace(dz0+.16,dz1-.16,4):   # strap hinges
            s((xb-.026,sg*(y1-.080),z),(.010,.20,.052),'steel',.006); c.tube([(xb-.030,sg*(y1+.012),z-.045),(xb-.030,sg*(y1+.012),z+.045)],.0115,'steel',12); s((xb-.018,sg*(y1+.040),z),(.022,.050,.075),'steel',.005); rivets([(xb-.031,sg*(y1-.05-k_*.055),z) for k_ in range(3)],(-1,0,0),.008)
        yb=.115; c.tube([(xb-.052,sg*yb,BZ0+.045),(xb-.052,sg*yb,BZ1-.040)],.0145,'steel',12)
        for z in(dz0+.10,dz0+.62,dz1-.62,dz1-.10): s((xb-.040,sg*yb,z),(.045,.068,.036),'steel',.006)
        for z in(BZ0+.050,BZ1-.045): s((xb-.040,sg*yb,z),(.060,.075,.058),'steel',.008); s((xb-.058,sg*(yb+.004),z),(.030,.034,.030),'trim',.004)
        zh=1.42; c.tube([(xb-.052,sg*yb,zh),(xb-.078,sg*(yb+.05),zh-.004),(xb-.080,sg*(yb+.34),zh-.012)],[.012,.012,.0125],'steel',10); s((xb-.038,sg*(yb+.30),zh-.010),(.046,.075,.085),'steel',.008); s((xb-.066,sg*(yb+.30),zh+.022),(.014,.050,.030),'trim',.004)
        s((xb-.010,sg*(BW-.21),BZ1-.045),(.028,.115,.034),'taildim',.006); s((xb-.018,sg*(BW-.21),BZ1-.045),(.020,.100,.024),'tail',.005)
    # tail bar: lamps in three chambers, plate, reflectors, buffers
    s((xb+.050,0,.700),(.10,2.24,.165),'trim',.012); s((xb+.10,0,.470),(.10,2.16,.110),'frame',.014); [s((xb+.13,sg*.46,.60),(.07,.07,.28),'trim',.008) for sg in(1,-1)]
    for sg in(1,-1):
        y0=sg*.835; box('lh',(xb-.006,y0,.700),(.052,.520,.150),mt('lower'),.014,None,R,3)
        for k_,(m_n,w_) in enumerate((('brake',.165),('amber',.150),('clear',.150))):
            y=sg*(1.085-[.090,.255,.412][k_]); q=box('cell',(xb-.034,y,.700),(.018,w_-.012,.118),mt({'brake':'taildim','clear':'bowl'}.get(m_n,m_n)),.012,None,R,4)
            if m_n=='brake': s((xb-.041,y,.700),(.014,w_-.040,.088),'tail',.010); s((xb-.046,y,.700),(.010,.062,.060),'brake',.010)
            elif m_n=='clear': s((xb-.040,y,.700),(.014,w_-.016,.112),'clear',.010)
            for j in range(5): s((xb-.050,y,.700-.044+j*.022),(.004,w_-.034,.004),{'brake':'taildim','clear':'clear'}.get(m_n,m_n),0)
        q=[(xb-.004,sg*(.985+dy),.560+dz) for dy,dz in((-.062,.036),(.062,.036),(0,-.066))]; recalc(mesh('refl',q+[(p[0]-.008,p[1],p[2]) for p in q],[(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)],mt('taildim'),None,R)); s((xb+.02,sg*.985,.575),(.05,.05,.12),'trim',.004); s((xb-.020,sg*(BW-.05),BZ0-.02),(.07,.10,.11),'rubber',.014)
    def plate(x,z,sgx,txt='80-24'):
        W_,H_=.330,.165; o=box('plate',(x,0,z),(.006,W_,H_),mt('plate'),.0,None,R); 
        cu=bpy.data.curves.new('ink','FONT'); cu.body=txt; cu.size=.105; cu.align_x='CENTER'; cu.align_y='CENTER'; cu.extrude=.0006; cu.resolution_u=2; t=link(bpy.data.objects.new('ink',cu)); bpy.context.view_layer.update(); me=bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(t); me.materials.clear(); me.materials.append(mt('plateink')); o=link(bpy.data.objects.new('ink',me),R); o.rotation_euler=(math.pi/2,0,sgx*math.pi/2); o.location=(x+sgx*.0036,0,z-.018)
        for dy,w_ in((-.055,.030),(-.018,.026),(.022,.012),(.044,.012),(.066,.012)): s((x+sgx*.0036,dy*(-sgx),z+.058),(.001,w_,.022),'plateink',0)
    s((1.318,0,.480),(.020,.350,.185),'trim',.006); plate(1.330,.480,1); s((xb-.006,-.20+.20,.690),(.020,.350,.185),'trim',.006); plate(xb-.019,.690,-1); s((xb-.030,0,.800),(.05,.16,.028),'trim',.008)
    finish(c,.36)
    for x,y,rear in((0,FT,False),(-WB,RT,True)):
        for sg in(1,-1): wh=link(bpy.data.objects.new('wheel',None),R); wh.location=(x,sg*y,WT); wh.rotation_euler=(0,.35,(0 if sg>0 else math.pi)+(steer if not rear else 0)); truck_wheel(c,wh,rear)
    return c
if __name__=='__main__':
    if AV[0]=='export':
        import pickle; src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'assets.py')).read(); exec(src[:src.index('# ---------------- models')]); COL.update(paint='#ffffff'); cars.COL['paint']='#ffffff'
        CARMAP.update(panel=('#c3c8cc',.24,.92,0,FIT),frame=('#a9aeb2',.38,.85,0,FIT),white=('#d9d8d2',.5,0,0,FIT)); dump=lambda f: pickle.dump([(n,v,t,[float(x) for x in lo],[float(x) for x in hi]) for n,v,t,lo,hi in PACK],open(f'{AV[1]}/{f}.part','wb'))
        amb=ambient
        def ambient(p,n,*a,**k):   # the box is a big flat thing seen from far: corner shadows baked per vertex would streak across its sheets
            A=amb(p,n,*a,**k); q=(p[:,0]<OFF+XB1+.02)&(p[:,2]>BZ0-.005); A[q]=1; return A
        for far in(False,True):
            reset(); PACK.clear(); c=build_truck(); R=c.root; R.location=(OFF,0,0); bpy.context.view_layer.update(); ws=[o for o in R.children if o.name.startswith('wheel')]; allw=set(sum([kids(w) for w in ws],[])); gl=list(c.gl); body=[o for o in kids(R) if o not in allw and o not in ws and o not in gl]
            if far: put('truck',body+[o for w in ws for o in kids(w)],None,ao=8,dist=.8); dump('x_truck'); continue
            put('truck',body,None,ao=14,dist=.8); put('truck_g',gl,None)
            for w,n in((ws[0],'twheel_f'),(ws[2],'twheel_r')): w.rotation_euler=(0,0,0); bpy.context.view_layer.update(); put(n,kids(w),w,ao=10,dist=.15,ground=False)
            dump('truck')
    else:
        exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'setup.py')).read()); reset(); COL['paint']=cars.COL['paint']=os.environ.get('COLR','#e6e2d3'); c=build_truck(); mesh('fl',[(-60,-60,0),(60,-60,0),(60,60,0),(-60,60,0)],[(0,1,2,3)],mat('f','#54565c',.55)); world_flat((.50,.58,.75),.7)
        for loc,e,cc,sz in(((-3,9,8),1900,(1,.90,.80),7),((9,-6,6),1500,(.75,.82,1),7),((-12,-3,4),900,(1,1,1),5),((8,5,4),1100,(1,1,1),5)): area(loc,(-2,0,1.2),e,cc,sz)
        VW=dict(fq=((7.6,6.6,1.9),(-1.5,0,1.45),38),rq=((-13.2,7.2,2.2),(-3.2,0,1.5),38),side=((-2.6,17,1.7),(-2.6,0,1.6),34),front=((6.4,1.2,1.5),(0,0,1.35),32),back=((-11.6,-1.0,1.7),(-6,0,1.6),34),tail=((-9.0,1.8,1.4),(-6.3,.2,1.2),34),nose=((4.4,2.6,1.4),(.9,.25,1.05),34),low=((-1.2,5.2,1.0),(-1.6,0,.75),30))
        if os.environ.get('NOCLEAR'): [bpy.data.objects.remove(o) for o in list(c.gl)]
        for v in os.environ.get('V','fq,rq').split(','):
            if v=='photo':
                camera((0,0,0),(1,0,0)); cm=bpy.context.scene.camera; M=np.eye(4); M[:3,0]=CR[0]; M[:3,1]=-CR[1]; M[:3,2]=-CR[2]; M[:3,3]=CC; cm.matrix_world=Matrix(M.tolist()); cm.data.sensor_width=36; cm.data.lens=_q['f']/1280*36; render(f'{AV[1]}_{v}.png',1280,960,int(os.environ.get('SPP',24))); continue
            camera(*VW[v]); render(f'{AV[1]}_{v}.png',int(os.environ.get('W',1200)),int(os.environ.get('H',760)),int(os.environ.get('SPP',24)))
