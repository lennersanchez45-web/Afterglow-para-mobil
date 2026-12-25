"""Workshop furniture for the garage: garage.py <out.agp>. Real sizes; x points into the room (away from the wall), z up. The hall itself is built in the core."""
import sys, os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'assets.py')).read().split('# ---------------- models')[0])
reset()
AL=lambda:m_('g_alu','#b9bcc0',.34,.9); ST=lambda:m_('g_steel','#8a8e92',.38,.9); BK=lambda:m_('g_black','#121316',.55); RB=lambda:m_('g_rubber','#0d0d0e',.9); RD=lambda:m_('g_red','#a3120c',.24); GR=lambda:m_('g_graph','#26292e',.42,.4)
WD=lambda:m_('g_wood','#8a5a30',.5); WH=lambda:m_('g_white','#dedbd2',.45); YE=lambda:m_('g_yellow','#e0a010',.4); DK_=lambda:m_('g_dark','#050506',.9); BL=lambda:m_('g_blue','#123a78',.35)
LED=lambda:m_('g_led','#ffffff',.25,1,.62,LIT)
def lay(o,ax='x'): o.rotation_euler=(0,0,-math.pi/2) if ax=='x' else (math.pi/2,0,0); return o
def at(o,*p): o.location=p; return o
def cyl(n,r,a,b,m,k=20,bev=.004): return lathe(n,[(0,a),(r-bev,a),(r,a+bev),(r,b-bev),(r-bev,b),(0,b)],m,k)
def up(n,r,a,b,m,x,y,k=20,bev=.004): return at(lay(cyl(n,r,a,b,m,k,bev),'z'),x,y,0)

# --- ring light over a parking bay: 5.6 by 2.7 m aluminium channel with a glowing face below, hung on four wires. Origin in the middle of the glowing face.
def halo():
    o=[]; X,Y,w=2.8,1.35,.085
    for s in(1,-1):
        o+=[box('c',(0,s*Y,.045),(2*X+w,w,.075),BK(),.008),box('c',(s*X,0,.045),(w,2*Y-w,.075),BK(),.008)]
        o+=[box('l',(0,s*Y,.002),(2*X+w-.03,w-.03,.016),LED()),box('l',(s*X,0,.002),(w-.03,2*Y-w+.03,.016),LED())]
        for t in(1,-1): o.append(tobj('w',[(s*X*.72,t*Y,.08),(s*X*.72,t*Y,1.42)],[.004,.004],ST(),5)); o.append(box('p',(s*X*.72,t*Y,.10),(.05,.03,.04),ST(),.006,seg=1))
    put('g_halo',o,ao=0); fresh()
halo()
# --- roller cabinet with a top chest, seven drawers with long pulls, castors.
def chest():
    o=[box('b',(.26,0,.53),(.50,1.02,.80),RD(),.014),box('t',(.24,0,1.20),(.42,1.0,.50),RD(),.014),box('m',(.27,0,.945),(.54,1.06,.03),RB(),.006),box('base',(.26,0,.125),(.46,.98,.03),BK(),.004)]
    z=.17
    for h in(.23,.17,.13,.10,.08): o+=[box('d',(.513,0,z+h/2),(.018,.95,h-.014),RD(),.006),box('p',(.532,0,z+h-.024),(.026,.93,.016),AL(),.004)]; z+=h
    z=.985
    for h in(.14,.10,.08,.08):
        for s in(1,-1): o+=[box('d',(.452,s*.238,z+h/2),(.018,.458,h-.012),RD(),.005),box('p',(.468,s*.238,z+h-.022),(.022,.44,.014),AL(),.004)]
        z+=h
    for x in(.08,.44):
        for y in(-.42,.42): w=lay(cyl('w',.055,-.018,.018,RB(),16),'y'); at(w,x,y,.055); w.rotation_euler=(0,0,0); o+=[w,box('f',(x,y,.10),(.05,.05,.03),ST(),.004,seg=1)]
    o.append(tobj('h',[(.10,.53,.80),(.10,.58,.80),(.42,.58,.80),(.42,.53,.80)],[.012]*4,AL(),8))
    # things left on top
    o+=[box('r',(.20,-.18,1.475),(.20,.34,.04),BK(),.008),box('k',(.24,.28,1.50),(.12,.20,.09),BL(),.012),up('sp',.034,1.45,1.66,WH(),.14,.06,16),up('sc',.018,1.66,1.69,RD(),.14,.06,12),up('sp',.034,1.45,1.64,YE(),.25,.09,16),up('sc',.018,1.64,1.67,BK(),.25,.09,12)]
    put('g_chest',o,ao=12,dist=.5); fresh()
chest()
# --- steel workbench: thick oak top, drawers, vise, lamp bar, a wall panel with spanners, hammers and pliers in order of size.
def bench():
    o=[box('top',(.36,0,.90),(.74,2.40,.06),WD(),.008),box('fr',(.36,0,.85),(.66,2.32,.05),GR(),.006),box('sh',(.34,0,.22),(.60,2.24,.03),GR(),.005),box('dr',(.38,.78,.68),(.60,.62,.28),GR(),.008)]
    for x in(.06,.66):
        for y in(-1.12,1.12): o.append(box('lg',(x,y,.42),(.06,.06,.84),GR(),.006,seg=1))
    for k in(0,1): o+=[box('d',(.69,.78,.745-.135*k),(.016,.58,.12),RD(),.005),box('p',(.706,.78,.775-.135*k),(.020,.30,.014),AL(),.004)]
    # vise
    o+=[box('v',(.60,-.72,.955),(.20,.15,.05),BL(),.012),box('v',(.58,-.72,1.03),(.12,.11,.12),BL(),.016),box('j',(.62,-.72,1.085),(.035,.17,.06),ST(),.006),box('j',(.70,-.72,1.085),(.035,.17,.06),ST(),.006),box('v',(.745,-.72,1.03),(.09,.10,.11),BL(),.016)]
    o+=[at(lay(cyl('sr',.014,0,.24,ST(),12),'x'),.72,-.72,1.03),tobj('b',[(.94,-.82,1.03),(.94,-.62,1.03)],[.007,.007],ST(),8)]
    # panel
    o+=[box('pn',(.02,0,1.62),(.03,2.40,1.10),GR(),.006)]
    for i in range(9):
        y=-1.04+i*.115; L=.40-.026*i; r=.020-.0010*i; X=.045; z=2.02
        o+=[tobj('s',[(X,y,z),(X,y,z-L)],[r*.42,r*.42],AL(),6),at(lay(lathe('e',[(r*.55,-.006),(r*1.2,-.006),(r*1.2,.006),(r*.55,.006),(r*.55,-.006)],AL(),14),'x'),X,y,z),at(lay(lathe('e',[(r*.55,-.006),(r*1.2,-.006),(r*1.2,.006),(r*.55,.006),(r*.55,-.006)],AL(),14),'x'),X,y,z-L)]
    for i in range(6):
        y=.16+i*.10; o+=[tobj('h',[(.05,y,2.03),(.05,y,1.91)],[.015,.012],[RD,YE,BL][i%3](),10),tobj('b',[(.05,y,1.91),(.05,y,1.76-.02*i)],[.0045,.0045],ST(),6)]
    for i in range(3): y=.88+i*.13; o+=[tobj('h',[(.055,y,1.95),(.055,y,1.62+.03*i)],[.013,.016],WD(),10),box('hd',(.055,y,1.985),(.05+.0*i,.11-.012*i,.036),ST(),.006)]
    for i in range(7): o.append(at(lay(cyl('so',.030-.0028*i,0,.05,AL(),14),'x'),.036,-1.0+i*.085,1.44))
    o+=[box('sh',(.10,.55,1.36),(.18,1.10,.02),GR(),.004)]+[up('c',.036,1.37,1.37+h,m(),.10,.16+i*.115,16) for i,(h,m) in enumerate([(.20,WH),(.16,RD),(.22,BK),(.18,YE),(.20,BL),(.14,WH),(.20,GR),(.17,RD)])]
    o+=[box('lb',(.24,0,2.30),(.10,2.30,.05),BK(),.008),box('ll',(.24,0,2.272),(.07,2.24,.012),LED())]+[box('la',(.12,y,2.31),(.24,.03,.03),BK(),.004,seg=1) for y in(-.9,.9)]
    o+=[box('cr',(.32,-.55,.36),(.44,.60,.25),RD(),.012),up('dr',.13,.235,.62,BL(),.34,.05,24),box('bx',(.34,.62,.33),(.36,.46,.19),WD(),.006)]
    put('g_bench',o,ao=12,dist=.6); fresh()
bench()
# --- tyre: 255/35 R18 with rounded shoulders and four rain grooves; stacked and racked by the hall. Lies flat, origin at its centre.
def tyre():
    R,r,h=.325,.233,.124; pr=[(r,-h*.86),(r+.012,-h*.98),(r+.045,-h*1.04),(R-.034,-h*.98),(R-.010,-h*.84),(R,-h*.66)]
    for g in(-.42,-.14,.14,.42): pr+=[(R,h*(g-.055)),(R-.008,h*(g-.045)),(R-.008,h*(g+.045)),(R,h*(g+.055))]
    pr+=[(R,h*.66),(R-.010,h*.84),(R-.034,h*.98),(r+.045,h*1.04),(r+.012,h*.98),(r,h*.86),(r+.006,h*.5),(r+.03,0),(r+.006,-h*.5),(r,-h*.86)]
    put('g_tyre',[lay(lathe('t',pr,RB(),48),'z')],ao=8,dist=.2,ground=False); fresh()
tyre()
# --- rack: two levels of square tube against the wall for four tyres each, 2.6 m wide.
def rack():
    o=[]
    for y in(-1.28,0,1.28):
        for x in(.06,.56): o.append(box('p',(x,y,1.05),(.045,.045,2.10),GR(),.005,seg=1))
        for z in(.30,1.14,2.02): o.append(box('t',(.31,y,z),(.46,.035,.035),GR(),.004,seg=1))
    for z in(.32,1.16):
        for x in(.18,.44): o.append(tobj('r',[(x,-1.30,z),(x,1.30,z)],[.020,.020],ST(),10))
    o.append(box('s',(.31,0,2.05),(.54,2.62,.025),GR(),.004)); 
    for i,(y,w,h,m) in enumerate([(-.95,.42,.26,WD),(-.42,.36,.20,BK),(.18,.50,.30,WD),(.80,.34,.22,RD)]): o.append(box('b',(.30,y,2.063+h/2),(.36,w,h),m(),.01))
    put('g_rack',o,ao=10,dist=.6); fresh()
rack()
# --- low floor jack, long handle upright.
def jack():
    o=[]
    for s in(1,-1): o+=[box('f',(.0,s*.13,.085),(.62,.022,.09),RD(),.008),lay(cyl('w',.045,-.02,.02,ST(),16),'y')]; o[-1].rotation_euler=(0,0,0); o[-1].location=(.26,s*.16,.05); w=lay(cyl('w',.05,-.02,.02,ST(),16),'y'); w.rotation_euler=(0,0,0); w.location=(-.27,s*.16,.055); o.append(w)
    o+=[box('a',(.05,0,.13),(.46,.12,.05),RD(),.01),up('sd',.055,.15,.185,RB(),.24,0,20),box('py',(-.24,0,.13),(.14,.20,.10),RD(),.012),tobj('h',[(-.27,0,.15),(-.44,0,1.12)],[.016,.014],AL(),10),tobj('g',[(-.44,-.14,1.12),(-.44,.14,1.12)],[.017,.017],RB(),10)]
    put('g_jack',o,ao=10,dist=.3); fresh()
jack()
# --- wall pillar with a conduit, a socket box and a fire point.
def post():
    CO=lambda:m_('g_conc','#8d8981',.8,0,0,CONC); o=[box('p',(.16,0,2.5),(.34,.62,5.0),CO(),.03),box('y',(.336,0,.60),(.012,.63,1.2),YE()),box('y2',(.338,0,1.215),(.012,.63,.03),BK())]
    for s in(1,-1): o.append(box('ys',(.165,s*.313,.60),(.33,.012,1.2),YE()))
    o+=[tobj('c',[(.36,.20,5.0),(.36,.20,1.55)],[.014,.014],ST(),8),box('b',(.365,.20,1.48),(.07,.13,.18),ST(),.008)]
    o+=[at(lay(lathe('ex',[(0,1.30),(.070,1.30),(.078,1.32),(.078,1.68),(.045,1.76),(.022,1.78),(.022,1.85),(0,1.85)],RD(),18),'z'),.43,-.14,0),box('eb',(.35,-.14,1.52),(.03,.10,.36),BK(),.004),tobj('hs',[(.43,-.12,1.83),(.47,-.03,1.76),(.47,-.03,1.50)],[.011,.011,.013],BK(),8)]
    put('g_post',o,ao=10,dist=.6); fresh()
post()
with open(OUT,'wb') as f:
    vb=b''.join(q[1] for q in PACK); f.write(b'AGP2'+struct.pack('<III',len(PACK),len(vb),0))
    for n,v,i,lo,hi in PACK: f.write(n.encode().ljust(16,b'\0')+struct.pack('<II6f',len(v)//32,len(i)//4,*lo,*hi))
    f.write(vb); [f.write(q[2]) for q in PACK]
print('PACK',len(PACK),'meshes',os.path.getsize(OUT)//1024,'KB')
