"""Builds every game mesh and writes assets/world.agp (engine pack) plus assets/glb/*.glb (for other engines).
Vertex (32 bytes): pos f32x3 | normal snorm8x3 + AO | colour unorm8x4 (sqrt-encoded linear) | rough, metal, emissive, material id | uv f32x2
Game axes: x forward, y up, z right."""
import sys, struct, os
from kit import *
from mathutils.bvhtree import BVHTree
OUT=os.path.abspath(sys.argv[sys.argv.index('--')+1]); GLB='glb' in sys.argv
STD,ASPH,TERR,FOL,PAINT,FAC,WATER,CONC,ROCK,BARK,NEON,GLASS,TAIL,HEAD,RIM,LIT,GRASS,SCREEN=range(18)
EM={}
def m_(name,hexc,rough=.7,metal=0,emis=0,id=STD):
    if name in bpy.data.materials: return bpy.data.materials[name]
    EM[name]=(srgb(hexc),rough,metal,emis,id); m=bpy.data.materials.new(name); return m
FIT=23 # fittings: keep their own colour whatever the paint is
CARMAP=dict(cage=('#4a4e54',.38,.6,0,FIT),plateink=('#12391f',.6,0,0,FIT),paint=('#ffffff',.26,0,0,PAINT),lower=('#121214',.42,0,0,FIT),glass=('#0a0d10',.04,0,0,GLASS),trim=('#0b0b0c',.55,0,0,FIT),rubber=('#0d0d0e',.88,0,0,FIT),rim=('#ffffff',.22,1,0,RIM),steel=('#8f9296',.32,1,0,FIT),dark=('#030303',.95,0,0,FIT),tail=('#ff1a0c',.25,0,.55,TAIL),brake=('#ff1a0c',.2,1,1,TAIL),lens=('#aab2ba',.06,1,0,FIT),carbon=('#0b0c0f',.24,0,0,FIT),caliper=('#b3150c',.35,0,0,FIT),taildim=('#5a0a08',.12,0,.03,FIT),head=('#fff1d0',.2,0,1,HEAD),amber=('#d9660a',.2,0,.15,FIT),plate=('#d8d8d2',.5,0,0,FIT),pane=('#07090b',.03,.46,0,GLASS),clear=('#c8d0d4',.03,.07,0,GLASS),cabin=('#1b1c1f',.85,0,0,FIT),seat=('#101114',.8,0,0,FIT),cushion=('#17181b',.92,0,0,FIT),webbing=('#0e0f12',.62,0,0,FIT),beltline=('#6f7278',.60,0,0,FIT),belt=('#a3160e',.6,0,0,FIT),suit=('#23262c',.8,0,0,FIT),helm=('#e8e6e0',.25,0,0,FIT),bowl=('#c9ced2',.10,1,0,FIT),stripe=('#222222',.3,0,0,FIT))
PACK=[]
rng=np.random.default_rng(11)
def collect(objs,relto=None):
    """Evaluate modifiers and flatten to per-corner arrays in game axes."""
    dg=bpy.context.evaluated_depsgraph_get(); P=[];N=[];C=[];M=[];U=[]
    for o in objs:
        if o.type!='MESH' or o.hide_render: continue
        e=o.evaluated_get(dg); me=e.to_mesh(); me.calc_loop_triangles(); nt=len(me.loop_triangles)
        if not nt: continue
        mw=np.array((relto.matrix_world.inverted() if relto else Matrix())@o.matrix_world); vi=np.empty(nt*3,np.int32); me.loop_triangles.foreach_get('vertices',vi); li=np.empty(nt*3,np.int32); me.loop_triangles.foreach_get('loops',li); mi=np.empty(nt,np.int32); me.loop_triangles.foreach_get('material_index',mi)
        co=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); cn=np.empty(len(me.loops)*3,np.float32); me.corner_normals.foreach_get('vector',cn); cn=cn.reshape(-1,3)
        p=co[vi]@mw[:3,:3].T+mw[:3,3]; nm=np.linalg.inv(mw[:3,:3]).T; n=cn[li]@nm.T; n/=np.linalg.norm(n,axis=1)[:,None]+1e-9
        if np.linalg.det(mw[:3,:3])<0: p=p.reshape(-1,3,3)[:,::-1].reshape(-1,3); n=n.reshape(-1,3,3)[:,::-1].reshape(-1,3)
        cols=np.zeros((nt*3,3)); mats=np.zeros((nt*3,4)); slots=[s.material for s in o.material_slots] or [None]
        for k,sm in enumerate(slots):
            nme=sm.name.split('.')[0] if sm else 'none'; v=EM.get(sm.name if sm else '') or EM.get(nme) or ((srgb(CARMAP[nme][0]),)+CARMAP[nme][1:] if nme in CARMAP else (srgb('#888888'),.8,0,0,STD)); q=np.repeat(mi==k,3); cols[q]=v[0]; mats[q]=(v[1],v[2],v[3],v[4]/255)
        uv=np.zeros((nt*3,2)); 
        if me.uv_layers.active: u=np.empty(len(me.loops)*2,np.float32); me.uv_layers.active.data.foreach_get('uv',u); uv=u.reshape(-1,2)[li]
        ca=me.color_attributes.get('tone')
        if ca: c=np.empty(len(me.vertices)*4,np.float32); ca.data.foreach_get('color',c); cols=cols*c.reshape(-1,4)[vi][:,:3]
        P.append(p);N.append(n);C.append(cols);M.append(mats);U.append(uv); e.to_mesh_clear()
    return [np.concatenate(x) for x in (P,N,C,M,U)]
def ambient(p,n,k=20,dist=1.0,ground=True):
    """Per-vertex ray-cast ambient occlusion"""
    key=np.round(np.concatenate([p,n*.5],1)*400).astype(np.int64); _,ix,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); inv=inv.ravel(); bvh=BVHTree.FromPolygons([tuple(q) for q in p.tolist()],[(i,i+1,i+2) for i in range(0,len(p),3)])
    r=np.random.default_rng(3); D=r.normal(size=(k,3)); D/=np.linalg.norm(D,axis=1)[:,None]; out=np.zeros(len(ix))
    for a,i in enumerate(ix):
        nn=n[i]; o=Vector(p[i]+nn*.004); h=0
        for d in D:
            d=d+nn; d=d/(np.linalg.norm(d)+1e-6); q=bvh.ray_cast(o,Vector(d),dist)
            if q[0] is not None: h+=1-q[3]/dist
            elif ground and d[2]<-.02 and o.z/-d[2]<dist: h+=1-(o.z/-d[2])/dist
        out[a]=1-h/k
    return out[inv]
def exact(n):
    """Directions of mirror-like surfaces, to full precision: folded onto a square (offset by 4 to tell them from texture coordinates)."""
    p=n[:,:2]/np.abs(n).sum(1)[:,None]; w=(1-np.abs(p[:,::-1]))*np.where(p>=0,1.,-1.); return np.where(n[:,2:]>=0,p,w)+4.
def put(name,objs,relto=None,ao=0,dist=1.,aov=None,ground=True):
    bpy.context.view_layer.update(); p,n,c,m,u=collect(objs,relto); A=ambient(p,n,ao,dist,ground) if ao else (aov(p) if aov else np.ones(len(p)))
    p=np.stack([p[:,0],p[:,2],-p[:,1]],1); n=np.stack([n[:,0],n[:,2],-n[:,1]],1)
    rec=np.zeros(len(p),np.dtype([('p','<f4',3),('n','i1',4),('c','u1',4),('m','u1',4),('u','<f4',2)])); rec['p']=p; rec['n'][:,:3]=np.round(n*127); rec['n'][:,3]=np.round(np.clip(A,0,1)*127); rec['c'][:,:3]=np.round(np.sqrt(np.clip(c,0,1))*255); rec['c'][:,3]=255; mm=m.copy(); mm[:,3]*=1; rec['m']=np.round(np.clip(mm,0,1)*255); rec['u']=u; q=np.isin(rec['m'][:,3],(PAINT,GLASS)); n=n/(np.linalg.norm(n,axis=1)[:,None]+1e-9); rec['u'][q]=exact(n[q])
    b=rec.view(np.dtype((np.void,32))).ravel(); _,ix,inv=np.unique(b,return_index=True,return_inverse=True); inv=inv.ravel(); order=np.argsort(ix); rank=np.empty_like(order); rank[order]=np.arange(len(order)); V=rec[ix[order]]; I=rank[inv].astype(np.uint32)
    t=I.reshape(-1,3); t=t[(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,0]!=t[:,2])]
    PACK.append((name,V.tobytes(),t.astype('<u4').tobytes(),p.min(0),p.max(0))); print(f'MESH {name:14} {len(V):7} verts {len(t):7} tris')
    if GLB:
        bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs if o.type=='MESH' and not o.hide_render]; os.makedirs(os.path.dirname(OUT)+'/glb',exist_ok=True); bpy.ops.export_scene.gltf(filepath=f'{os.path.dirname(OUT)}/glb/{name}.glb',use_selection=True,export_apply=True)
def kids(o): r=[]; [r.extend([c]+kids(c)) for c in o.children]; return r
def fresh(): 
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
def rot(o,**k): 
    for a,v in k.items(): setattr(o,a,v)
    return o
def leaf(cent,rad,n,size,flat=.6,shell=(.55,1.05),up=.35):
    """Leaf quads on ellipsoid shells; normals are bent outward from the clump for soft, volumetric shading."""
    V=[];NN=[];T=[]
    for c,r in zip(cent,rad):
        c=np.array(c,float); d=rng.normal(size=(n,3)); d/=np.linalg.norm(d,axis=1)[:,None]; q=rng.uniform(*shell,(n,1)); p=c+d*np.array([r,r,r*flat])*q; a=rng.normal(size=(n,3)); a/=np.linalg.norm(a,axis=1)[:,None]; b=np.cross(a,d); b/=np.linalg.norm(b,axis=1)[:,None]+1e-6; s=size*rng.uniform(.65,1.3,(n,1)); V.append(np.stack([p-a*s,p+b*s*.45,p+a*s,p-b*s*.45],1).reshape(-1,3)); nn=d+[0,0,up]; NN.append(np.repeat(nn/np.linalg.norm(nn,axis=1)[:,None],4,0)); tone=(.62+.5*np.clip(d[:,2:]*.5+.5,0,1)*q)*rng.uniform(.8,1.15,(n,1)); T.append(np.repeat(tone,4,0))
    return np.concatenate(V),np.concatenate(NN),np.concatenate(T)
def fmesh(name,V,NN,T,mats,mi=None):
    f=np.arange(len(V)).reshape(-1,4); o=mesh(name,V,f,mats,mi=mi); o.data.shade_smooth(); o.data.normals_split_custom_set_from_vertices(NN.tolist()); ca=o.data.color_attributes.new('tone','FLOAT_COLOR','POINT'); ca.data.foreach_set('color',np.concatenate([np.repeat(T,3,1),np.ones((len(T),1))],1).astype(np.float32).ravel()); return o
def tube(pts,rads,n=8):
    pts=np.array(pts,float); a=np.linspace(0,2*np.pi,n,endpoint=False); return np.stack([p+np.stack([np.cos(a)*r,np.sin(a)*r,0*a],1) for p,r in zip(pts,rads)]).reshape(-1,3),grid_faces(len(pts),n,True)
def tobj(name,pts,rads,m,n=8): o=mesh(name,*tube(pts,rads,n),m,70); return recalc(o)
# ---------------- models (cars live in cars.py)
reset()
# ---------------------------------------------------------------- traffic
def vehicle(name,L,W,zs,cab,wx,wr,box_=None):
    BP=m_('vpaint','#ffffff',.35,0,0,PAINT); GL=m_('vglass','#0a0d10',.05,0,0,GLASS); TR=m_('vtrim','#101012',.6); RU=m_('vrub','#0d0d0e',.9); TLm=m_('vtail','#ff1a0c',.3,0,1,TAIL); HLm=m_('vhead','#fff1d0',.3,0,1,HEAD); AL=m_('valu','#b9bcc0',.45,.6)
    z0,z1,z2=zs; o=[box('b',(0,0,(z0+z1)/2),(L,W,z1-z0),BP,.09,seg=3)]; x0,x1=cab
    v=[(x0,-W/2+.04,z1),(x1,-W/2+.04,z1),(x1-.42,-W/2+.17,z2),(x0+.12,-W/2+.17,z2)]; v+=[(a,-b,c_) for a,b,c_ in v]; cb=recalc(mesh('c',v,[(0,1,2,3),(7,6,5,4),(1,5,6,2),(0,3,7,4),(2,6,7,3),(0,4,5,1)],BP)); bevel(cb,.07,3); o.append(cb)
    zz0,zz1=z1+.07,z2-.12; f0=(zz0-z1)/(z2-z1); f1=(zz1-z1)/(z2-z1); xf=lambda f:x1-.42*f; yy=lambda f:W/2-.04-.13*f
    o.append(mesh('ws',[(xf(f0)+.012,-yy(f0)+.12,zz0),(xf(f0)+.012,yy(f0)-.12,zz0),(xf(f1)+.012,yy(f1)-.1,zz1),(xf(f1)+.012,-yy(f1)+.1,zz1)],[(0,1,2,3)],GL))
    o.append(mesh('rw',[(x0-.005+.12*f0,-yy(f0)+.14,zz0),(x0-.005+.12*f0,yy(f0)-.14,zz0),(x0-.005+.12*f1,yy(f1)-.12,zz1),(x0-.005+.12*f1,-yy(f1)+.12,zz1)],[(3,2,1,0)],GL))
    for s in(1,-1):
        n=max(1,int((x1-x0)/1.1)); 
        for i in range(n):
            a0=x0+.2+(x1-x0-.55)*i/n; a1=x0+.12+(x1-x0-.55)*(i+1)/n; q=[(a0,s*(yy(f0)+.012),zz0),(a1,s*(yy(f0)+.012),zz0),(a1-(.3 if i==n-1 else 0),s*(yy(f1)+.012),zz1),(a0+.03,s*(yy(f1)+.012),zz1)]; o.append(mesh('sw',q,[(0,1,2,3) if s<0 else (3,2,1,0)],GL))
        o.append(box('tl',(-L/2-.005,s*(W/2-.16),z0+(z1-z0)*.62),(.03,.18,.20),TLm,.01)); o.append(box('hl',(L/2+.005,s*(W/2-.24),z0+(z1-z0)*.58),(.03,.30,.16),HLm,.02)); o.append(box('mi',(x1-.18,s*(W/2+.07),z1+.13),(.07,.14,.15),TR,.02)); o.append(box('sk',(0,s*(W/2-.03),z0+.02),(L*.94,.08,.12),TR,.02))
        for x in wx: w=lathe('w',[(0,-.02),(wr*.55,-.02),(wr*.62,0),(wr*.93,0),(wr,-.03),(wr,-.18),(wr*.9,-.21),(0,-.21)],[AL,RU],28,mi=[0,0,1,1,1,1,1]); w.location=(x,s*(W/2+.02),wr); w.rotation_euler=(0,0,0 if s>0 else math.pi); o.append(w); a=lathe('ar',[(0,.0),(wr*1.15,0),(wr*1.15,-.02),(0,-.02)],TR,28); a.location=(x,s*(W/2+.004),wr); a.rotation_euler=(0,0,0 if s>0 else math.pi); o.append(a)
    o.append(box('bf',(L/2+.02,0,z0+.10),(.12,W*.98,.20),TR,.04)); o.append(box('br',(-L/2-.02,0,z0+.10),(.12,W*.98,.20),TR,.04)); o.append(box('pl',(-L/2-.085,0,z0+.2),(.01,.33,.12),m_('vpl','#d8d8d2',.5)))
    if box_: 
        bx0,bx1,bz0,bz1=box_; CG=m_('vbox','#ddd6c8',.6); o.append(box('cg',((bx0+bx1)/2,0,(bz0+bz1)/2),(bx1-bx0,W+.12,bz1-bz0),CG,.03))
        for i in range(9): [o.append(box('rib',(bx0+.25+(bx1-bx0-.5)*i/8,s*(W/2+.07),(bz0+bz1)/2),(.05,.03,bz1-bz0-.15),CG)) for s in(1,-1)]
        o.append(box('door',(bx0-.012,0,(bz0+bz1)/2),(.02,W*.98,bz1-bz0-.12),AL,.01)); o.append(box('dl',(bx0-.03,0,(bz0+bz1)/2),(.02,.04,bz1-bz0-.12),TR)); [o.append(box('mk',(bx0-.02,s*(W/2-.05),bz1-.12),(.03,.16,.06),TLm)) for s in(1,-1)]
    put(name,o,ao=8,dist=1.); fresh()
vehicle('hatch',3.9,1.68,(.28,.86,1.42),(-1.75,.95),(1.2,-1.2),.31)
vehicle('van',4.6,1.80,(.30,1.0,1.95),(-2.2,2.1),(1.5,-1.4),.33)
vehicle('truck',7.6,2.15,(.55,1.35,2.45),(2.0,3.78),(2.7,-1.9,-2.85),.46,(-3.8,1.75,.95,3.35))
# ---------------------------------------------------------------- vegetation
BK=m_('bark','#5b4236',.95,0,0,BARK); 
def pine(name,lv,seed):
    global rng; rng=np.random.default_rng(seed); h=9.; lean=rng.normal(0,.9,2); n=[9,6,4][lv]; t=np.linspace(0,1,n); pts=np.stack([lean[0]*t**2+.18*np.sin(t*5+seed),lean[1]*t**2,h*t-.5],1); o=[tobj('tr',pts,.28*(1-t*.6),BK,[10,6,4][lv])]; cen=[];rad=[]
    for j in range(15):
        a=j*2.4+seed; R=3.4*math.sqrt((j+.5)/15); top=pts[-1]+np.array([math.cos(a)*R,math.sin(a)*R,1.-.09*R*R+rng.normal(0,.15)]); cen.append(top); rad.append(rng.uniform(1.0,1.4)); 
        if lv<2 and (lv==0 or j%2): b=pts[int(n*.66)]+(pts[-1]-pts[int(n*.66)])*rng.random(); o.append(tobj('br',[b,(b+top)/2+[0,0,-.25],top],[.10,.07,.03],BK,[5,3][lv]))
    F=[m_('needle%d'%i,x,.62,0,0,FOL) for i,x in enumerate(('#4c6a2c','#63782f','#38552b'))]; k=[190,52,9][lv]; V,N,T=leaf(cen,rad,k,[.26,.46,1.05][lv],.5); o.append(fmesh('lf',V,N,T,F,rng.integers(0,3,len(V)//4))); put(name,o,aov=lambda p:np.clip(.45+.55*(np.hypot(p[:,0]-pts[-1][0],p[:,1]-pts[-1][1])/3.6)+.25*(p[:,2]-h)/1.5,.35,1)); fresh()
def broad(name,lv,seed,h=7.,cols=('#ffffff','#e8d8c8','#fff0d0'),spread=2.5):
    global rng; rng=np.random.default_rng(seed); n=[8,5,3][lv]; t=np.linspace(0,1,n); pts=np.stack([.35*np.sin(t*4+seed),.3*np.sin(t*3+seed*2),h*.62*t-.4],1); o=[tobj('tr',pts,.22*(1-t*.55),BK,[9,6,4][lv])]; cen=[];rad=[]
    for j in range(17):
        a=j*2.4+seed; u=(j+.5)/17; R=spread*math.sqrt(1-(2*u-1)**2)*rng.uniform(.8,1.05); top=np.array([math.cos(a)*R,math.sin(a)*R,h*.42+u*h*.6]); cen.append(top); rad.append(rng.uniform(.85,1.35))
        if lv<2 and (lv==0 or j%2): b=pts[n//2]+(pts[-1]-pts[n//2])*rng.random(); o.append(tobj('br',[b,(b+top)/2+[0,0,.15],top],[.08,.05,.02],BK,[5,3][lv]))
    F=[m_('mleaf%d'%i,x,.55,0,0,FOL) for i,x in enumerate(cols)]; k=[170,46,9][lv]; V,N,T=leaf(cen,rad,k,[.21,.40,.95][lv],.8); o.append(fmesh('lf',V,N,T,F,rng.integers(0,3,len(V)//4))); put(name,o,aov=lambda p:np.clip(.4+.6*np.linalg.norm((p-[0,0,h*.7])/[spread+.8,spread+.8,h*.42],axis=1),.3,1)); fresh()
def cypress(name,lv):
    n=12; cen=[(0,0,.9+i*.62) for i in range(n)]; rad=[.68*math.sin(math.pi*(i+1.6)/14)+.10 for i in range(n)]; V,N,T=leaf(cen,rad,[110,32,6][lv],[.16,.30,.7][lv],1.1); put(name,[fmesh('lf',V,N,T,[m_('cyp','#33603a',.6,0,0,FOL)])]+([tobj('tr',[(0,0,-.3),(0,0,1.2)],[.13,.11],BK,6)] if lv<2 else []),aov=lambda p:np.clip(.45+np.hypot(p[:,0],p[:,1])/.8,.4,1)); fresh()
for lv in range(3):
    pine(f'pine_a{lv}',lv,3); pine(f'pine_b{lv}',lv,8); broad(f'maple_a{lv}',lv,2); broad(f'maple_b{lv}',lv,5,8.5,spread=2.9); cypress(f'cypress{lv}',lv)
rng=np.random.default_rng(5); V,N,T=leaf([(0,0,.35),(.5,.2,.3),(-.4,.3,.28),(.1,-.5,.3)],[.55,.45,.42,.4],70,.14,.8); put('bush',[fmesh('b',V,N,T,[m_('bush','#ffffff',.65,0,0,FOL)])],aov=lambda p:np.clip(.35+p[:,2]*.8,.3,1)); fresh()
def blades(name,n,rad,hh,w,seg,col,seedhead=0):
    V=[];F=[];NN=[];T=[]
    for i in range(n):
        a,r=rng.random()*6.28,rad*math.sqrt(rng.random()); x,y=r*math.cos(a),r*math.sin(a); h=hh*rng.uniform(.55,1.15); b=rng.random()*6.28; bend=rng.uniform(.15,.6)*h; f=rng.random()*3.14; lx,ly=math.cos(f),math.sin(f); s0=len(V)
        for j in range(seg+1):
            t=j/seg; ww=w*(1-t**1.6)*(1-.0*t)+.0015; cx,cy,cz=x+math.cos(b)*bend*t*t,y+math.sin(b)*bend*t*t,h*t*(1-.15*t); 
            for s in(-1,1): V.append((cx+s*lx*ww,cy+s*ly*ww,cz)); NN.append(np.array([math.cos(b)*.3,math.sin(b)*.3,1.])/1.045); T.append((.42+.68*t)*rng.uniform(.92,1.08))
            if j: k=len(V); F.append((k-4,k-3,k-1,k-2))
    o=mesh('g',V,F,m_(name,col,.7,0,0,GRASS)); o.data.shade_smooth(); o.data.normals_split_custom_set_from_vertices([tuple(q) for q in NN]); ca=o.data.color_attributes.new('tone','FLOAT_COLOR','POINT'); ca.data.foreach_set('color',np.concatenate([np.repeat(np.array(T)[:,None],3,1),np.ones((len(T),1))],1).astype(np.float32).ravel()); put(name,[o],aov=lambda p:np.clip(.35+p[:,2]*1.8,.35,1)); fresh()
blades('grass0',26,.55,.44,.011,3,'#ffffff'); blades('grass1',12,.6,.44,.020,1,'#ffffff'); blades('reed',18,.35,1.1,.010,3,'#ffffff')
# ---------------------------------------------------------------- rocks
def nz(p,f,s): return bpy_noise(p*f+s)
from mathutils import noise as mn
def rock(name,seed,sub,sc):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=1); o=bpy.context.object; o.data.materials.append(m_('rock','#8f8073',.9,0,0,ROCK))
    for v in o.data.vertices: q=v.co.copy(); d=1+.55*mn.noise(q*1.1+Vector((seed,0,0)))+.22*mn.noise(q*2.7+Vector((0,seed,0)))+.08*mn.noise(q*7); c_=mn.cell(q*1.6+Vector((seed,2,0))); v.co=Vector((q.x*d*sc[0],q.y*d*sc[1],(q.z*d+.05*c_)*sc[2]))
    o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(38)); put(name,[o],ao=10,dist=.8); fresh()
rock('rock_a',1,4,(1.2,.9,.7)); rock('rock_b',5,4,(.8,.9,1.2)); rock('rock_c',9,3,(.5,.45,.32)); rock('stack',14,4,(5,4.4,9))
# ---------------------------------------------------------------- roadside furniture
MT=lambda:m_('galv','#9a9da1',.38,.9); DK=lambda:m_('dksteel','#16181d',.45,.7); CO=lambda:m_('conc','#8d8c88',.85,0,0,CONC); WD=lambda:m_('wood','#4a2f20',.75); SO=lambda:m_('stone','#8b8880',.9,0,0,ROCK)
put('railpost',[box('a',(0,0,.36),(.14,.10,.80),MT(),.012)],ao=6,dist=.5); fresh()
o=[box('a',(0,0,.45),(.09,.09,1.2),MT(),.01),box('b',(-.05,0,1.05),(.03,1.0,.42),DK(),.01)]
for i in range(3): o.append(mesh('ch',[(-.07,-.42+i*.29,.90),(-.07,-.30+i*.29,.90),(-.07,-.16+i*.29,1.05),(-.07,-.30+i*.29,1.20),(-.07,-.42+i*.29,1.20),(-.07,-.28+i*.29,1.05)],[(5,4,3,2),(5,2,1,0)],m_('chev','#ffc23a',.35,0,.35,NEON)))
put('chevron',o,ao=6); fresh()
SH=lambda:m_('shade','#ffd9a0',.6,0,1,LIT)
o=[lathe('p',[(0,-.2),(.26,-.2),(.26,.10),(.18,.16),(.11,.22),(.10,1.0),(.20,1.08),(.24,1.16),(0,1.16)],SO(),12),box('l',(0,0,1.36),(.30,.30,.36),SH(),.02)]; o[0].rotation_euler=(math.pi/2,0,0); [o.append(box('c',(sx*.17,sy*.17,1.36),(.05,.05,.40),SO(),.008)) for sx in(1,-1) for sy in(1,-1)]
r=lathe('r',[(0,1.92),(.05,1.90),(.07,1.80),(.12,1.76),(.46,1.60),(.50,1.55),(.20,1.55),(0,1.55)],SO(),4); r.rotation_euler=(math.pi/2,0,0); o.append(r); r.rotation_mode='XYZ'; put('lantern',o,ao=12,dist=.5); fresh()
o=[tobj('p',[(0,0,-.3),(0,0,3),(0,0,6.2)],[.09,.075,.055],DK(),8),box('arm',(0,.75,6.2),(.07,1.6,.07),DK(),.01),box('hd',(0,1.35,6.13),(.26,.75,.09),DK(),.02),box('lt',(0,1.35,6.075),(.20,.65,.02),m_('lamp','#ffd2a0',.5,0,1,LIT))]; put('lamp',o,ao=6); fresh()
def gantry():
    W_=8.3; o=[]; NE=m_('neonw','#ffffff',.4,0,1,NEON)
    for s in(1,-1): o+= [box('p',(0,s*W_,2.7),(.5,.42,9.4),DK(),.05),box('f',(0,s*W_,.1),(.9,.8,.5),CO(),.05),box('ln',(-.26,s*W_,3.2),(.02,.08,5.6),NE)]
    for z in(6.9,7.7): o+=[box('b',(.18,0,z),(.10,2*W_,.10),DK(),.02),box('b',(-.18,0,z),(.10,2*W_,.10),DK(),.02)]
    n=22
    for i in range(n): y=-W_+2*W_*(i+.5)/n; q=box('t',(.18,y,7.3),(.05,.05,1.05),DK()); q.rotation_euler=(.68*(1 if i%2 else -1),0,0); q2=box('t',(-.18,y,7.3),(.05,.05,1.05),DK()); q2.rotation_euler=(.68*(1 if i%2 else -1),0,0); o+=[q,q2]
    o+=[box('lb',(-.26,0,6.78),(.06,2*W_-.8,.09),NE,.01)]; put('gantry',o,ao=5,dist=1.); fresh()
gantry()
def sign(name,seed,w,h):
    r=np.random.default_rng(seed); NE=m_('neonw','#ffffff',.4,0,1,NEON); N2=m_('neon2','#ffffff',.4,0,.8,NEON); o=[box('fr',(0,0,h/2),(.42,w+.35,h+.35),DK(),.05),box('bk',(-.215,0,h/2),(.02,w+.1,h+.1),m_('sgb','#08090e',.25,.3))]; n=int(h/w/.95)
    for i in(1,-1): o.append(box('ed',(-.23,i*(w/2+.06),h/2),(.03,.035,h+.1),N2))
    for j in range(n):
        z0=(j+.5)*h/n; k=r.integers(6); u=w*.36
        S={0:[(-u,u,u,u),(-u,-u,u,-u),(-u,-u,-u,u),(u,-u,u,u)],1:[(-u,u,u,u),(0,u,0,-u),(-u,-u,u,-u),(-u,0,u,0)],2:[(-u,-u,u,u),(-u,u,u,-u)],3:[(-u,u*.9,u,u*.9),(-u,0,u,0),(-u,-u*.9,u,-u*.9),(u,0,u,-u*.9)],4:[(-u,-u,0,u),(0,u,u,-u),(-u*.5,-.1*u,u*.5,-.1*u)],5:[(-u,u,-u,-u),(-u,-u,u,-u),(0,u,0,-.3*u),(u,u,u,-u)]}[k]
        for a,b,c_,d in S: L=math.hypot(c_-a,d-b)+.06; q=box('g',(-.25,(a+c_)/2,z0+(b+d)/2),(.05,.10*w/1.6,L),NE,.015); q.rotation_euler=(-math.atan2(c_-a,d-b),0,0); o.append(q)
    for z in(h*.2,h*.8): o.append(box('mt',(.3,0,z),(.6,.12,.12),DK()))
    put(name,o); fresh()
for i,(w,h) in enumerate([(1.6,9),(1.3,6.5),(2.2,12),(1.8,5.4)]): sign(f'sign{i}',20+i,w,h)
def uvquad(name,q,uv,m): o=mesh(name,q,[(0,1,2,3)],m); u=o.data.uv_layers.new(); [setattr(u.data[i],'uv',uv[i]) for i in range(4)]; return o
o=[box('fr',(.15,0,4.2),(.3,12.6,7.6),DK(),.06),uvquad('sc',[(-.02,6,.7),(-.02,-6,.7),(-.02,-6,7.7),(-.02,6,7.7)],[(0,0),(1,0),(1,1),(0,1)],m_('screen','#ffffff',.3,0,1,SCREEN))]+[box('lg',(.4,s*4,-3),(.4,.4,8),DK(),.04) for s in(1,-1)]; put('billboard',o); fresh()
# ---------------------------------------------------------------- buildings: facade uv is in metres
def tower(name,blocks,fins=0,seed=0):
    r=np.random.default_rng(seed); FA=m_('facade','#2a2d38',.35,0,0,FAC); RF=m_('roof','#20222a',.85,0,0,CONC); NE=m_('neonw','#ffffff',.4,0,1,NEON); o=[]
    for (cx,cy,w,d,z0,z1) in blocks:
        x,y=w/2,d/2; off=r.integers(0,50)*4
        for (a,b) in (((-x,-y),(x,-y)),((x,-y),(x,y)),((x,y),(-x,y)),((-x,y),(-x,-y))): L=math.hypot(b[0]-a[0],b[1]-a[1]); o.append(uvquad('w',[(cx+a[0],cy+a[1],z0),(cx+b[0],cy+b[1],z0),(cx+b[0],cy+b[1],z1),(cx+a[0],cy+a[1],z1)],[(off,z0),(off+L,z0),(off+L,z1),(off,z1)],FA)); off+=64
        o+=[box('r',(cx,cy,z1),(w+.5,d+.5,.7),RF,.0),box('b',(cx,cy,z0+.4),(w+.6,d+.6,.8),RF)]
        for _ in range(3): o.append(box('hv',(cx+r.uniform(-x*.6,x*.6),cy+r.uniform(-y*.6,y*.6),z1+1),(r.uniform(1.5,4),r.uniform(1.5,3),r.uniform(1,2.4)),RF,.08))
        for i in range(fins):
            for s in(1,-1): o.append(box('fn',(cx+s*(x+.25),cy-y+(i+.5)*d/fins,(z0+z1)/2),(.5,.28,z1-z0),RF))
    cx,cy,w,d,z0,z1=blocks[-1]; o+=[tobj('an',[(cx,cy,z1),(cx,cy,z1+9)],[.14,.05],DK(),5),box('rl',(cx,cy,z1+9),(.3,.3,.3),m_('red','#ff2010',.4,0,1,LIT)),box('cr',(cx,cy,z1-.9),(w+.15,d+.15,.18),NE)]
    put(name,o); fresh()
tower('tower0',[(0,0,20,18,-4,46)],0,1); tower('tower1',[(0,0,24,22,-4,22),(2,0,17,16,22,74)],6,2); tower('tower2',[(0,0,16,16,-4,96)],7,3); tower('tower3',[(0,0,28,20,-4,30),(-5,0,14,14,30,58)],0,4); tower('tower4',[(0,0,18,26,-4,60),(0,3,12,14,60,84)],8,5); tower('tower5',[(0,0,26,14,-4,34)],0,6)
def villa(name,seed):
    r=np.random.default_rng(seed); W_=m_('stucco','#efe2cc',.9); RT=m_('tile','#b5573a',.8); LW=m_('lwin','#ffc98a',.5,0,1,LIT); SHT=m_('shut','#2f5d62',.7); o=[]
    for (x,y,w,d,h) in ([(0,0,9,7,5.6),(5.5,1,5,5,3.2)],[(0,0,7,7,3.4),(-5,0,5,8,6.2)])[seed%2]:
        o.append(box('w',(x,y,h/2-1),(w,d,h+2),W_,.04)); rf=mesh('r',[(x-w/2-.4,y-d/2-.4,h),(x+w/2+.4,y-d/2-.4,h),(x+w/2+.4,y+d/2+.4,h),(x-w/2-.4,y+d/2+.4,h),(x-w*.22,y,h+1.7),(x+w*.22,y,h+1.7)],[(0,1,5,4),(1,2,5),(2,3,4,5),(3,0,4),(3,2,1,0)],RT); o.append(rf); o.append(box('ev',(x,y,h-.02),(w+.9,d+.9,.14),W_,.03))
        for s in(1,-1):
            for i in range(int(w//2.2)):
                for z in np.arange(1.5,h-.8,2.6): px=x-w/2+1.3+i*2.2; o+=[box('wn',(px,y+s*(d/2+.01),z),(.9,.05,1.25),LW),box('s1',(px-.62,y+s*(d/2+.04),z),(.32,.05,1.3),SHT),box('s2',(px+.62,y+s*(d/2+.04),z),(.32,.05,1.3),SHT),box('sl',(px,y+s*(d/2+.08),z-.70),(1.2,.18,.08),W_)]
            for i in range(int(d//2.4)):
                for z in np.arange(1.5,h-.8,2.6): py=y-d/2+1.4+i*2.4; o+=[box('wn',(x+s*(w/2+.01),py,z),(.05,.9,1.25),LW),box('s1',(x+s*(w/2+.04),py-.62,z),(.05,.32,1.3),SHT),box('s2',(x+s*(w/2+.04),py+.62,z),(.05,.32,1.3),SHT)]
    o.append(box('ch',(1,1,6.6),(.6,.6,1.8),W_,.03)); put(name,o,ao=6,dist=1.6); fresh()
villa('villa0',0); villa('villa1',1)
o=[box('bs',(0,0,.1),(7.4,6.2,1.2),SO(),.05)]; [o.append(box('po',(x,y,2.2),(.26,.26,3.4),m_('red2','#8e2a1c',.6),.02)) for x in(-3,-1,1,3) for y in(-2.4,2.4)]; o+=[box('wl',(0,0,2.1),(5.6,3.9,2.8),m_('paper','#ffd9a0',.7,0,.9,LIT))]
for i in range(9): o+=[box('mu',(-2.8+i*.7,s*1.97,2.1),(.06,.05,2.8),WD()) for s in(1,-1)]
for z,sx,sy in((3.7,5.0,4.2),(5.5,3.2,2.6)): 
    n=9; V=[]
    for j in range(5): t=j/4; k=1-t; zz=z+1.5*t**1.7; V.append([(sx*(.32+.68*k),sy*(.12+.88*k),zz)]); 
    ring=lambda a,b,zz:[(-a,-b,zz+.28 if j==0 else zz),(0,-b,zz),(a,-b,zz+.28 if j==0 else zz),(a,0,zz),(a,b,zz+.28 if j==0 else zz),(0,b,zz),(-a,b,zz+.28 if j==0 else zz),(-a,0,zz)]; R=[]
    for j in range(5): a,b,zz=V[j][0]; R+=ring(a,b,zz)
    ro=recalc(mesh('rf',R,[tuple(f) for f in grid_faces(5,8,True)]+[tuple(range(7,-1,-1)),tuple(range(32,40))],m_('rooft','#2b3238',.6),40)); o.append(ro)
o.append(box('up',(0,0,5.3),(3.4,2.4,1.0),m_('paper','#ffd9a0',.7,0,.9,LIT))); put('pavilion',o,ao=8,dist=1.8); fresh()
# ---------------------------------------------------------------- landmarks
o=[lathe('t',[(0,-6),(2.6,-6),(2.5,0),(1.9,15),(2.5,15.2),(2.5,15.6),(1.5,15.7),(1.5,15.7)],[m_('lhw','#f0e8da',.7),m_('lhr','#b8402c',.7)],28,mi=[0,0,1,0,0,0,0]),lathe('g',[(1.4,15.7),(1.4,18),(0,18)],m_('lens','#fff0c0',.2,0,1,LIT),16),lathe('c',[(0,19.6),(1.8,18),(1.7,17.9),(0,17.9)],m_('lhr','#b8402c',.7),20)]; [q.__setattr__('rotation_euler',(math.pi/2,0,0)) for q in o]; put('lighthouse',o,ao=6,dist=2); fresh()
SA=m_('sail','#fff6e6',.7); HU=m_('hull','#f2efe8',.4); hull=[]
for x in np.linspace(-4,4.4,12): w=1.35*(1-abs(x/4.6)**2.6)**.7 if x>-3.9 else 1.0; hull+=[(x,-w,1.0+.04*x),(x,-w*.75,.1),(x,0,-.5),(x,w*.75,.1),(x,w,1.0+.04*x)]
o=[recalc(mesh('h',hull,[tuple(f) for f in grid_faces(12,5,True)]+[tuple(range(5)),tuple(range(55,60))],HU,50)),tobj('m',[(.4,0,1),(.4,0,11)],[.07,.04],DK(),6)]
for pts in([(.35,0,10.6),(.35,0,1.9),(-3.6,.5,1.9)],[(.5,0,9.8),(4.1,0,1.4),(.9,-.7,1.6)]): 
    a,b,c_=[np.array(q,float) for q in pts]; V=[];n=8
    for i in range(n+1): 
        for j in range(n+1): u=i/n; v=j/n*(1-0); p=a*(1-u)+(b*(1-v)+c_*v)*u; V.append(p+np.array([0,1,0])*.7*math.sin(math.pi*u)*math.sin(math.pi*v)*u)
    o.append(mesh('s',V,grid_faces(n+1,n+1),SA,80))
put('sailboat',o); fresh()
r=np.random.default_rng(4); o=[]; CC=[m_('ct%d'%i,h,.6) for i,h in enumerate(('#b5432c','#2c5d86','#d9a23a','#4a7a58','#8c8f96','#7a3a5c'))]; HB=m_('hb','#20304a',.5)
hull=[]; 
for x in np.linspace(-60,66,20): w=9*(1-max(0,(x-35)/31)**2)**.8 if x<65.9 else .3; hull+=[(x,-w,7+max(0,x-40)*.1),(x,-w*.92,0),(x,0,-3),(x,w*.92,0),(x,w,7+max(0,x-40)*.1)]
o.append(recalc(mesh('h',hull,[tuple(f) for f in grid_faces(20,5,True)]+[tuple(range(5)),tuple(range(95,100))],HB,30))); o.append(box('br',(-48,0,15),(9,16,17),HU,.2)); [o.append(box('bw',(-48,0,12+i*3),(9.1,15,.9),SH())) for i in range(4)]
for x in range(9):
    for y in range(6):
        for z in range(r.integers(1,5)): o.append(box('c',(-36+x*8.6,-6.6+y*2.65,8.4+z*2.7),(8.1,2.5,2.6),CC[r.integers(6)]))
put('ship',o); fresh()
o=[]; CR=m_('crane','#c8452a',.55); 
for sx in(9,-9):
    for sy in(7,-7): o.append(box('l',(sx,sy,20),(1.4,1.4,44),CR))
    o.append(box('x',(sx,0,14),(1.2,14,1.2),CR)); o.append(box('x',(sx,0,40),(1.2,14,1.2),CR))
o+=[box('bm',(14,s*3,43),(78,1.1,1.8),CR) for s in(1,-1)]+[box('a',(0,0,55),(1.4,1.4,24),CR),box('cb',(20,0,40),(4,3,3),SH()),box('rl',(0,0,67.4),(.9,.9,.9),m_('red','#ff2010',.4,0,1,LIT))]
for x in(48,-20): L=math.hypot(x,23); q=box('st',(x/2,0,55.5),(L,.35,.35),CR); q.rotation_euler=(0,math.atan2(23,x) if x>0 else -math.atan2(23,-x),0); o.append(q)
put('crane',o); fresh()
def pylon():
    ST=m_('pyl','#c9c6bf',.55); NE=m_('neonw','#ffffff',.4,0,1,NEON); o=[]
    for s in(1,-1):
        v=[]
        for z,y,a,b in((-34,10.5,2.6,2.2),(-2,9.6,2.2,1.8),(30,8.2,1.9,1.5),(62,1.4,1.7,1.3)): v+=[(-a,s*y-b,z),(a,s*y-b,z),(a,s*y+b,z),(-a,s*y+b,z)]
        o.append(bevel(recalc(mesh('l',v,[tuple(f) for f in grid_faces(4,4,True)]+[(0,1,2,3),(12,13,14,15)],ST)),.18)); 
        L=math.hypot(32,1.5); q=box('ln',(-2.05,s*8.9,14),(.08,.22,30),NE); q.rotation_euler=(s*math.atan2(1.4,32),0,0); o.append(q)
    o+=[box('b1',(0,0,-4),(3,20,3),ST,.15),box('b2',(0,0,32),(2.4,15,2.2),ST,.15),box('tp',(0,0,65),(3.2,4.4,9),ST,.3),box('rl',(0,0,70.5),(.8,.8,1.2),m_('red','#ff2010',.4,0,1,LIT))]; put('pylon',o,ao=5,dist=4); fresh()
pylon()
o=[box('c',(0,0,-10),(2.6,2.6,20),CO(),.2),box('h',(0,0,-1.6),(3,11,1.6),CO(),.25)]; put('pillar',o,ao=5,dist=3); fresh()
# tunnel portal: retaining wall with an arched opening
def portal():
    R=8.3; ih=1.4; n=30; a=np.linspace(0,math.pi,n); inner=[(R,-.5),(R,ih)]+[(R*math.cos(t),ih+(R-.9)*math.sin(t)) for t in a[1:-1]]+[(-R,ih),(-R,-.5)]; outer=[(26,-.5),(26,9)]+[(26-52*(i/(n-3)),16.5-7.5*abs(1-2*i/(n-3))**2) for i in range(n-2)]+[(-26,9),(-26,-.5)]; o=[]
    N=len(inner); f0=[(0,p[0],p[1]) for p in inner]+[(0,p[0],p[1]) for p in outer]; V=np.array(f0+[(3.,)+tuple(p[1:]) for p in f0]); F=[(i,i+1,N+i+1,N+i) for i in range(N-1)]; F+= [tuple(q+2*N for q in f[::-1]) for f in F]+[(i,i+2*N,i+1+2*N,i+1) for i in range(N-1)]+[(N+i,N+i+1,N+i+1+2*N,N+i+2*N) for i in range(N-1)]; w=recalc(mesh('w',V,F,SO(),30)); o.append(w)
    for i in range(N-1):
        p,q=inner[i],inner[i+1]; L=math.hypot(q[0]-p[0],q[1]-p[1]); 
        if L<.05: continue
        b=box('v',(-.25,(p[0]+q[0])/2*1.045,(p[1]+q[1])/2+.25),(.6,.8,L*1.02),CO(),.05); b.rotation_euler=(-math.atan2(q[0]-p[0],q[1]-p[1]),0,0); o.append(b)
    o.append(box('cp',(-.2,0,16.7),(4,20,.6),CO(),.08)); o.append(box('ln',(-.45,0,11.2),(.1,6,.14),m_('neonw','#ffffff',.4,0,1,NEON))); put('portal',o,ao=6,dist=2.5); fresh()
portal()
# clip post, ember, far mountains
o=[lathe('b',[(0,-.1),(.20,-.1),(.20,.10),(.08,.16),(.05,.2),(.05,1.5),(0,1.5)],DK(),14),lathe('r1',[(.055,.55),(.085,.56),(.085,.74),(.055,.75)],m_('neonw','#ffffff',.4,0,1,NEON),16),lathe('r2',[(.055,.95),(.085,.96),(.085,1.14),(.055,1.15)],m_('neonw','#ffffff',.4,0,1,NEON),16),lathe('tp',[(0,1.78),(.10,1.70),(.13,1.6),(.10,1.5),(0,1.5)],m_('neonw','#ffffff',.4,0,1,NEON),16)]; [q.__setattr__('rotation_euler',(math.pi/2,0,0)) for q in o]; put('clippost',o); fresh()
def mount(name,seed,lx,ly,h,rough_):
    u=np.linspace(-1,1,72); V=[]
    for a in u:
        for b in u: r_=max(0,1-a*a-b*b); q=Vector((a*3+seed,b*3,seed)); n=mn.fractal(q,1.,2.1,5)*.5+.5; rg=1-abs(mn.fractal(q*.9+Vector((4,1,0)),1.,2.,4)); V.append((a*lx,b*ly,-8+(r_**.75)*h*(.25+.55*n+rough_*rg**2)))
    o=mesh('m',V,grid_faces(72,72)[:,::-1].copy(),m_('mountain','#7a6a5c',.95,0,0,TERR),50); recalc(o); put(name,[o]); fresh()
mount('mount0',3,260,170,120,.35); mount('mount1',8,420,260,230,.6); mount('mount2',13,200,240,70,.2)
# ---------------------------------------------------------------- write
with open(OUT,'wb') as f:
    vb=b''.join(q[1] for q in PACK); f.write(b'AGP2'+struct.pack('<III',len(PACK),len(vb),0))
    for n,v,i,lo,hi in PACK: f.write(n.encode().ljust(16,b'\0')+struct.pack('<II6f',len(v)//32,len(i)//4,*lo,*hi))
    f.write(vb); [f.write(q[2]) for q in PACK]
print('PACK',len(PACK),'meshes',os.path.getsize(OUT)//1024,'KB')
