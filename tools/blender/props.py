"""Obstacle models: props.py <out.agp>. Shares helpers with assets.py (everything above its first model)."""
import sys, os
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'assets.py')).read().split('# ---------------- models')[0])
reset()
OR=lambda:m_('h_orange','#ff4a0a',.42); WH=lambda:m_('h_white','#e9e7e0',.38); RD=lambda:m_('h_red','#c8170f',.36); BK_=lambda:m_('h_black','#0c0c0d',.75); ST=lambda:m_('h_steel','#8d9095',.35,.9); AM=lambda:m_('h_amber','#ffa020',.35,0,1,NEON); RF=lambda:m_('h_refl','#ff2a12',.25,0,.35,NEON)
def up(o): o.rotation_euler=(math.pi/2,0,0); return o   # lathe axis to z
# cone: moulded skirt, two reflective collars, hollow tip
r=lambda z:.142-.112*(z-.045)/.70
prof=[(0,.045),(.142,.045),(r(.24),.24),(r(.24)+.004,.245),(r(.37)+.004,.365),(r(.37),.37),(r(.46),.46),(r(.46)+.004,.465),(r(.55)+.004,.545),(r(.55),.55),(.032,.735),(.026,.75),(.016,.75),(.016,.60)]
o=[up(lathe('c',prof,[OR(),WH()],24,mi=[0,0,1,1,1,0,1,1,1,0,0,0,0])),box('b',(0,0,.024),(.38,.38,.046),BK_(),.018,seg=2)]
put('cone',o,ao=8,dist=.4); fresh()
# drum with a warning lamp
b=[(0,.0),(.29,.0),(.30,.03),(.30,.09),(.27,.10),(.27,.28),(.285,.29),(.265,.42),(.265,.56),(.275,.57),(.255,.70),(.25,.86),(.235,.92),(.10,.94),(0,.94)]
o=[up(lathe('d',b,[OR(),WH(),BK_()],28,mi=[2,2,2,2,0,0,1,1,0,0,1,0,0,0])),up(lathe('l',[(0,.94),(.07,.94),(.07,.99),(.095,1.0),(.10,1.10),(.085,1.17),(0,1.19)],[BK_(),AM()],16,mi=[0,0,0,1,1,1]))]
put('drum',o,ao=8,dist=.5); fresh()
# water-filled barrier: lofted safety profile, waist, forklift slots, interlocking lugs
def barrier(name,m):
    pr=[(.24,0),(.24,.10),(.215,.14),(.14,.36),(.105,.52),(.10,.80),(.075,.86)]; ring=[(y,z) for y,z in pr]+[(-y,z) for y,z in reversed(pr)]; n=len(ring); V=[]; xs=[-.75,-.735,-.56,-.52,-.16,-.12,.12,.16,.52,.56,.735,.75]; sc=[.88,1,1,.93,.93,1,1,.93,.93,1,1,.88]
    for x,k in zip(xs,sc): V+=[(x,y*k,z if z<.85 else z-.0*(1-k)) for y,z in ring]
    F=[tuple(f) for f in grid_faces(len(xs),n,True)]+[tuple(range(n)),tuple(range((len(xs)-1)*n,len(xs)*n))[::-1]]; q=recalc(mesh('b',V,F,m,38)); bevel(q,.012,2,30); o=[q]
    for s in(1,-1):
        for z in(.18,.45,.70): o.append(box('lg',(s*.765,0,z),(.05,.07,.09),m,.012))
        o.append(up(lathe('cp',[(0,.86),(.045,.86),(.045,.885),(0,.89)],BK_(),14))); o[-1].location=(s*.45,0,0)
        o.append(box('rf',(s*.34,.122,.62),(.16,.012,.07),RF(),.0)); o.append(box('rf',(s*.34,-.122,.62),(.16,.012,.07),RF(),.0))
    for s in(1,-1): o.append(box('sl',(s*.34,0,.05),(.20,.50,.07),BK_(),.0))
    put(name,o,ao=10,dist=.5); fresh()
barrier('barrier_r',RD()); barrier('barrier_w',WH())
# arrow board on a weighted frame; lamps face the driver (-x)
o=[box('p',(0,0,1.62),(.05,1.62,1.12),BK_(),.02),box('fr',(.03,0,1.62),(.06,1.70,1.20),ST(),.02)]
for s in(1,-1): o+=[box('lg',(.05,s*.62,.55),(.06,.06,1.1),ST(),.01),box('ft',(.05,s*.62,.05),(1.0,.08,.08),ST(),.01),box('bg',(.28,s*.62,.16),(.42,.30,.16),m_('h_sand','#5b5146',.9),.05),box('bg',(-.22,s*.62,.16),(.42,.30,.16),m_('h_sand','#5b5146',.9),.05)]
def lamp(y,z): d=up(lathe('a',[(0,0),(.052,0),(.045,.03),(0,.04)],AM(),12)); d.rotation_euler=(0,-math.pi/2,0); d.rotation_mode='XYZ'; d.location=(-.026,y,z); return d
P=[(.6-i*.15,1.62) for i in range(9)]+[(-.6+i*.13+.0,1.62+s*(i*.13)) for i in(1,2,3) for s in(1,-1)]
o_=o+[lamp(y,z) for y,z in P]
put('board_r',o_,ao=5,dist=.6)       # arrow points to -y = the driver's right
fresh()
o=[box('p',(0,0,1.62),(.05,1.62,1.12),BK_(),.02),box('fr',(.03,0,1.62),(.06,1.70,1.20),ST(),.02)]
for s in(1,-1): o+=[box('lg',(.05,s*.62,.55),(.06,.06,1.1),ST(),.01),box('ft',(.05,s*.62,.05),(1.0,.08,.08),ST(),.01),box('bg',(.28,s*.62,.16),(.42,.30,.16),m_('h_sand','#5b5146',.9),.05),box('bg',(-.22,s*.62,.16),(.42,.30,.16),m_('h_sand','#5b5146',.9),.05)]
put('board_l',o+[lamp(-y,z) for y,z in P],ao=5,dist=.6); fresh()
# warning triangle
R=.29; pts=[(0,math.cos(a)*0+R*math.sin(a),.30+R*math.cos(a)) for a in(0,2*math.pi/3,4*math.pi/3)]; o=[]
for i in range(3):
    a,b=np.array(pts[i]),np.array(pts[(i+1)%3]); c=(a+b)/2; L=np.linalg.norm(b-a); q=box('t',tuple(c),(.012,.055,L+.05),RF(),.004); q.rotation_euler=(-math.atan2(b[1]-a[1],b[2]-a[2]),0,0); o.append(q)
o+=[box('f',(0,0,.03),(.30,.05,.02),BK_(),.005),box('f',(0,0,.03),(.05,.42,.02),BK_(),.005)]
put('triangle',o); fresh()
# oil and standing water: irregular lens, thinning to nothing at the rim
def pool(name,seed,sx,sy,m,h=.014):
    r=np.random.default_rng(seed); n=56; a=np.linspace(0,2*np.pi,n,endpoint=False); w=1+sum(r.normal(0,.10/k**.6)*np.cos(k*a+r.random()*6.28) for k in range(2,8)); V=[(0,0,h)]
    for t,z in((.5,h),(.85,h*.9),(.97,h*.55),(1.,.001)): V+=[(sx*t*w[i]*math.cos(a[i]),sy*t*w[i]*math.sin(a[i]),z) for i in range(n)]
    F=[(0,1+i,1+(i+1)%n) for i in range(n)]+[tuple(1+q for q in f) for f in grid_faces(4,n,True)]; o=recalc(mesh('p',V,F,m)); o.data.shade_smooth(); 
    if o.data.polygons[0].normal.z<0: o.data.flip_normals()
    put(name,[o]); fresh()
pool('oil',4,2.0,1.5,m_('h_oil','#050506',.045)); pool('puddle',11,3.2,1.7,m_('h_water','#11110f',.03)); 
with open(OUT,'wb') as f:
    vb=b''.join(q[1] for q in PACK); f.write(b'AGP2'+struct.pack('<III',len(PACK),len(vb),0))
    for n,v,i,lo,hi in PACK: f.write(n.encode().ljust(16,b'\0')+struct.pack('<II6f',len(v)//32,len(i)//4,*lo,*hi))
    f.write(vb); [f.write(q[2]) for q in PACK]
print('PACK',len(PACK),'meshes',os.path.getsize(OUT)//1024,'KB')
