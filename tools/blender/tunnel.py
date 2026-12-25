"""Tunnel equipment: tunnel.py <out.agp>. Modelled at the size of the real things; x runs along the road, +y is the driver's left."""
import sys, os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'assets.py')).read().split('# ---------------- models')[0])
reset()
AL=lambda:m_('t_alu','#b9bcc0',.34,.9); GA=lambda:m_('t_galv','#8a8e92',.46,.85); BK=lambda:m_('t_black','#101113',.6); RD=lambda:m_('t_red','#b5130e',.34); WH=lambda:m_('t_white','#e6e4dc',.4); DK_=lambda:m_('t_dark','#050506',.9)
LN=lambda:m_('t_lens','#ffffff',.25,0,1,LIT); LR=lambda:m_('t_ledr','#ff2210',.3,0,.8,LIT); GN=lambda:m_('t_green','#0a9a52',.35,0,.42,LIT); WE=lambda:m_('t_we','#ffffff',.35,0,.55,LIT)
def rx(o,a,p=(0,0,0)):
    M=Matrix.Translation(p)@Matrix.Rotation(a,4,'X')@Matrix.Translation([-q for q in p]); 
    for q in o: bpy.context.view_layer.update(); q.matrix_world=M@q.matrix_world
    return o
def lay(o,ax='x'):  # lathe axis (Y) onto x or z
    o.rotation_euler=(0,0,-math.pi/2) if ax=='x' else (math.pi/2,0,0); return o
# --- luminaire: extruded body with cooling fins, recessed lens behind a frame, two brackets to the vault. Origin on the vault.
def tlamp():
    L=1.32; o=[]
    pr=[(-.17,.0),(-.185,.03),(-.175,.075),(-.11,.115),(.11,.115),(.175,.075),(.185,.03),(.17,.0),(.150,.0),(.142,.022),(-.142,.022),(-.150,.0)]
    b=prism('body',pr,'x',(-L/2,L/2),AL()); bevel(b,.004,1); o.append(b)
    for y in np.linspace(-.09,.09,7): o.append(box('fin',(0,y,.128),(L*.86,.007,.03),AL()))
    o.append(box('lens',(0,0,.017),(L-.07,.272,.012),LN(),.004,seg=1))
    for s in(1,-1):
        o.append(box('cap',(s*(L/2+.006),0,.055),(.018,.36,.125),GA(),.006,seg=1)); o.append(box('br',(s*.42,0,.20),(.05,.05,.17),GA(),.004,seg=1)); o.append(box('ft',(s*.42,0,.285),(.11,.20,.014),GA(),.003,seg=1))
        for y in(.07,-.07): o.append(lay(lathe('bt',[(0,.262),(.013,.262),(.013,.278),(0,.278)],GA(),6),'z')); o[-1].location=(s*.42,y,0)
    o.append(box('gl',(.30,.13,.10),(.06,.08,.05),BK(),.008,seg=1))
    for q in o: q.location.z-=.29
    rx(o,math.radians(-24)); put('tlamp',o,ao=8,dist=.4,ground=False); fresh()
tlamp()
# --- jet fan pair: silencers with rounded lips, blades and hub seen through the guard, hangers and safety chains. Origin on the crown.
def jetfan():
    o=[]
    for s in(1,-1):
        c=(0,s*.80,-.98); R=.52; g=[]
        g.append(lay(lathe('sh',[(R-.09,-1.85),(R-.03,-1.92),(R+.03,-1.90),(R+.05,-1.80),(R+.05,-.62),(R+.075,-.60),(R+.075,-.54),(R+.02,-.52),(R+.02,.52),(R+.075,.54),(R+.075,.60),(R+.05,.62),(R+.05,1.80),(R+.03,1.90),(R-.03,1.92),(R-.09,1.85),(R-.12,1.5),(R-.12,.5),(R-.04,.4),(R-.04,-.4),(R-.12,-.5),(R-.12,-1.5),(R-.09,-1.85)],[WH(),GA(),DK_()],36,mi=[0,0,0,0,1,1,1,0,1,1,1,0,0,0,0,2,2,2,2,2,2,2,2])))
        g.append(lay(lathe('hb',[(0,-1.25),(.07,-1.2),(.15,-1.0),(.17,-.6),(.17,.6),(.15,1.0),(.07,1.2),(0,1.25)],GA(),18)))
        for k in range(10):
            a=k*2*math.pi/10; q=box('bl',(0,0,.31),(.16,.012,.30),AL()); q.rotation_euler=(0,0,.62); bpy.context.view_layer.update(); q.matrix_world=Matrix.Rotation(a,4,'X')@q.matrix_world; g.append(q)
        for e in(1,-1):
            for r in(.10,.19,.28,.37): g.append(lay(lathe('rg',[(r-.005,e*1.78),(r+.005,e*1.78),(r+.005,e*1.79),(r-.005,e*1.79),(r-.005,e*1.78)],BK(),24)))
            for a in(0,math.pi/2): q=box('gb',(e*1.785,0,0),(.012,.86,.012),BK()); q.rotation_euler=(a,0,0); g.append(q)
        for x in(-.56,.56):
            for y in(-.42,.42): t=tobj('hg',[(x,y,.35),(x,y*.75,1.0)],[.022,.022],GA(),6); g.append(t)
            g.append(box('fp',(x,0,.99),(.16,.80,.02),GA(),.004,seg=1))
        for q in g: bpy.context.view_layer.update(); q.matrix_world=Matrix.Translation(c)@q.matrix_world
        o+=g
    put('jetfan',o,ao=12,dist=.8,ground=False); fresh()
jetfan()
def words(t,sz,m,loc,rot,al='CENTER',d=.004):
    cu=bpy.data.curves.new('t','FONT'); cu.body=t; cu.size=sz; cu.align_x=al; cu.align_y='CENTER'; cu.extrude=d; cu.resolution_u=2; q=link(bpy.data.objects.new('t',cu)); q.location=loc; q.rotation_euler=rot
    bpy.context.view_layer.update(); me=bpy.data.meshes.new_from_object(q.evaluated_get(bpy.context.evaluated_depsgraph_get())); n=bpy.data.objects.new('tm',me); link(n); n.matrix_world=q.matrix_world.copy(); me.materials.clear(); me.materials.append(m); bpy.data.objects.remove(q); return n
# --- emergency station on the right-hand wall (faces +y): phone and extinguisher doors in one steel frame, lit sign on top, red beacon.
def sos():
    F=(math.pi/2,0,math.pi); o=[box('fr',(0,.07,1.02),(1.72,.16,1.62),GA(),.012)]
    o+=[box('d1',(.42,.155,1.02),(.78,.03,1.46),RD(),.012),box('d2',(-.42,.155,1.02),(.78,.03,1.46),WH(),.012)]
    o+=[box('w',(.42,.172,1.22),(.44,.006,.60),BK(),.004,seg=1),box('hn',(.12,.185,.98),(.05,.03,.18),AL(),.008),box('hn',(-.12,.185,.98),(.05,.03,.18),AL(),.008)]
    o.append(lay(lathe('ex',[(0,.86),(.075,.86),(.085,.90),(.085,1.28),(.05,1.36),(.025,1.38),(.025,1.45),(0,1.45)],RD(),16),'z')); o[-1].location=(.42,.13,.06)
    o+=[box('sb',(0,.13,2.10),(1.30,.24,.42),AL(),.02),box('sf',(0,.253,2.10),(1.20,.012,.33),m_('t_sosf','#c4120c',.3,0,.30,LIT),.004,seg=1),words('SOS',.32,WE(),(0,.262,2.10),F)]
    for s in(1,-1): o.append(box('sd',(s*.654,.13,2.10),(.012,.17,.30),m_('t_sosf','#c4120c',.3,0,.30,LIT)))
    o.append(lay(lathe('bc',[(0,2.31),(.075,2.31),(.075,2.34),(.062,2.35),(.066,2.44),(.045,2.49),(0,2.50)],[GA(),LR()],16,mi=[0,0,0,1,1,1]),'z')); o[-1].location=(0,.13,0)
    q=words('119',.15,RD(),(-.42,.172,1.42),F); o.append(q)
    o.append(lay(lathe('rl',[(.0,.165),(.22,.165),(.24,.175),(.22,.185),(0,.185)],RD(),24),'z')); o[-1].rotation_euler=(0,0,0); o[-1].location=(-.42,0,.92)
    put('sos',o,ao=8,dist=.5,ground=False); fresh()
sos()
# --- exit sign: a lit box on arms out from the wall, the running figure and an arrow on both faces (seen along x). Origin on the wall, box towards +y.
def exitsign():
    o=[box('b',(0,.62,0),(.16,.92,.46),AL(),.014)]
    for y in(.30,.94): o.append(box('a',(0,y-.0,.30),(.04,.04,.16),GA(),.004,seg=1))
    o.append(box('arm',(0,.42,.385),(.05,1.04,.05),GA(),.006,seg=1)); o.append(box('pl',(0,-.0,.385),(.18,.02,.22),GA(),.004,seg=1))
    for s in(1,-1):
        X=s*.083; o.append(box('f',(X,.62,0),(.008,.86,.40),GN(),.003,seg=1)); X=s*.089; w=WE()
        P=lambda pts,r: tobj('l',[(X,.62+y*.9,z) for y,z in pts],[r]*len(pts),w,5)
        o.append(box('door',(X,.86,.0),(.004,.22,.34),w))
        o+=[P([(.02,.075),(-.02,-.02)],.026),P([(-.02,-.02),(.05,-.075),(.015,-.15)],.017),P([(-.02,-.02),(-.075,-.055),(-.145,-.05)],.017),P([(.02,.065),(.085,.04),(.12,.085)],.012),P([(.015,.065),(-.055,.045),(-.085,-.01)],.012)]
        h=lay(lathe('hd',[(0,-.004),(.026,-.004),(.026,.004),(0,.004)],w,14)); h.location=(X,.62+.045,.125); o.append(h)
        o.append(box('ar',(X,.32,0),(.004,.18,.035),w)); 
        for q in(1,-1): r=box('ah',(X,.262,q*.030),(.004,.11,.033),w); r.rotation_euler=(q*.75,0,0); o.append(r)
    put('exitsign',o,ao=6,dist=.3,ground=False); fresh()
exitsign()
# --- kerb reflector: cast wedge with an amber lens towards the driver (-x). Origin on the kerb edge.
o=[box('b',(0,0,.03),(.11,.10,.06),GA(),.012),box('l',(-.056,0,.034),(.006,.078,.036),m_('t_amb','#ff8a12',.2,0,.5,LIT)),box('l2',(.056,0,.034),(.006,.078,.036),m_('t_red2','#ff2210',.2,0,.35,LIT))]; put('stud',o,ao=6,dist=.1); fresh()
# --- portal: board-marked headwall with pilasters and a coping, flanked by lower wings; a smooth bell-mouth collar; sign, floodlights, drain pipes. Driver comes from -x.
def portal():
    CO=lambda:m_('p_conc','#8d8981',.8,0,0,CONC); CL=lambda:m_('p_collar','#a8a49a',.7,0,0,CONC); CK=lambda:m_('p_cope','#76726a',.8,0,0,CONC)
    W=7.24; SP=3.3; RS=4.15; n=40; o=[]
    def arch(g,z0=-.6): # opening grown by g
        a=np.linspace(0,math.pi,n); return [(W+g,z0)]+[((W+g)*math.cos(t),SP+(RS+g)*math.sin(t)) for t in a]+[(-(W+g),z0)]
    A=arch(0.02); N=len(A); T=[]
    for i,(y,z) in enumerate(A): # outline of the wall, seen from the arch
        if z<SP+.02: T.append((26*np.sign(y),z if z<0 else z*1.0))
        else:
            ang=math.atan2(z-SP,y); c,s_=math.cos(ang),math.sin(ang); k=min(26/max(abs(c),1e-6),(10.6-SP)/max(s_,1e-6)); T.append((k*c,SP+k*s_))
    V=[(0,)+p for p in A]+[(0,)+p for p in T]+[(2.6,)+p for p in A]+[(2.6,)+p for p in T]; F=[(i,i+1,N+i+1,N+i) for i in range(N-1)]+[(N+i,N+i+1,3*N+i+1,3*N+i) for i in range(N-1)]
    w=recalc(mesh('w',V,F,CO())); 
    if sum(p.normal.x*p.area for p in w.data.polygons)>0: w.data.flip_normals()
    o.append(w)
    # bell mouth: collar swept round the arch, inner edge rounded
    sec=[(2.6,.0),(-.95,.0),(-1.10,.05),(-1.17,.16),(-1.17,.50),(-1.10,.62),(-.95,.66),(.05,.66)]; V=[]
    for x,g in sec: V+=[(x,)+p for p in arch(g)]
    c=mesh('c',V,grid_faces(len(sec),N),CL(),40); recalc(c)
    m=c.data.polygons[(N-1)*3+N//2]
    if m.normal.x>0: c.data.flip_normals()
    o.append(c)
    for s in(1,-1):
        for y,h in((10.6,10.6),(17.4,10.6),(24.6,10.6)): o.append(box('pl',(-.16,s*y,h/2-.2),(.5,.9,h-.1),CO(),.05))
        o.append(tobj('dr',[(-.10,s*13.8,10.3),(-.10,s*13.8,0)],[.07,.07],GA(),10)); [o.append(box('cl',(-.09,s*13.8,z),(.16,.22,.05),GA(),.005,seg=1)) for z in(1.5,4.5,7.5,9.8)]
        # floodlight on a bracket
        o+=[box('fb',(-.75,s*6.2,9.15),(1.5,.07,.07),GA(),.005,seg=1)]; q=box('fl',(-1.55,s*6.2,9.02),(.34,.52,.14),BK(),.02); q.rotation_euler=(0,.35,0); o.append(q); q=box('fe',(-1.53,s*6.2,8.943),(.28,.46,.012),m_('p_fl','#ffdcae',.3,0,.55,LIT),.003,seg=1); q.rotation_euler=(0,.35,0); o.append(q)
    for i in range(5): z=2.1*i+1.1; o+=[box('gr',(-.004,s*(17.2),z),(.03,17.4,.035),CK()) for s in(1,-1) if i<5]
    o+=[box('cp',(.9,0,10.72),(2.5,52.6,.32),CK(),.05),box('cg',(-.42,0,10.52),(.14,52.6,.10),CK(),.02)]
    for y in np.arange(-25.5,25.6,1.7): o.append(box('rp',(.25,y,11.40),(.05,.05,1.05),GA(),.004,seg=1))
    for z in(11.32,11.62,11.90): o.append(box('rr',(.25,0,z),(.04,51.2,.04),GA()))
    # message board over the crown
    F=(math.pi/2,0,-math.pi/2); o+=[box('sb',(-.55,0,9.35),(.34,6.2,1.02),BK(),.03),box('sf',(-.60,0,9.90),(.62,6.3,.05),AL(),.01,seg=1)]+[box('sa',(-.2,y,9.35),(.5,.10,.5),GA(),.01,seg=1) for y in(-2.4,2.4)]
    AMB=m_('p_amb','#ff9a1e',.3,0,.75,LIT); o.append(words('LIGHTS ON',.62,AMB,(-.728,0,9.35),F))
    for s in(1,-1): o.append(lay(lathe('wl',[(0,0),(.17,0),(.17,.03),(.12,.05),(0,.06)],m_('p_amb2','#ff7a12',.3,0,.55,LIT),18),'x')); o[-1].rotation_euler=(0,0,math.pi/2); o[-1].location=(-.725,s*2.66,9.35)
    put('portal',o,ao=6,dist=1.6); fresh()
portal()
with open(OUT,'wb') as f:
    vb=b''.join(q[1] for q in PACK); f.write(b'AGP2'+struct.pack('<III',len(PACK),len(vb),0))
    for n,v,i,lo,hi in PACK: f.write(n.encode().ljust(16,b'\0')+struct.pack('<II6f',len(v)//32,len(i)//4,*lo,*hi))
    f.write(vb); [f.write(q[2]) for q in PACK]
print('PACK',len(PACK),'meshes',os.path.getsize(OUT)//1024,'KB')
