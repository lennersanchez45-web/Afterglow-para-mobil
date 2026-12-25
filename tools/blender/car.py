"""Hero car: an original 80s-style wide-body coupe. Returns an Empty rooted on the ground at the centre."""
from kit import *

def build(paint='#e9e6de', lower='#121214', rim='#c9a35a', stripe=None, flat=False, steer=0.0, lights=1.0, tail_col='#ff1a0c'):
    root=link(bpy.data.objects.new('Car',None))
    rg=.85 if flat else .26
    PA=mat('paint',paint,rg,.0,coat=0 if flat else 1.); LO=mat('lower',lower,.8 if flat else .42)
    GL=mat('glass','#0a0d10',.6 if flat else .03,coat=0 if flat else 1); TR=mat('trim','#0b0b0c',.6); RU=mat('rubber','#0d0d0e',.86)
    RM=mat('rim',rim,.7 if flat else .22,0 if flat else 1); ST=mat('steel','#8f9296',.35,1); DK=mat('dark','#030303',.9)
    TL=mat('tail',tail_col,.25,emit=tail_col,es=9*lights); TD=mat('taildim','#5a0a08',.15,coat=1,emit=tail_col,es=.8*lights)
    HL=mat('head','#fff1d0',.2,emit='#ffe2b0',es=30*lights); AM=mat('amber','#d9660a',.2,emit='#ff7a10',es=1.2*lights); PL=mat('plate','#d8d8d2',.5)
    fx,rx,wr=1.30,-1.24,.318
    # lower body: loft along x
    xs=np.unique(np.concatenate([np.linspace(-2.12,2.12,97),[-2.12,2.12]]))
    W =[(-2.12,.76),(-1.9,.815),(-1.24,.835),(0,.825),(1.3,.825),(1.85,.795),(2.12,.73)]
    ZT=[(-2.12,.925),(-2.0,.945),(-1.5,.935),(-1.2,.915),(.8,.89),(1.5,.80),(2.0,.70),(2.12,.665)]
    ZB=[(-2.12,.33),(-1.8,.24),(-1.2,.17),(1.5,.16),(1.9,.18),(2.12,.21)]
    rows=[]
    for x in xs:
        w,zt,zb=interp(W,x),interp(ZT,x),interp(ZB,x); zs=zt-.035; zc=zb+(zs-zb)*.66
        p=[(0,zb),(w-.09,zb),(w-.03,zb+.12),(w,zc-.03),(w-.012,zc+.03),(w-.075,zs),(w-.22,zt),(0,zt+.022)]
        r=[0,.03,.04,.012,.012,.05,.06,0]; rows.append([(x,a,b) for a,b in fillet(p,r)])
    R=np.array(rows); n,k,_=R.shape
    full=np.concatenate([R,(R*[1,-1,1])[:,-2:0:-1]],1); K=full.shape[1]
    F=[tuple(f) for f in grid_faces(n,K,True)]+[tuple(range(K)),tuple(range((n-1)*K,n*K))]
    body=recalc(mesh('body',full.reshape(-1,3),F,[PA,LO],30,root))
    for p in body.data.polygons:
        if p.center.z<.40 and abs(p.normal.x)<.9: p.material_index=1
    for cx in(fx,rx):
        c=lathe('arch',[(0,-1),(.372,-1),(.372,1),(0,1)],DK,56,root); c.location=(cx,0,wr+.012); cut(body,c)
    def groove(c,s,rot=None): g=box('g',c,s,DK,parent=root,rot=rot); cut(body,g)
    for s in(1,-1):   # panel gaps
        groove((.70,s*.84,.60),(.008,.10,.62)); groove((-.52,s*.84,.60),(.008,.10,.62)); groove((.09,s*.84,.31),(1.22,.07,.008))
        groove((1.45,s*.64,.80),(1.30,.007,.2),(0,.13,0)); groove((-1.62,s*.62,.93),(.82,.007,.06))
        groove((2.0,s*.8,.50),(.007,.2,.4)); groove((-1.83,s*.8,.60),(.007,.2,.75))
    groove((-2.03,0,.94),(.007,1.24,.05)); groove((.84,0,.89),(.007,1.28,.06))
    # greenhouse: rings by height
    rings=[]
    for t in np.linspace(0,1,14):
        z=.885+.335*t; e=t**1.05; xf=.86-.66*e; xr=-1.42+.68*e-.05*math.sin(math.pi*t); w=.735-.155*t-.02*t*t
        if t>.86: q=(t-.86)/.14; xf-=.05*q*q; xr+=.05*q*q; w-=.035*q*q; z-=.008*q
        c=.07; rings.append([(x,y,z) for x,y in fillet([(xr,0),(xr,w-.0),(xf,w),(xf,0)],[0,c,c,0],5)])
    G=np.array(rings); full=np.concatenate([G,(G*[1,-1,1])[:,-2:0:-1]],1); K=full.shape[1]
    cab=recalc(mesh('cabin',full.reshape(-1,3),[tuple(f) for f in grid_faces(14,K,True)]+[tuple(range(13*K,14*K))],PA,38,root))
    def lerp(a,b,t): return a+(b-a)*t
    def side(t): return .735-.155*t-.02*t*t
    def zz(t): return .885+.335*t
    def xf(t): return .86-.66*t**1.05
    def xr(t): return -1.42+.68*t**1.05-.05*math.sin(math.pi*t)
    def pane(name,fn,m,nu=10,nv=8):
        v=np.array([[fn(i/nu,j/nv) for j in range(nv+1)] for i in range(nu+1)]).reshape(-1,3)
        return mesh(name,v,grid_faces(nu+1,nv+1),m,60,root)
    def ws(o,i): # windscreen / backlight, o = offset, i = inset
        a=lambda u,v:(lambda t:(xf(t)+o,lerp(-1,1,u)*(side(t)-.075-i),zz(t)+o*.5))(lerp(.07+i*.6,.86-i*.8,v)); return a
    def bl(o,i): return lambda u,v:(lambda t:(xr(t)-o,lerp(-1,1,u)*(side(t)-.085-i),zz(t)+o*.5))(lerp(.12+i*.6,.86-i*.8,v))
    pane('wsT',ws(.004,0),TR); pane('ws',ws(.009,.018),GL); pane('blT',bl(.004,0),TR); pane('bl',bl(.009,.018),GL)
    for s in(1,-1):
        for nm,o,i,m in(('swT',.004,0,TR),('sw',.009,.014,GL)):
            for a0,a1 in((.055,.60),(.625,.94)):
                pane(nm,lambda u,v:(lambda t:(lerp(xf(t)-.05,xr(t)+.05,lerp(a0+i*.7,a1-i*.7,u)),s*(side(t)+o),zz(t)))(lerp(.13+i*2,.83-i*2,v)),m)
        # mirror, handle, side marker, skirt
        box('mir',(.63,s*.86,.955),(.10,.17,.105),PA,.025,(0,0,s*-.15),root,3); box('mirg',(.576,s*.862,.955),(.01,.145,.08),GL,.004,(0,0,s*-.15),root); box('mirs',(.62,s*.76,.915),(.05,.12,.03),TR,.008,None,root)
        box('hnd',(-.36,s*.829,.665),(.16,.02,.035),TR,.006,None,root); box('mk',(1.78,s*.80,.52),(.12,.02,.04),AM,.006,None,root)
        box('skirt',(.03,s*.845,.185),(1.72,.09,.07),LO,.018,None,root); box('skl',(.03,s*.885,.155),(1.72,.05,.012),TR,.004,None,root)
        # flares with bolts
        for cx,out in((fx,.925),(rx,.95)):
            A=np.linspace(math.radians(-14),math.radians(194),40); prof=[(.374,.77),(.374,out-.012),(.386,out),(.415,out),(.455,out-.05),(.49,.80),(.49,.77)]
            V=np.array([[(cx+r*math.cos(a),s*y,wr+.012+r*math.sin(a)*(1 if math.sin(a)>0 else .8)) for r,y in prof] for a in A])
            q=len(prof); fl=mesh('flare',V.reshape(-1,3),[tuple(f) for f in grid_faces(40,q)]+[tuple(range(q)),tuple(range(39*q,40*q))],PA,32,root); recalc(fl)
            for a in np.linspace(.25,math.pi-.25,7):
                b=lathe('bolt',[(0,.012),(.009,.010),(.011,0)],ST,8,root); b.location=(cx+.472*math.cos(a),s*(out-.075),wr+.012+.472*math.sin(a)); b.rotation_euler=(0,0,0 if s>0 else math.pi)
    # louvres on the rear glass
    for i in range(6):
        t=.2+.115*i; box('louv',(xr(t)-.035,0,zz(t)+.025),(.12,2*(side(t)-.13),.010),TR,.003,(0,-.12,0),root)
    # rear: light panel, lamps, plate, bumper, diffuser, exhausts
    X=-2.122
    box('tp',(X,0,.735),(.03,1.38,.19),TR,.02,None,root)
    for s in(1,-1):
        for y0,m in((.56,TL),(.375,TL)):
            o=lathe('ring',[(.072,0),(.072,.02),(.050,.024),(.046,.012),(0,.012)],[m,TD],36,root,[0,0,0,1]); o.location=(X-.014,s*y0,.735); o.rotation_euler=(0,0,math.pi/2)
        box('rev',(X-.016,s*.255,.735),(.012,.07,.10),PL,.008,None,root)
        ex=lathe('exh',[(.05,-.12),(.052,.05),(.046,.052),(.044,-.12)],ST,28,root); ex.location=(-2.12,s*.44,.265); ex.rotation_euler=(.0,0,math.pi/2)
    box('bar',(X-.017,0,.735),(.01,.40,.022),TL,.004,None,root)
    box('bmp',(-2.10,0,.515),(.17,1.60,.20),PA,.045,None,root,4); box('bms',(-2.188,0,.53),(.012,1.52,.045),TR,.004,None,root)
    box('pl',(-2.192,0,.50),(.012,.34,.12),PL,.006,None,root); box('low',(-2.05,0,.34),(.20,1.50,.16),LO,.03,None,root)
    for y in np.linspace(-.5,.5,7): box('fin',(-2.08,y,.245),(.30,.012,.12),TR,.003,None,root)
    box('hook',(-2.20,-.56,.43),(.05,.02,.09),TL if False else AM,.008,None,root)
    # rear wing
    prism('wing',[(-2.26,1.205),(-2.20,1.165),(-2.02,1.150),(-1.93,1.163),(-1.93,1.175),(-2.06,1.180),(-2.20,1.195)],'y',(-.80,.80),PA if not flat else LO,.004,root)
    for s in(1,-1):
        prism('ep',[(-2.29,1.24),(-2.29,1.09),(-1.90,1.10),(-1.90,1.20)],'y',(s*.80,s*.812),TR,.002,root)
        prism('st',[(-2.10,1.16),(-1.98,1.16),(-1.84,.93),(-1.98,.93)],'y',(s*.42,s*.432),TR,.002,root)
    prism('duck',[(-2.16,.985),(-1.92,.94),(-2.12,.92)],'y',(-.72,.72),PA,.008,root)
    # front: grille, lamps, splitter, bonnet vents
    box('gr',(2.115,0,.565),(.02,1.32,.13),TR,.02,None,root); box('fb',(2.09,0,.40),(.16,1.54,.17),PA,.045,None,root,4); box('int',(2.165,0,.37),(.02,.95,.10),DK,.02,None,root)
    box('spl',(2.06,0,.19),(.34,1.66,.02),TR,.005,None,root); box('lip',(2.06,0,.26),(.20,1.52,.12),LO,.03,None,root)
    for s in(1,-1):
        box('pop',(1.80,s*.56,.80),(.24,.30,.14),PA,.02,(0,.04,0),root); box('hl',(1.923,s*.56,.80),(.012,.25,.10),HL,.01,(0,.04,0),root)
        box('ind',(2.128,s*.60,.565),(.012,.16,.07),AM,.008,None,root); box('fog',(2.172,s*.58,.38),(.012,.14,.07),HL,.01,None,root)
        for i in range(3): box('vent',(1.02+i*.07,s*.30,.872-i*.012),(.035,.28,.012),TR,.004,(0,.25,0),root)
        box('wip',(.80,s*.28,.905),(.02,.46,.012),TR,.003,(0,0,s*.0+.12),root)
    a=lathe('ant',[(.004,0),(.002,.32)],TR,6,root); a.location=(-.68,.2,1.2); a.rotation_euler=(math.pi/2,-.4,0)
    if stripe:
        SM=mat('stripe',stripe,rg,coat=0 if flat else 1)
        for s in(1,-1): box('stp',(.09,s*.832,.585),(1.2,.004,.05),SM,0,None,root)
    # wheels
    for cx,o in((fx,.90),(rx,.925)):
        for s in(1,-1):
            wh=link(bpy.data.objects.new('wheel',None),root); wh.location=(cx,s*o,wr); wh.rotation_euler=(0,.35*cx,(0 if s>0 else math.pi)+(steer if cx>0 else 0))
            hw=.25
            lathe('tire',[(.225,-hw+.015),(.29,-hw),(wr-.006,-hw+.022),(wr,-hw+.05),(wr,-.17),(wr-.006,-.168),(wr-.006,-.162),(wr,-.16),(wr,-.09),(wr-.006,-.088),(wr-.006,-.082),(wr,-.08),(wr,-.05),(wr-.006,-.022),(.29,0),(.225,-.012)],RU,72,wh)
            lathe('rimo',[(.226,-.235),(.232,-.22),(.205,-.19),(.200,-.05),(.226,-.018),(.232,-.004),(.226,-.002),(.218,-.012),(.192,-.05),(.185,-.10),(.14,-.115)],ST if not flat else RM,72,wh)
            lathe('disc',[(.05,-.15),(.165,-.15),(.165,-.165),(.05,-.165)],ST,48,wh); lathe('hub',[(0,-.045),(.028,-.045),(.034,-.055),(.062,-.075),(.07,-.12)],RM,28,wh)
            lathe('back',[(0,-.18),(.2,-.18)],DK,32,wh)
            for i in range(8):
                a=i*math.pi/4
                for d in(-.13,.13):
                    c,sn=math.cos(a+d),math.sin(a+d); c0,s0=math.cos(a),math.sin(a)
                    p0=np.array([.05*c0,-.078,.05*s0]); p1=np.array([.196*c,-.062,.196*sn]); t=np.array([-sn,0,c])*.0095; y=np.array([0,.018,0])
                    v=[p0-t-y,p0+t-y,p0+t+y*.4,p0-t+y*.4,p1-t*1.25-y*1.8,p1+t*1.25-y*1.8,p1+t*1.25,p1-t*1.25]
                    bevel(recalc(mesh('spk',v,[(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],RM,parent=wh)),.003)
            for i in range(5):
                b=lathe('nut',[(0,-.058),(.009,-.058),(.009,-.08)],ST,6,wh); b.location=(.046*math.cos(i*1.2566+.3),0,.046*math.sin(i*1.2566+.3))
    return root

if __name__=='__main__':
    import sys
    reset(); build(steer=.3)
    sc=bpy.context.scene; exec(open(__file__.replace('car.py','setup.py')).read())
    mesh('fl',[(-30,-30,0),(30,-30,0),(30,30,0),(-30,30,0)],[(0,1,2,3)],mat('f','#55565a',.6))
    world_flat((.55,.65,.85),.5)
    for loc,e,c,sz in(((-4,5,5),700,(1,.8,.6),4),((3,-5,4),500,(.6,.75,1),5),((-6,-2,2),160,(1,1,1),3)): area(loc,(0,0,.6),e,c,sz)
    out=sys.argv[-1]
    for i,(l,t,f) in enumerate([((-5.2,2.9,1.5),(-.2,0,.6),50),((5.2,3.0,1.4),(.2,0,.55),50),((0.1,7.5,1.1),(0,0,.62),50)]):
        camera(l,t,f); render(f'{out}_{i}.png',960,540,48)
