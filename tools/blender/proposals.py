"""Four art-direction key frames sharing one car, road and chase camera. Usage: proposals.py <A|B|C|D> out.png [w h spp]"""
import sys
from kit import *; import car
exec(open(__file__.replace('proposals.py','setup.py')).read())
A=sys.argv[sys.argv.index('--')+1:]; which,out=A[0],A[1]; W,H,SPP=[int(q) for q in (A[2:5] or (1920,1080,160))]
rng=np.random.default_rng(7); reset()
# ---------- road centreline: integrate curvature ----------
S=np.arange(-40,620,1.5)
def road(kk,zz):
    k=np.array([interp(kk,s) for s in S]); th=np.cumsum(k)*1.5; i0=np.argmin(abs(S)); th-=th[i0]
    x=np.cumsum(np.cos(th))*1.5; y=np.cumsum(np.sin(th))*1.5; x-=x[i0]; y-=y[i0]; z=np.array([interp(zz,s) for s in S]); return np.stack([x,y,z],1),th
def strip(name,prof,m,s0=-40,s1=620,smooth=40,mi=None,step=1,closed=False):
    """prof: [(lateral,+left, height)] swept along the road"""
    q=np.where((S>=s0)&(S<=s1))[0][::step]; pr=np.array(prof,float); c=P[q]; n=np.stack([-np.sin(T[q]),np.cos(T[q])],1)
    v=np.zeros((len(q),len(pr),3)); v[...,:2]=c[:,None,:2]+n[:,None]*pr[None,:,:1]; v[...,2]=c[:,None,2]+pr[None,:,1]
    f=grid_faces(len(q),len(pr),closed); k=f.shape[0]//(len(q)-1)
    return mesh(name,v.reshape(-1,3),f[:,::-1].copy(),m,smooth,mi=None if mi is None else np.tile(mi,len(q)-1))
def at(s,lat,h=0):
    i=np.interp(s,S,np.arange(len(S))); g=lambda a:np.interp(i,np.arange(len(S)),a); t=g(T); return np.array([g(P[:,0])-math.sin(t)*lat,g(P[:,1])+math.cos(t)*lat,g(P[:,2])+h]),t
def dash(m,lat=0,w=.13,L=4,gap=6,s0=-38,s1=400,h=.012):
    v=[];f=[]
    for s in np.arange(s0,s1,L+gap):
        for ds in np.linspace(0,L,4)[:-1]:
            b=len(v)
            for a,l in((ds,-w/2),(ds,w/2),(ds+L/3,w/2),(ds+L/3,-w/2)): v.append(at(s+a,lat+l,h)[0])
            f.append((b+3,b+2,b+1,b))
    mesh('dash',v,f,m)
def inst(src,loc,rz=0,sc=1,rot=None):
    o=link(bpy.data.objects.new('i',src.data if hasattr(src,'data') else src)); o.location=loc; o.rotation_euler=rot or (0,0,rz); o.scale=sc if hasattr(sc,'__len__') else (sc,)*3; return o
def noise2(x,y,f,seed=0,oct=5):
    """value noise fbm"""
    r=np.random.default_rng(seed).random((256,256)); o=0;a=.5;x=x*f;y=y*f
    for _ in range(oct):
        xi,yi=np.floor(x).astype(int),np.floor(y).astype(int); u,v=x-xi,y-yi; u=u*u*(3-2*u); v=v*v*(3-2*v); g=lambda i,j:r[(xi+i)%256,(yi+j)%256]
        o=o+a*((g(0,0)*(1-u)+g(1,0)*u)*(1-v)+(g(0,1)*(1-u)+g(1,1)*u)*v); a*=.5; x=x*2+17.3; y=y*2+9.1
    return o
def smoke(col=(1,1,1),dens=1.2,emit=None,puffs=26,scale=1.):
    """drift smoke: soft volumetric puffs trailing the rear tyres, widening with age"""
    m=bpy.data.materials.new('smk'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); N=nt.nodes.new; L=nt.links.new
    o=N('ShaderNodeOutputMaterial'); v=N('ShaderNodeVolumePrincipled'); v.inputs['Color'].default_value=(*col,1); v.inputs['Anisotropy'].default_value=.35; tc=N('ShaderNodeTexCoord'); geo=N('ShaderNodeNewGeometry'); ln=N('ShaderNodeVectorMath'); ln.operation='LENGTH'; L(tc.outputs['Object'],ln.inputs[0])
    n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1.9; n.inputs['Detail'].default_value=5; L(geo.outputs['Position'],n.inputs['Vector'])
    a=N('ShaderNodeMath'); a.operation='MULTIPLY_ADD'; L(n.outputs[0],a.inputs[0]); a.inputs[1].default_value=2.3; a.inputs[2].default_value=-.55; b=N('ShaderNodeMath'); b.operation='SUBTRACT'; L(a.outputs[0],b.inputs[0]); L(ln.outputs['Value'],b.inputs[1])
    c=N('ShaderNodeMath'); c.operation='MULTIPLY'; L(b.outputs[0],c.inputs[0]); c.inputs[1].default_value=dens*4; c.use_clamp=False; d=N('ShaderNodeMath'); d.operation='MAXIMUM'; L(c.outputs[0],d.inputs[0]); d.inputs[1].default_value=0
    L(d.outputs[0],v.inputs['Density']); L(v.outputs[0],o.inputs['Volume'])
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=1); b0=bpy.context.object; b0.data.materials.append(m); b0.location=(0,0,-500)
    for i in range(puffs):
        t=i/puffs
        for side in(0,1):
            r=(.35+2.0*t**.8)*scale; base,_=at(CARS-1.1-10*t,CARLAT-(.95 if side else -.35)*(1-t*.3)-1.0-2.0*t+rng.normal(0,.15),r*.62)
            inst(b0,base+rng.normal(0,.12,3),rng.random()*6,(r*1.15,r,r*.8))
def skids(m):
    for d in(-.75,.75):
        v=[];f=[]
        for i,s in enumerate(np.linspace(CARS-1.0,-39,40)):
            t=(CARS-1.0-s)/38; l=CARLAT-.6+d*.9-1.1*t-1.2*t*t
            for w in(-.12,.12): v.append(at(s,l+w,.009)[0])
        for i in range(39): f.append((2*i,2*i+1,2*i+3,2*i+2))
        mesh('skid',v,f,m)
CARS,CARLAT=2.,.2
def place_car(yaw=34,**k):
    c=car.build(steer=math.radians(-24),**k); p,t=at(CARS,CARLAT); c.location=p; c.rotation_mode='ZYX'; c.rotation_euler=(math.radians(2.2),math.radians(-1),t+math.radians(yaw)); return c
def sky_grad(stops,sun_dir=None,glow=None,gs=0,strength=1,clouds=None):
    """art-directed gradient sky by elevation, sun-side glow and streaked clouds"""
    w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; nt=w.node_tree; N=nt.nodes.new; L=nt.links.new; bg=next(n for n in nt.nodes if n.type=='BACKGROUND')
    tc=N('ShaderNodeTexCoord'); sp=N('ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'],sp.inputs[0]); mr=N('ShaderNodeMapRange'); L(sp.outputs[2],mr.inputs[0]); mr.inputs[1].default_value=-.1; mr.inputs[2].default_value=.9
    r=N('ShaderNodeValToRGB'); L(mr.outputs[0],r.inputs[0]); e=r.color_ramp.elements
    while len(e)<len(stops): e.new(.5)
    for i,(p,c) in enumerate(stops): e[i].position=(p+.1)/1.0; e[i].color=(*srgb(c),1)
    col=r.outputs[0]
    def mth(op,a,b): m=N('ShaderNodeMath'); m.operation=op; [L(q,m.inputs[i]) if hasattr(q,'links') else setattr(m.inputs[i],'default_value',q) for i,q in enumerate((a,b))]; return m.outputs[0]
    def mix(f,a,b,bt='MIX'):
        m=N('ShaderNodeMix'); m.data_type='RGBA'; m.blend_type=bt; m.clamp_factor=False; I=[s for s in m.inputs if s.type=='RGBA']
        L(f,m.inputs[0]) if hasattr(f,'links') else setattr(m.inputs[0],'default_value',f)
        for s,q in zip(I,(a,b)): L(q,s) if hasattr(q,'links') else setattr(s,'default_value',(*q,1))
        return next(s for s in m.outputs if s.type=='RGBA')
    if sun_dir is not None:
        d=N('ShaderNodeVectorMath'); d.operation='DOT_PRODUCT'; L(tc.outputs['Generated'],d.inputs[0]); d.inputs[1].default_value=Vector(sun_dir).normalized(); dt=mth('MAXIMUM',d.outputs['Value'],0)
    if clouds:
        mp=N('ShaderNodeMapping'); L(tc.outputs['Generated'],mp.inputs[0]); mp.inputs['Scale'].default_value=clouds['scale']; n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=clouds.get('s',1.6); n.inputs['Detail'].default_value=9; n.inputs['Roughness'].default_value=.58; n.inputs['Distortion'].default_value=.35; L(mp.outputs[0],n.inputs['Vector'])
        cm=N('ShaderNodeMapRange'); L(n.outputs[0],cm.inputs[0]); cm.inputs[1].default_value=clouds['lo']; cm.inputs[2].default_value=clouds['hi']; cc=mix(mth('POWER',dt,3),srgb(clouds['shade']),srgb(clouds['lit'])) if sun_dir is not None else srgb(clouds['lit']); f=mth('MULTIPLY',cm.outputs[0],clouds.get('a',.85)); col=mix(f,col,cc)
    if glow:
        for pw,am in((6,.35),(40,.9),(400,3)): col=mix(mth('MULTIPLY',mth('POWER',dt,pw),am*gs),col,srgb(glow),'ADD')
    L(col,bg.inputs[0]); bg.inputs[1].default_value=strength
def haze(dens,col,size=(900,900,60),c=(300,0,28),g=.6,fall=None):
    o=box('haze',c,size,None); m=bpy.data.materials.new('hz'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); N=nt.nodes.new; v=N('ShaderNodeVolumeScatter'); v.inputs['Color'].default_value=(*col,1); v.inputs['Density'].default_value=dens; v.inputs['Anisotropy'].default_value=g; O=N('ShaderNodeOutputMaterial'); nt.links.new(v.outputs[0],O.inputs['Volume']); o.data.materials.append(m)
def tris_cloud(cent,rad,n,size,flat=.6):
    """n leaf quads spread over ellipsoid shells around each centre"""
    V=[];
    for c,r in zip(cent,rad):
        d=rng.normal(size=(n,3)); d/=np.linalg.norm(d,axis=1)[:,None]; p=c+d*np.array([r,r,r*flat])*rng.uniform(.55,1.05,(n,1)); a=rng.normal(size=(n,3)); a/=np.linalg.norm(a,axis=1)[:,None]; b=np.cross(a,d); b/=np.linalg.norm(b,axis=1)[:,None]+1e-6; s=size*rng.uniform(.6,1.3,(n,1)); V.append(np.stack([p-a*s,p+b*s*.42,p+a*s,p-b*s*.42],1))
    v=np.concatenate(V).reshape(-1,3); return v,np.arange(len(v)).reshape(-1,4)
def tube(pts,rads,n=9):
    pts=np.array(pts,float); a=np.linspace(0,2*np.pi,n,endpoint=False); v=np.stack([p+np.stack([np.cos(a)*r,np.sin(a)*r,0*a],1) for p,r in zip(pts,rads)]).reshape(-1,3); return v,grid_faces(len(pts),n,True)
def guardrail(lat,sg,m,post,s0=-40,s1=420):
    pr=[(0,.42),(.05,.47),(.05,.53),(.0,.58),(.05,.63),(.05,.70),(0,.75)]; strip('rail',[(lat+sg*-p[0],p[1]) for p in pr],m,s0,s1,60)
    b=box('post',(0,0,-99),(.12,.12,.8),post,.01)
    for s in np.arange(s0,s1,3.): p,t=at(s,lat+sg*.09,.38); inst(b,p,t)

# ==================================================================
def scene_A():
    """AFTERGLOW: cliff road into the sunset, stylised realism"""
    global P,T; P,T=road([(-40,0),(-10,.004),(25,.011),(70,.004),(110,-.010),(180,-.006),(240,.008),(330,.002),(620,-.003)],[(-40,-.6),(0,0),(120,4.2),(260,7),(400,5),(620,9)])
    sd=Vector((1,-.02,.135)).normalized()
    sky_grad([(-.1,'#c8663a'),(0,'#ffb067'),(.06,'#ff9a5c'),(.16,'#e58a78'),(.34,'#8b86ad'),(.62,'#4a6399'),(.9,'#2f4a83')],sd,'#ffb45c',.5,.95,dict(scale=(1,1,5.5),lo=.50,hi=.72,lit='#ffd9a0',shade='#b06a78',a=.8))
    sun(-sd,13,(1,.60,.27),.7)
    dsc=lathe('sd',[(0,0),(95,0)],mat('sdm','#ffd890',emit='#ffc46a',es=40),64); dsc.location=sd*6000; dsc.rotation_euler=(0,0,-math.pi/2+math.atan2(sd.y,sd.x)); dsc.visible_shadow=False; dsc.visible_diffuse=False
    AS=mat('asphalt','#3a383a',.62,bump=.35,bscale=60,var=.22,vscale=.6); LN=mat('line','#e8e2d2',.6,var=.12,vscale=30); YE=mat('yl','#e09a2a',.6)
    strip('road',[(-5,0),(0,.05),(5,0)],AS); 
    for l in(-4.55,4.55): strip('ln',[(l-.08,.014),(l+.08,.014)],LN)
    dash(YE)
    MT=mat('steel','#9a9691',.35,.9); PO=mat('post','#6d6a66',.6,.4); guardrail(-5.6,-1,MT,PO)
    ST=mat('stone','#8d7a68',.85,bump=.6,bscale=5,var=.3,vscale=1.5)
    # left: cut rock face and grassy hill, right: drop to sea
    q=S[::2]; lat=np.concatenate([np.linspace(5,9,9),np.linspace(10,90,60)]); X,Y=np.meshgrid(np.arange(len(q)),lat,indexing='ij'); s=q[X]; c=np.array([at(a,0)[0] for a in q]); th=np.array([at(a,0)[1] for a in q])
    wx=c[X,0]-np.sin(th)[X]*Y; wy=c[X,1]+np.cos(th)[X]*Y; n=noise2(wx,wy,.035,3); n2=noise2(wx,wy,.3,4); rise=np.clip((Y-6.2)/4.5,0,1); ledge=np.interp(s,[-40,-5,22,60,120,200,330,620],[1.2,1.4,3.4,6.5,4.5,8,6,9])
    z=c[X,2]-.08+rise**1.3*ledge*(.6+.9*n)+np.clip(Y-11,0,99)*.36*(.5+n)+(n2-.5)*1.1*rise
    TE=bpy.data.materials.new('ter'); TE.use_nodes=True; nt=TE.node_tree; N=nt.nodes.new; L=nt.links.new; b=next(k for k in nt.nodes if k.type=='BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value=.95; g=N('ShaderNodeNewGeometry'); sp=N('ShaderNodeSeparateXYZ'); L(g.outputs['Normal'],sp.inputs[0]); no=N('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=.9; no.inputs['Detail'].default_value=10; L(g.outputs['Position'],no.inputs['Vector'])
    ad=N('ShaderNodeMath'); ad.operation='MULTIPLY_ADD'; L(no.outputs[0],ad.inputs[0]); ad.inputs[1].default_value=.5; L(sp.outputs[2],ad.inputs[2]); r=N('ShaderNodeValToRGB'); L(ad.outputs[0],r.inputs[0]); e=r.color_ramp.elements; e[0].position=.55;e[0].color=(*srgb('#6d5647'),1);e[1].position=1.12 if False else 1.;e[1].color=(*srgb('#7d7a34'),1); x=e.new(.82);x.color=(*srgb('#9c7c55'),1); L(r.outputs[0],b.inputs['Base Color']); bp=N('ShaderNodeBump'); bp.inputs['Strength'].default_value=.9; bp.inputs['Distance'].default_value=.35; L(no.outputs[0],bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal'])
    mesh('hill',np.stack([wx,wy,z],-1).reshape(-1,3),grid_faces(len(q),len(lat)),TE,60)
    lat=-np.concatenate([np.linspace(5,7,5),np.linspace(7.6,60,44)]); X,Y=np.meshgrid(np.arange(len(q)),lat,indexing='ij'); wx2=c[X,0]-np.sin(th)[X]*Y; wy2=c[X,1]+np.cos(th)[X]*Y; n=noise2(wx2,wy2,.06,8); n2=noise2(wx2,wy2,.35,9); d=np.clip(-Y-6.2,0,99); z2=c[X,2]-.08-np.minimum(d*1.15*(.5+n),34)-(n2-.4)*np.clip(d,0,3)*1.2
    mesh('cliff',np.stack([wx2,wy2,z2],-1).reshape(-1,3),grid_faces(len(q),len(lat))[:,::-1].copy(),TE,60)
    sea=mat('sea','#0c3a4a',.09,bump=.55,bscale=.22); mesh('sea',[(-3000,-9000,-24),(12000,-9000,-24),(12000,9000,-24),(-3000,9000,-24)],[(0,1,2,3)],sea)
    # headlands
    HM=mat('hd','#6b5560',.95,var=.2,vscale=.02)
    for i,(x0,y0,lx,ly,h) in enumerate([(900,260,420,240,120),(1500,-240,620,200,110),(2300,420,900,420,300),(3300,-700,900,260,190)]):
        u=np.linspace(-1,1,90); U,V=np.meshgrid(u,u,indexing='ij'); hh=np.clip(1-U**2-V**2,0,1)**.7*(.35+1.1*noise2(U*3+i*9,V*3,1.2,20+i)); mesh('hd',np.stack([x0+U*lx,y0+V*ly,-26+hh*h],-1).reshape(-1,3),grid_faces(90,90),HM,60)
    # stone pines
    BK=mat('bark','#5b4236',.95,bump=.6,bscale=14); LF=[mat('nd'+str(i),cc,.6,sss=.35) for i,cc in enumerate(('#4c6a2c','#5e7430','#3c5a2e'))]; pines=[]
    for k in range(4):
        h=rng.uniform(7,10); lean=rng.normal(0,.9,2); t=np.linspace(0,1,9); pts=np.stack([lean[0]*t**2+.15*np.sin(t*5+k),lean[1]*t**2,h*t],1); v,f=tube(pts,.27*(1-t*.62)); V=[v];F=[f];nv=len(v); cen=[];rad=[]
        for j in range(15):
            a=j*2.4; R=3.3*math.sqrt((j+.5)/15); top=pts[-1]+np.array([math.cos(a)*R,math.sin(a)*R,.9-.09*R*R+rng.normal(0,.15)]); cen.append(top); rad.append(rng.uniform(.95,1.35)); b0=pts[6]+(pts[-1]-pts[6])*rng.random(); v,f=tube([b0,(b0+top)/2+[0,0,-.25],top],[.10,.07,.03],6); V.append(v);F.append(f+nv);nv+=len(v)
        v,f=tris_cloud(cen,rad,1500,.15,.55); mi=[0]*sum(len(q) for q in F)+list(1+rng.integers(0,3,len(f))); V.append(v);F.append(f+nv); o=mesh('pine',np.concatenate(V),np.concatenate(F),[BK]+LF,mi=mi); o.location=(0,0,-900); pines.append(o)
    def hillz(s_,l_): i=np.argmin(abs(q-s_)); j=np.argmin(abs(np.concatenate([np.linspace(5,9,9),np.linspace(10,90,60)])-l_)); return wx[i,j],wy[i,j],z[i,j]
    for s_,l_,sc in [(19,8.6,.95),(33,10.5,1.1),(46,8.8,.9),(58,13,1.2),(74,9.5,1.05),(92,11,1.),(108,9,1.1),(128,12,1.1),(150,9.5,1.),(172,13,1.2),(200,10,1.),(230,12,1.1),(260,10,1.)]+[(rng.uniform(10,330),rng.uniform(16,75),rng.uniform(.8,1.3)) for _ in range(75)]:
        x,y,zz_=hillz(s_,l_); inst(pines[rng.integers(4)],(x,y,zz_-.3),rng.random()*6.28,sc)
    for s_ in (64,83,121,143,190,215): p,t=at(s_,-7.4,-1.2); inst(pines[rng.integers(4)],p,rng.random()*6,rng.uniform(.7,.95))
    # grass: one mesh of bent blades
    n_=240000; si=rng.random(n_)**1.8*150-14; side=rng.random(n_)<.72; la=np.where(side,5.25+rng.random(n_)**1.7*16,-5.25-rng.random(n_)*1.6)
    ii=np.clip(((si-q[0])/(q[1]-q[0])),0,len(q)-2); a=ii.astype(int); fr=ii-a
    LL=np.concatenate([np.linspace(5,9,9),np.linspace(10,90,60)]); jj=np.interp(np.abs(la),LL,np.arange(len(LL))); b_=np.minimum(jj.astype(int),len(LL)-2); fj=jj-b_
    def bl(G): return (G[a,b_]*(1-fr)*(1-fj)+G[a+1,b_]*fr*(1-fj)+G[a,b_+1]*(1-fr)*fj+G[a+1,b_+1]*fr*fj)
    cx=np.interp(si,q,c[:,0]);cy=np.interp(si,q,c[:,1]);cz=np.interp(si,q,c[:,2]);ct=np.interp(si,q,th)
    gx=np.where(side,bl(wx),cx-np.sin(ct)*la); gy=np.where(side,bl(wy),cy+np.cos(ct)*la); gz=np.where(side,bl(z),cz-.1)
    keep=noise2(gx,gy,.5,31)>.40; gx,gy,gz=gx[keep],gy[keep],gz[keep]; n_=len(gx); h=rng.uniform(.10,.36,n_)*(.5+noise2(gx,gy,.2,5)); an=rng.random(n_)*6.28; w=.011+.006*rng.random(n_); lx,ly=np.cos(an),np.sin(an); bx,by=rng.normal(.1,.14,n_),rng.normal(0,.14,n_)
    v=np.stack([np.stack([gx-lx*w,gy-ly*w,gz-.03],1),np.stack([gx+lx*w,gy+ly*w,gz-.03],1),np.stack([gx+bx*.4+lx*w*.7,gy+by*.4+ly*w*.7,gz+h*.6],1),np.stack([gx+bx,gy+by,gz+h],1)],1).reshape(-1,3)
    GR=[mat('g%d'%i,cc,.7,sss=.3) for i,cc in enumerate(('#a8933f','#8d8a38','#c4a04c'))]; mesh('grass',v,np.arange(len(v)).reshape(-1,4),GR,mi=rng.integers(0,3,n_))
    place_car(paint='#ece8df',rim='#c99a4e'); skids(mat('sk','#161414',.8)); smoke((1,.93,.86),.55)
    haze(.00026,(1,.80,.62),(2600,1800,130),(1200,0,30),.72)
    camera((-7.0,1.3,2.25),(9,.2,1.55),25,4.0,7.6,math.radians(-2)); area((-9,-3,5),(1,0,.6),320,(.55,.70,1),6); return dict(exp=.3)

def tower(w,d,h,mats,seed,win=(1.15,2.5)):
    r=np.random.default_rng(seed); V=[];F=[];M=[]
    def quad(a,b,c,d_,m): V.extend([a,b,c,d_]); F.append([len(V)-4,len(V)-3,len(V)-2,len(V)-1]); M.append(m)
    x,y=w/2,d/2
    for (ax,ay),(bx,by) in (((-x,-y),(x,-y)),((x,-y),(x,y)),((x,y),(-x,y)),((-x,y),(-x,-y))):
        quad((ax,ay,0),(bx,by,0),(bx,by,h),(ax,ay,h),0); L=math.hypot(bx-ax,by-ay); ux,uy=(bx-ax)/L,(by-ay)/L; nx,ny=uy,-ux; nc=int(L/win[0]); nr=int(h/win[1]); floor=r.random(nr)
        for i in range(nr):
            for j in range(nc):
                on=r.random()<(.5 if floor[i]>.72 else .13); 
                u0=(j+.12)*L/nc; u1=(j+.88)*L/nc; z0=(i+.25)*h/nr; z1=(i+.8)*h/nr; o=.06; quad((ax+ux*u0+nx*o,ay+uy*u0+ny*o,z0),(ax+ux*u1+nx*o,ay+uy*u1+ny*o,z0),(ax+ux*u1+nx*o,ay+uy*u1+ny*o,z1),(ax+ux*u0+nx*o,ay+uy*u0+ny*o,z1),(2+int(r.random()<.35)) if on else 1)
    quad((-x,-y,h),(x,-y,h),(x,y,h),(-x,y,h),0); o=mesh('tw',np.array(V),np.array(F),mats,mi=M); o.location=(0,0,-900); return o
def scene_B():
    """WET NEON: elevated expressway through a rain-soaked megacity"""
    global P,T; P,T=road([(-40,.001),(0,.006),(40,.011),(90,.002),(140,-.009),(220,-.004),(300,.007),(620,0)],[(-40,0),(80,0),(200,5),(400,2),(620,8)])
    sky_grad([(-.1,'#1b1230'),(0,'#7a2f6e'),(.10,'#3a2560'),(.35,'#0b0f22'),(.9,'#05070f')],strength=.55)
    AS=bpy.data.materials.new('wet'); AS.use_nodes=True; nt=AS.node_tree; N=nt.nodes.new; L=nt.links.new; b=next(k for k in nt.nodes if k.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(.012,.012,.015,1); g=N('ShaderNodeNewGeometry'); no=N('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=.33; no.inputs['Detail'].default_value=5; L(g.outputs['Position'],no.inputs['Vector']); mr=N('ShaderNodeMapRange'); L(no.outputs[0],mr.inputs[0]); mr.inputs[1].default_value=.42; mr.inputs[2].default_value=.62; mr.inputs[3].default_value=.035; mr.inputs[4].default_value=.34; L(mr.outputs[0],b.inputs['Roughness']); n2=N('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=55; L(g.outputs['Position'],n2.inputs['Vector']); bp=N('ShaderNodeBump'); bp.inputs['Distance'].default_value=.006; L(mr.outputs[0],bp.inputs['Strength']); L(n2.outputs[0],bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal'])
    strip('road',[(-6.2,0),(0,.04),(6.2,0)],AS); LN=mat('line','#c9ccd2',.25)
    for l in(-5.4,5.4): strip('ln',[(l-.08,.012),(l+.08,.012)],LN)
    dash(LN,-1.8); dash(LN,1.8)
    CO=mat('conc','#4a4b55',.45,bump=.3,bscale=8,var=.2); CY=mat('cy','#30e8ff',emit='#18d2ff',es=16); MG=mat('mg','#ff2b86',emit='#ff1f78',es=16); OR=mat('or','#ff9a3a',emit='#ff8a28',es=22); WW=mat('ww','#e8f0ff',emit='#cfe2ff',es=9)
    for sg,m in((1,MG),(-1,CY)):
        strip('wall',[(sg*q,h) for q,h in((6.2,0),(6.25,.25),(6.45,.95),(6.75,.95),(6.75,-1.8),(6.2,-1.8))][::sg],CO,smooth=30); strip('led',[(sg*6.20,.60),(sg*6.24,.72)][::sg],m)
    DK=mat('dkm','#14151c',.5,.6); 
    for i,s_ in enumerate(np.arange(24,420,38)):   # gantries: portal frames with light bars
        p,t=at(s_,0); m=(OR,CY,MG)[i%3]
        for k in(-7.1,7.1): o=box('gp',(0,0,0),(.45,.45,8),DK,.04); q_,_=at(s_,k,3); o.location=q_; o.rotation_euler=(0,0,t)
        o=box('gb',(0,0,0),(.6,14.6,.55),DK,.05); o.location=p+[0,0,7]; o.rotation_euler=(0,0,t); o=box('gl',(0,0,0),(.12,13.2,.10),m); o.location=p+[-.32*math.cos(t),-.32*math.sin(t),6.72]; o.rotation_euler=(0,0,t)
    for s_ in np.arange(8,420,19):
        p,t=at(s_,6.9,3.6); o=box('lp',(0,0,0),(.10,.10,6),DK); o.location=p; o.rotation_euler=(0,0,t); p,t=at(s_,6.0,6.6); o=box('lh',(0,0,0),(.24,1.9,.07),OR); o.location=p; o.rotation_euler=(0,0,t)
    BD=mat('bd','#12131c',.35,.2); BW=mat('bw','#0a0c14',.08); W1=mat('w1','#ffd9a0',emit='#ffbf78',es=5); W2=mat('w2','#9fd8ff',emit='#7cc4ff',es=4); tw=[tower(rng.uniform(13,24),rng.uniform(13,24),rng.uniform(38,95),[BD,BW,W1,W2],i) for i in range(8)]
    signs=[CY,MG,OR,WW,mat('vi','#8a4bff',emit='#7a35ff',es=14),mat('gr','#3dffb0',emit='#22f59a',es=10)]
    for s_ in np.arange(8,600,17):
        for sg in(1,-1):
            l=sg*rng.uniform(30,44); k=rng.integers(8); p,t=at(s_+rng.uniform(-4,4),l); o=inst(tw[k],(p[0],p[1],-32),t+rng.normal(0,.05)); 
            for _ in range(rng.integers(1,4)):   # abstract vertical signs, no lettering
                m=signs[rng.integers(6)]; hh=rng.uniform(5,15); p2,_=at(s_+rng.uniform(-8,8),sg*rng.uniform(10.5,19),rng.uniform(3,20)); wd=rng.uniform(1.,2.2); fr=box('sf',(0,0,0),(.4,wd+.3,hh+.3),DK,.05); fr.location=p2; fr.rotation_euler=(0,0,t); n=int(hh/wd/.9)
                for j in range(n):
                    kind=rng.integers(4); z0=p2[2]-hh/2+(j+.5)*hh/n; 
                    for a,c_,d_ in ([(0,wd*.7,.14)],[(-.22,wd*.7,.12),(.22,wd*.7,.12)],[(0,wd*.18,wd*.7)],[(0,wd*.6,wd*.6)])[kind]: b_=box('sg',(0,0,0),(.1,c_,d_),m); b_.location=(p2[0]-.22*math.cos(t),p2[1]-.22*math.sin(t),z0+a*wd); b_.rotation_euler=(0,0,t)
            p,t=at(s_,sg*rng.uniform(62,150)); inst(tw[rng.integers(8)],(p[0],p[1],-32),t,(1.2,1.2,rng.uniform(1.1,2.2)))
    # rain streaks near the lens
    n_=5200; c=np.stack([rng.uniform(-3,45,n_),rng.uniform(-14,14,n_),rng.uniform(0,10,n_)],1); d=np.array([.05,-.03,.42]); w=.0009+.0012*rng.random((n_,1)); L_=rng.uniform(.5,1.2,(n_,1)); v=np.stack([c-[0,1,0]*w,c+[0,1,0]*w,c+d*L_+[0,1,0]*w,c+d*L_-[0,1,0]*w],1).reshape(-1,3); mesh('rain',v,np.arange(n_*4).reshape(-1,4),mat('rn','#c8d8ff',.1,emit='#a8c0ff',es=.55))
    place_car(paint='#1b1030',rim='#d8dbe2',tail_col='#ff1230',lights=1.6); smoke((.92,.9,1),.55); area((-5,3,5),(1,0,.6),160,(.35,.8,1),2); area((3,-6,4),(1,0,.6),220,(1,.25,.6),2); haze(.0042,(.8,.8,1),(520,300,70),(220,0,20),.45)
    camera((-6.6,1.5,1.45),(9,.75,1.35),27,4.0,7.2,math.radians(-2)); return dict(exp=.75)

def scene_C():
    """MURALLA: hard sun on monumental saturated architecture; light bounces colour"""
    global P,T; P,T=road([(-40,.001),(0,.006),(30,.012),(80,.003),(125,-.010),(200,-.004),(300,.006),(620,0)],[(-40,0),(60,0),(170,7),(300,7),(620,14)])
    sd=Vector((.42,-.80,.62)).normalized(); sky_grad([(-.1,'#ffd9c2'),(0,'#ffd6bd'),(.12,'#a9dbe0'),(.4,'#3fa9c4'),(.9,'#1f7fae')],strength=.8); sun(-sd,7.,(1,.90,.76),.5)
    k=dict(rough=.9,bump=.12,bscale=9); PK=mat('pk','#f0787a',**k); TC=mat('tc','#dd6a4a',**k); BL=mat('bl','#2a4fb5',**k); LV=mat('lv','#a58be0',**k); CR=mat('cr','#ffe3c4',**k); YL=mat('yl','#f6b23c',**k); RD=mat('rd','#c4695a',.75,bump=.12,bscale=30); pal=[PK,TC,CR,LV,YL,PK,TC]
    strip('road',[(-5.2,0),(5.2,0)],RD); LN=mat('ln','#ffeeda',.7)
    for sg in(1,-1): strip('ln',[(sg*4.7-.09,.012),(sg*4.7+.09,.012)],LN); strip('kerb',[(sg*q,h) for q,h in((5.2,0),(5.2,.22),(6.4,.22),(6.4,-30))][::sg],CR,smooth=20)
    dash(LN,L=3,gap=5); water=mat('water','#0fb0b8',.04,bump=.25,bscale=.9); mesh('w',[(-400,-400,-1.6),(900,-400,-1.6),(900,400,-1.6),(-400,400,-1.6)],[(0,1,2,3)],water)
    def arch(s_,m,th=3,h=13,r=6.6,wd=22,side=0):
        n=28; a=np.linspace(math.pi,0,n); ih=5.2; poly=[(-wd/2,-3),(-wd/2,h),(wd/2,h),(wd/2,-3),(r,-3),(r,ih)]+[(r*math.cos(t),ih+r*math.sin(t)) for t in a[::-1]][1:-1]+[(-r,ih),(-r,-3)]
        o=prism('arch',poly,'x',(-th/2,th/2),m); o.data.polygons[0].use_smooth=False; p,t=at(s_,side); o.location=p; o.rotation_euler=(0,0,t)
        # triangulate concave caps
        b=bmesh.new(); b.from_mesh(o.data); bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>4]); b.to_mesh(o.data); b.free(); return o
    arch(44,TC,4,15.5,6.9,24); arch(92,BL,3,14,6.9,20); arch(135,YL,5,16,6.9,26); 
    for i in range(6): arch(185+i*13,[PK,LV,TC,CR,BL,YL][i],3,13+i*1.6,6.9,18)
    def block(s_,l,w,d,h,m,z=-3): p,t=at(s_,l); o=box('bk',(0,0,0),(d,w,h),m); o.location=p+[0,0,h/2+z]; o.rotation_euler=(0,0,t); return o
    def stairs(s_,l,n,dirn,m,w=3):
        p,t=at(s_,l)
        for i in range(n): o=box('st',(0,0,0),(.62,w,.5+i*.42),m); q=p+np.array([math.cos(t),math.sin(t),0])*i*.6*dirn; o.location=q+[0,0,.2+(i*.42)/2]; o.rotation_euler=(0,0,t)
    # left: stacked terraces; right: rhythm of fins and towers over water
    block(16,12,9,14,9,PK); block(30,15.5,14,10,17,LV); block(29,9.8,4.5,8,5.8,CR); block(63,13,11,16,12,CR); block(60,17,10,24,24,TC); block(82,13,12,12,19,PK); block(112,14,14,22,14,LV); block(118,19,12,16,30,PK); block(150,14,14,18,22,CR)
    for i in range(9): block(12+i*5.2,-9.4,3.4,1.0,8.5-i*.15,[YL,YL,YL][i%3])
    block(33,-9.4,4.2,47,1.0,CR,5.4); block(72,-13,9,11,21,BL); block(70,-9.2,4,15,7,PK); block(95,-14,10,13,11,YL); block(118,-13,11,11,27,PK); block(140,-15,13,22,15,TC); block(172,-14,11,14,24,LV)
    for i in range(60): block(rng.uniform(190,560),rng.choice([-1,1])*rng.uniform(16,130),rng.uniform(9,22),rng.uniform(9,22),rng.uniform(12,60),pal[rng.integers(7)])
    # window slots, spheres, cylinders and cypresses as graphic accents
    DW=mat('dw','#3a1a30',.8)
    for s_,l,h0 in((16,7.42,4.6),(19,7.42,4.6),(13,7.42,4.6),(60,7.42,6.2),(64,7.42,6.2),(68,7.42,6.2),(80,6.92,9),(84,6.92,9),(80,6.92,12.5),(84,6.92,12.5)): block(s_,l,.12,1.1,2.2,DW,h0-1)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=2.6); o=bpy.context.object; o.data.materials.append(YL); o.data.shade_smooth(); o.location=at(63,13)[0]+[0,0,11.6]
    CP=[mat('cp%d'%i,c_,.8) for i,c_ in enumerate(('#2f6b46','#3b7d4c'))]; cen=[(0,0,1+i*.62) for i in range(11)]; rad=[.62*math.sin(math.pi*(i+1.4)/12.6)+.12 for i in range(11)]; v,f=tris_cloud(np.array(cen),rad,700,.11,1.); cy=mesh('cyp',v,f,CP,mi=rng.integers(0,2,len(f))); cy.location=(0,0,-900)
    for s_,l in((22,6.9),(40,7.2),(54,6.9),(74,6.9),(90,7),(100,-7.2),(106,-7.2),(56,-7.1),(60,-7.1)): inst(cy,at(s_,l,.2)[0],0,1.05)
    place_car(paint='#f4efe4',rim='#f4efe4',stripe='#2a4fb5'); skids(mat('sk','#5a1f1c',.8)); smoke((1,.95,.92),.7); camera((-6.6,1.5,1.55),(9,.75,1.6),27,5.6,7.2,math.radians(-2)); return dict(exp=.4,look='AgX - Medium High Contrast')

def scene_D():
    """PAPERCUT: handmade tabletop diorama, soft studio light, shallow focus"""
    global P,T; P,T=road([(-40,.001),(0,.007),(30,.013),(80,.002),(125,-.012),(200,-.002),(300,.008),(620,0)],[(-40,0),(60,0),(150,5),(260,8),(620,12)])
    k=dict(rough=.95,bump=.35,bscale=38,var=.05,vscale=9); c_=lambda n,h:mat(n,h,**k)
    sky_grad([(-.1,'#ffe9cf'),(0,'#ffe3c0'),(.25,'#f7c9a8'),(.6,'#8fc4c4'),(.9,'#5fa6b0')],strength=.75); sun((.55,.62,-.75),4.3,(1,.86,.68),5)
    RD=c_('rd','#4b4a5c'); LN=c_('ln','#fff3dc'); strip('road',[(-5,0),(5,0)],RD,smooth=20)
    for sg in(1,-1): strip('ln',[(sg*4.5-.11,.03),(sg*4.5+.11,.03)],LN); strip('edge',[(sg*5,0),(sg*5,-.5),(sg*5.02,-3)][::sg],LN)
    dash(LN,L=2.6,gap=3.4,w=.22,h=.035)
    G=[c_('g%d'%i,h) for i,h in enumerate(('#5f9e74','#7bb47a','#a5c77f','#d9d48a','#3f7f73'))]
    def cutedge(name,l0,l1,z0,m,amp=1.2,f=.12,seed=1,s0=-40,s1=420,th=.35):   # a sheet of card with wavy cut edge
        q=np.where((S>=s0)&(S<=s1))[0]; e=l1+np.sign(l1)*amp*(noise2(S[q],0*S[q]+seed,f,seed,3)-.5)*2; V=[]
        for i,j in enumerate(q):
            for l,h in((l0,z0),(e[i],z0),(e[i],z0-th),(l0,z0-th)): V.append(at(S[j],l,h)[0])
        o=mesh(name,np.array(V),grid_faces(len(q),4),m,20); return recalc(o)
    for i in range(6): cutedge('L%d'%i,4.9 if i==0 else 6+i*2.6,60,-.25+(i*1.05 if i else 0),G[i%5],0,seed=i); 
    # terraces step up on the left (reverse overlap gives stacked-card look), step down on the right
    for i in range(1,8):
        q=np.where((S>=-40)&(S<=420))[0]; e=5.6+i*2.3+2.2*(noise2(S[q],0*S[q]+i*3,.07,i,3)-.5); V=[]
        for a,j in enumerate(q):
            for l,h in((95,i*1.0),(e[a],i*1.0),(e[a],i*1.0-.4),(95,i*1.0-.4)): V.append(at(S[j],l,h-.2)[0])
        recalc(mesh('T',np.array(V),grid_faces(len(q),4),G[(i+1)%5],20))
    B=[c_('b%d'%i,h) for i,h in enumerate(('#e8a27c','#e9bd8b','#6fb3b8','#4f93a5','#3a7690'))]
    for i in range(5): cutedge('R%d'%i,-4.9,-6.5-i*4.2,-.3-i*1.1,B[i],1.7,.09,seed=11+i)
    mesh('base',[(-300,-500,-6.2),(900,-500,-6.2),(900,500,-6.2),(-300,500,-6.2)],[(0,1,2,3)],B[4])
    # layered card mountains
    MO=[c_('m%d'%i,h) for i,h in enumerate(('#e8906f','#dd7a70','#c0708a','#94709a','#7a78a8'))]; 
    for i in range(5):
        x=120+i*60; y=np.linspace(-260,260,160); h=2+i*6+(13+i*5)*(1-np.abs(((y*(.013+.002*i)+i*.37)%1)*2-1))**1.0+8*noise2(y,y*0+i,.05,40+i,2); o=prism('mt',[(-260,-8)]+list(zip(y,h))+[(260,-8)],'x',(x,x+1.2),MO[i]); b=bmesh.new(); b.from_mesh(o.data); bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>4]); b.to_mesh(o.data); b.free()
    sn=lathe('sun',[(0,0),(26,0),(26,-1),(0,-1)],c_('sn','#ffe08a'),96); sn.location=(400,-30,62); sn.rotation_euler=(0,0,-math.pi/2)
    # folded trees: stacked pleated cones
    TR=[c_('t%d'%i,h) for i,h in enumerate(('#2f6f62','#e07a4a','#e9a13f','#3f8a6a','#c9504a'))]; TK=c_('tk','#8a5a44'); trees=[]
    for t in range(5):
        V=[];F=[];M=[]
        for j in range(4):
            n=16; r=1.55-.33*j; z0=1.0+j*.95; b=len(V); V.append((0,0,z0+1.55))
            for a in range(n): rr=r*(1 if a%2 else .74); V.append((rr*math.cos(a*2*math.pi/n+j),rr*math.sin(a*2*math.pi/n+j),z0+(0 if a%2 else .12)))
            for a in range(n): F.append((b,b+1+a,b+1+(a+1)%n)); M.append(0)
        o=mesh('ptree',V,F,[TR[t],TK],mi=M); o.location=(0,0,-900); so=o.modifiers.new('s','SOLIDIFY'); so.thickness=.035; o2=lathe('ptk',[(.13,0),(.13,.1)],TK,10); o2.hide_render=True; trees.append(o)
    trunk=mesh('trk',*tube([(0,0,-1),(0,0,1.8)],[.14,.12],8),TK); trunk.location=(0,0,-900)
    for _ in range(210):
        s_=rng.uniform(3,300); i=rng.integers(0,8); l=5.6+i*2.3+rng.uniform(1.3,2.0); sc=rng.uniform(.75,1.5)
        p,t=at(s_,l,i*1.0-.2); o=inst(trees[rng.integers(5)],p,rng.random()*6,sc); s2=o.modifiers.new('s','SOLIDIFY'); s2.thickness=.035; inst(trunk,p,0,sc)
    for _ in range(40):
        s_=rng.uniform(14,260); i=rng.integers(0,3); p,t=at(s_,-6.3-i*4,-.3-i*1.1); o=inst(trees[rng.integers(5)],p,rng.random()*6,rng.uniform(.55,1.0)); s2=o.modifiers.new('s','SOLIDIFY'); s2.thickness=.035; inst(trunk,p,0,.8)
    # hanging clouds on thread
    CL=c_('cl','#fffaf0'); TH=mat('th','#ffffff',.5)
    for x,y,z_,sc in((62,22,19,1.3),(80,-18,17,1.5),(105,6,31,1.9),(48,-26,23,1.),(140,-46,30,2.2),(135,52,37,2.2)):
        for dx in(0,.9*sc):
            th=np.linspace(0,2*np.pi,70,endpoint=False); poly=[((3.4+.55*abs(math.sin(a*3.5)))*math.cos(a)*sc,max(-1.0,(1.6+.7*abs(math.sin(a*3.5)))*math.sin(a))*sc) for a in th]; o=prism('cloud',poly,'x',(0,.14),CL); b=bmesh.new(); b.from_mesh(o.data); bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>4]); b.to_mesh(o.data); b.free(); o.location=(x+dx,y+dx*1.6,z_-dx*.7)
        mesh('thr',*tube([(x,y,z_),(x,y,z_+80)],[.025,.025],5),TH)
    # smoke as curled paper scrolls and torn discs
    PS=c_('ps','#fff8ec')
    for i in range(90):
        t=i/90; r=.13+.42*t; p,_a=at(CARS-1.2-8*t,CARLAT-1.0*t-1.0+rng.normal(0,.55),r*.7+rng.random()*.9*t); th=np.linspace(0,4.2*math.pi,48); R=r*(1-.72*th/th[-1]); w=.14+.2*r; V=np.stack([np.stack([R*np.cos(th),np.full(48,-w),R*np.sin(th)],1),np.stack([R*np.cos(th),np.full(48,w),R*np.sin(th)],1)],1).reshape(-1,3); o=mesh('curl',V,grid_faces(48,2),PS,70); s2=o.modifiers.new('s','SOLIDIFY'); s2.thickness=.02; o.location=p; o.rotation_euler=(rng.normal(0,.4),rng.random()*6,rng.normal(.4,.7))
    place_car(paint='#e2483d',lower='#fff3dc',rim='#fff3dc',flat=True,lights=.25); camera((-6.9,1.7,2.5),(9,.7,1.15),30,.55,7.6,math.radians(-2)); return dict(exp=.25,look='AgX - Base Contrast')

o=dict(A=scene_A,B=scene_B,C=scene_C,D=scene_D)[which](); render(out,W,H,SPP,**o)
