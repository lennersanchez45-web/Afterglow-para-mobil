"""The driver as a game model. One process per texture page: driver.py -- page <0|1|2> <work folder>; then driver.py -- join <work folder> <out .part folder>.
The detailed pieces of dparts.py are reduced, unwrapped, and their folds, stitches and prints baked into three 1024 pixel pages:
colour + share of the car's colour, slopes + roughness, cavities. Vertices carry two bones each."""
import sys, os, math, pickle, time, struct, numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy, dparts as D, dpaint as P, dbody as B, dhelm as H
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from dbody import V
SIZE=1024; RUN=['root','chest','neck','head','uarmL','farmL','handL','uarmR','farmR','handR','wheel']
MAP=np.array([RUN.index(b) if b in RUN else 0 for b in D.NB])
av=sys.argv[sys.argv.index('--')+1:]; HERE=os.path.dirname(os.path.abspath(__file__)); TD=os.path.abspath(HERE+'/../../target/driver')
def clear():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
def lowpoly(p,tris,keep=None):
    f=p.f if keep is None else p.f[keep]; u=np.unique(f); m=np.full(len(p.v),-1); m[u]=np.arange(len(u)); me=bpy.data.meshes.new(p.name); me.from_pydata((p.v[u]).tolist(),[],m[f].tolist()); o=bpy.data.objects.new(p.name,me); bpy.context.scene.collection.objects.link(o)
    d=o.modifiers.new('d','DECIMATE'); d.ratio=min(1,tris/(2*len(f))); d.use_collapse_triangulate=True; me2=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data=me2; return o
def label(o,p,kd):
    """Panels the suit is unwrapped in: front and back, outside and inside of every limb."""
    me=o.data; c=np.array([q.center[:] for q in me.polygons]); j=[kd.find(x)[1] for x in c]; q=p.q[j]; r=q[:,:3]; L=np.zeros(len(c),int)
    if p.name=='shell': a=np.abs(q[:,0]); L=np.where(q[:,1]<.37,0,np.where(a<1.45,1,np.where(q[:,0]>0,2,3))); L=np.where(q[:,1]>.985,4,L)
    if p.name=='suit': L=(r[:,0]>-.03).astype(int)
    a,l=(q[:,3]>.5,q[:,4]>.5) if p.name=='suit' else (np.zeros(len(c),bool),)*2
    for m,arm,k in((a,True,4),(l,False,12)):
        if m.any(): t,an,_=P.limb(r[m],arm); L[m]=k+2*(r[m][:,1]>0)+(np.abs(an+(.12 if arm else .1))<1.75)
    for _ in range(4):   # no lone faces
        E={}; [E.setdefault(tuple(sorted(e)),[]).append(f.index) for f in me.polygons for e in f.edge_keys]; nb=[[] for _ in L]; [(nb[v[0]].append(v[1]),nb[v[1]].append(v[0])) for v in E.values() if len(v)==2]; L=np.array([max(set(x),key=x.count) if (x:=[L[i]]+[L[j] for j in nb[i]]) and max(map(x.count,x))>1 and x.count(L[i])==1 else L[i] for i in range(len(L))])
    for e in me.edges:
        v=E.get(tuple(sorted(e.vertices)),[]); e.use_seam=bool(len(v)!=2 or L[v[0]]!=L[v[1]])
    return o
def unwrap(objs,dens,cloth):
    for o in objs:
        bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active=o; o.select_set(True)
        if not o.data.uv_layers: o.data.uv_layers.new(name='u')
        o.data.shade_smooth(); 
        if o.name not in cloth: o.data.set_sharp_from_angle(angle=math.radians(62))
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        if o.name in cloth and cloth[o.name]: bpy.ops.uv.unwrap(method='ANGLE_BASED',margin=.0)
        else: bpy.ops.uv.smart_project(angle_limit=math.radians(80),island_margin=.0,area_weight=.6)
        bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
        me=o.data; me.calc_loop_triangles(); u=np.empty(len(me.loops)*2,np.float32); me.uv_layers[0].data.foreach_get('uv',u); u=u.reshape(-1,2); T=np.array([t.loops[:] for t in me.loop_triangles]); a=u[T]; au=np.abs(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])).sum()/2; ar=sum(t.area for t in me.loop_triangles); u*=math.sqrt(ar/au)*dens[o.name]; me.uv_layers[0].data.foreach_set('uv',u.ravel())
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active=objs[0]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True,scale=True,margin_method='FRACTION',margin=.0045,shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
def corners(o):
    me=o.data; me.calc_loop_triangles(); n=len(me.loop_triangles); vi=np.empty(n*3,np.int32); me.loop_triangles.foreach_get('vertices',vi); li=np.empty(n*3,np.int32); me.loop_triangles.foreach_get('loops',li); co=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',co); cn=np.empty(len(me.loops)*3,np.float32); me.corner_normals.foreach_get('vector',cn); u=np.empty(len(me.loops)*2,np.float32); me.uv_layers[0].data.foreach_get('uv',u); return co.reshape(-1,3)[vi].astype(float),cn.reshape(-1,3)[li].astype(float),u.reshape(-1,2)[li].astype(float)
def bake(p,o,img):
    """Fill the page with what the detailed piece shows under every pixel of its simple version."""
    c,n,u=corners(o); T=len(c)//3; c3,n3,u3=c.reshape(T,3,3),n.reshape(T,3,3),u.reshape(T,3,2)*SIZE; PX=[];BC=[];TI=[]
    for t in range(T):
        a=u3[t]; lo=np.maximum(np.floor(a.min(0)-.5).astype(int),0); hi=np.minimum(np.ceil(a.max(0)+.5).astype(int),SIZE); 
        if (hi<=lo).any(): continue
        x,y=np.meshgrid(np.arange(lo[0],hi[0]),np.arange(lo[1],hi[1])); q=np.stack([x.ravel()+.5,y.ravel()+.5],1); M=np.array([a[1]-a[0],a[2]-a[0]]).T; d=np.linalg.det(M)
        if abs(d)<1e-9: continue
        b=np.linalg.solve(M,(q-a[0]).T).T; w=np.stack([1-b.sum(1),b[:,0],b[:,1]],1); ok=(w>-.02).all(1); PX.append(np.stack([x.ravel()[ok],y.ravel()[ok]],1)); BC.append(w[ok]); TI.append(np.full(ok.sum(),t))
    PX=np.concatenate(PX); BC=np.concatenate(BC); TI=np.concatenate(TI); _,k=np.unique(PX[:,1]*SIZE+PX[:,0],return_index=True); PX,BC,TI=PX[k],BC[k],TI[k]
    X=(c3[TI]*BC[:,:,None]).sum(1); N=(n3[TI]*BC[:,:,None]).sum(1); N/=np.linalg.norm(N,axis=1)[:,None]
    e1,e2=c3[:,1]-c3[:,0],c3[:,2]-c3[:,0]; d1,d2=u3[:,1]-u3[:,0],u3[:,2]-u3[:,0]; det=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]; det=np.where(np.abs(det)<1e-9,1e-9,det)[:,None]; Tu=((e1*d2[:,1:]-e2*d1[:,1:])/det)[TI]; Tv=((e2*d1[:,:1]-e1*d2[:,:1])/det)[TI]
    # the detailed surface: nearest of the hits on both sides that faces the same way
    f=p.f; tri=np.concatenate([f[:,[0,1,2]],f[:,[0,2,3]]]); bv=BVHTree.FromPolygons(p.v.tolist(),tri.tolist()); R=.012 if p.name in('suit','collar','neck') else .006; V_=np.empty((len(X),3)); F_=np.empty(len(X),int); fn=np.cross(p.v[tri[:,1]]-p.v[tri[:,0]],p.v[tri[:,2]]-p.v[tri[:,0]])
    for i,(x,n_) in enumerate(zip(X,N)):
        best=None
        for s in(1,-1):
            h=bv.ray_cast((x+n_*1e-5*s).tolist(),(n_*s).tolist(),R)
            if h[0] is not None and fn[h[2]]@n_>0 and (best is None or h[3]<best[0]): best=(h[3],h[0],h[2])
        if best is None: h=bv.find_nearest(x.tolist()); best=(0,h[0],h[2])
        V_[i]=best[1]; F_[i]=best[2]
    a,b_,c_=[p.v[tri[F_,k]] for k in range(3)]; v0,v1,v2=b_-a,c_-a,V_-a; d00,d01,d11,d20,d21=[(s*t).sum(1) for s,t in((v0,v0),(v0,v1),(v1,v1),(v2,v0),(v2,v1))]; dn=d00*d11-d01*d01; dn=np.where(dn<1e-20,1e-20,dn); v=np.clip((d11*d20-d01*d21)/dn,0,1); w=np.clip((d00*d21-d01*d20)/dn,0,1); W=np.stack([np.clip(1-v-w,0,1),v,w],1); mix=lambda A: sum(A[tri[F_,k]]*W[:,k:k+1] for k in range(3))
    Q=mix(p.q); hn=mix(p.n); hn/=np.linalg.norm(hn,axis=1)[:,None]
    # finer than a pixel: four samples each
    nq=Q.shape[1]; G=np.full((SIZE+2,SIZE+2,nq),np.nan); G[PX[:,1]+1,PX[:,0]+1]=Q; at=lambda dx,dy: G[PX[:,1]+1+dy,PX[:,0]+1+dx]; span=np.linalg.norm(Tu,axis=1)[:,None]
    def slope(dx,dy):
        f_,b=at(dx,dy)-Q,Q-at(-dx,-dy); f_=np.where(np.isnan(f_),b,f_); b=np.where(np.isnan(b),f_,b); g=np.nan_to_num(.5*(f_+b)); lim=np.nanpercentile(np.abs(g),90,axis=0)*4+1e-9; return np.where((np.abs(g)>lim).any(1)[:,None],0,g)
    gu,gv=slope(1,0),slope(0,1); C=np.zeros((len(Q),3));A_=np.zeros(len(Q));Rg=np.zeros(len(Q));Hh=np.zeros(len(Q))
    for sx,sy in((-.25,-.25),(.25,-.25),(-.25,.25),(.25,.25)): k=p.paint(Q+gu*sx+gv*sy); C+=k.c/4; A_+=k.a/4; Rg+=k.r/4; Hh+=k.h/4
    HM=np.full((SIZE+2,SIZE+2),np.nan); HM[PX[:,1]+1,PX[:,0]+1]=Hh
    def rise(dx,dy):
        f_,b=HM[PX[:,1]+1+dy,PX[:,0]+1+dx]-Hh,Hh-HM[PX[:,1]+1-dy,PX[:,0]+1-dx]; f_=np.where(np.isnan(f_),b,f_); b=np.where(np.isnan(b),f_,b); return np.nan_to_num(.5*(f_+b))
    lu,lv=np.linalg.norm(Tu,axis=1)+1e-12,np.linalg.norm(Tv,axis=1)+1e-12; z=np.maximum((hn*N).sum(1),.25); sl=np.stack([(hn*Tu).sum(1)/lu/z-rise(1,0)/lu,(hn*Tv).sum(1)/lv/z-rise(0,1)/lv],1)
    x,y=PX.T; img['c'][y,x]=C; img['a'][y,x]=A_; img['r'][y,x]=Rg; img['n'][y,x]=np.clip(sl,-1,1); img['h'][y,x]=Hh; img['m'][y,x]=True; img['pp'][y,x]=X+N*((V_-X)*N).sum(1)[:,None]; img['nn'][y,x]=hn
    return c,n,u
def spread(img,it=32):
    """Paint past the edges of the islands so that no seam shows from afar."""
    m=img['m'].copy(); ks=['c','a','r','n','ao']
    for _ in range(it):
        c=np.zeros(m.shape); s={k:np.zeros_like(img[k]) for k in ks}
        for dy,dx in((0,1),(1,0),(0,-1),(-1,0),(1,1),(-1,-1),(1,-1),(-1,1)):
            r=np.roll(m,(dy,dx),(0,1)); c+=r
            for k in ks: q=np.roll(img[k],(dy,dx),(0,1)); s[k]+=q*(r if q.ndim==2 else r[...,None])
        g=~m&(c>0)
        for k in ks: img[k][g]=s[k][g]/(c[g] if img[k].ndim==2 else c[g][:,None])
        m|=g
def page(k):
    t0=time.time(); clear(); P.ready(); L=[];cloth={}; dens={}; parts={}
    def add(p,tris,d,keep=None,panel=False): o=lowpoly(p,tris,keep); L.append(o); dens[o.name]=d; parts[o.name]=p; 
    def panels(p): kd=KDTree(len(p.v)); [kd.insert(v,i) for i,v in enumerate(p.v)]; kd.balance(); label(L[-1],p,kd); cloth[L[-1].name]=True
    if k in(0,2):
        S=D.suit(TD,2); leg=S.q[S.f][:,:,4].mean(1)>.5; use=~leg if k==0 else leg; kd=KDTree(len(S.v)); [kd.insert(v,i) for i,v in enumerate(S.v)]; kd.balance(); add(S,11000 if k==0 else 4200,1. if k==0 else .9,use); label(L[-1],S,kd); cloth[L[-1].name]=True
    if k==1:
        G=D.gloves(TD)[0]; add(G,3800,1.6); cloth[G.name]=False; sh,vis=D.helmet(); a_,s_=sh.q[sh.f].mean(1).T; hid=(np.abs(a_)<H.VA)&(H.port(np.abs(a_),s_)*.42>.016); add(sh,6500,1.35,~hid); panels(sh); add(vis,1100,1.0); panels(vis); E={p.name:p for p in D.extras(TD)}; add(E['collar'],900,1.1); add(E['neck'],500,.6); add(E['hans'],1500,.9)
        for s in('+1','-1'): add(E['tether'+s],90,.8); add(E['post'+s],220,1.3); add(E['pivot'+s],260,1.4)
        for n in('neck','collar'): cloth[n]=False
    if k==2:
        E={p.name:p for p in D.extras(TD)}; add(E['bootR'],1300,1.); cloth['bootR']=False; add(E['wheel'],5200,1.35); add(E['lock'],700,1.5)
        for s in('+1','-1'): add(E['strap'+s],420,.95); add(E['adj'+s],260,1.3); add(E['tail'+s],80,.9); add(E['lap'+s],240,.9)
        add(E['leg+1'],160,.7)
    unwrap(L,dens,cloth); print('UNWRAPPED %.0fs'%(time.time()-t0)); img=dict(c=np.zeros((SIZE,SIZE,3)),a=np.zeros((SIZE,SIZE)),r=np.full((SIZE,SIZE),.8),n=np.zeros((SIZE,SIZE,2)),h=np.zeros((SIZE,SIZE)),m=np.zeros((SIZE,SIZE),bool),ao=np.ones((SIZE,SIZE)),pp=np.zeros((SIZE,SIZE,3)),nn=np.zeros((SIZE,SIZE,3))); out=[]
    for o in L:
        p=parts[o.name]; c,n,u=bake(p,o,img); W=np.zeros((len(p.v),len(RUN))); [W.__setitem__((slice(None),MAP[i]),W[:,MAP[i]]+p.w[:,i]) for i in range(len(MAP))]
        if p.k.get('wheel'): W[:]=0; W[:,-1]=1
        kd=KDTree(len(p.v)); [kd.insert(v,i) for i,v in enumerate(p.v)]; kd.balance(); w=W[[kd.find(x)[1] for x in c]]; g=3 if p.k.get('metal') else 1 if p.name=='hans' else p.k.get('gloss',0); out.append((p.name,c,n,u,w,g))
        if p.name in('gloveR','bootR'):   # its mirror image uses the same pixels
            j=np.arange(len(c)).reshape(-1,3)[:,::-1].ravel(); w2=w.copy(); [w2.__setitem__((slice(None),RUN.index(b+'L')),w[:,RUN.index(b+'R')]) for b in('uarm','farm','hand')]; [w2.__setitem__((slice(None),RUN.index(b+'R')),0) for b in('uarm','farm','hand')]; out.append((p.name[:-1]+'L',c[j]*[1,-1,1],n[j]*[1,-1,1],u[j],w2[j],g))
        print('BAKED',p.name,len(c)//3,'tris %.0fs'%(time.time()-t0))
    # cavities: how far a spot lies below its surroundings, on two scales
    m=img['m']; X,N=img['pp'],img['nn']; cav=np.zeros((SIZE,SIZE))
    for r,g in((3,18.),(9,7.)):
        s=np.zeros((SIZE,SIZE)); c=np.zeros((SIZE,SIZE))
        for a in range(8): dx,dy=int(round(r*math.cos(a*math.pi/4))),int(round(r*math.sin(a*math.pi/4))); q=np.roll(X,(dy,dx),(0,1)); mk=m&np.roll(m,(dy,dx),(0,1)); d=q-X; l=np.linalg.norm(d,axis=2)+1e-6; mk&=l<r*.006; s+=np.where(mk,np.clip((d*N).sum(2)/l,-.2,1),0); c+=mk
        cav+=np.where(c>0,s/np.maximum(c,1),0)*(1.1 if r==3 else 1.4)
    b=np.zeros((SIZE,SIZE)); c=np.zeros((SIZE,SIZE))
    for dy in range(-2,3):
        for dx in range(-2,3): mk=np.roll(m,(dy,dx),(0,1)); b+=np.where(mk,np.roll(img['h'],(dy,dx),(0,1)),0); c+=mk
    cav+=np.clip((b/np.maximum(c,1)-img['h'])*450,-.1,.5); img['ao']=np.clip(1-cav,.25,1); spread(img); pickle.dump((out,{q:img[q].astype(np.float32) for q in('c','a','r','n','ao')},m.mean()),open(f'{av[2]}/page{k}.pkl','wb')); print('PAGE',k,'filled %.2f'%m.mean(),'%.0fs'%(time.time()-t0))
def join():
    src=open(HERE+'/assets.py').read(); g={'__file__':HERE+'/assets.py','__name__':'x'}; sys.argv=['x','--',av[2]+'/none.agp']; exec(src[:src.index('# ---------------- models')],g); clear(); P_=[];N_=[];U_=[];W_=[];G_=[];L_=[]
    for k in range(3):
        out,_,_=pickle.load(open(f'{av[1]}/page{k}.pkl','rb'))
        for name,c,n,u,w,gl in out: P_.append(c);N_.append(n);U_.append(u);W_.append(w);G_.append(np.full(len(c),gl));L_.append(np.full(len(c),k))
    whl=np.concatenate([np.full(len(c),w[0,-1]>.5) for c,w in zip(P_,W_)]); p,n,u,w,gl,lay=[np.concatenate(x) for x in(P_,N_,U_,W_,G_,L_)]
    import dseat; sv,sf=dseat.occluder(); st=np.concatenate([sf[:,[0,1,2]],sf[:,[0,2,3]]]); sp=sv[st].reshape(-1,3); A=g['ambient'](np.concatenate([p,sp]),np.concatenate([n,np.zeros_like(sp)+[0,0,1.]]),18,.35,False)[:len(p)]; A=np.clip(A*1.06,.12,1)
    parts=[]
    def emit(name,p,n,u,w,gl,lay,A):
        o=np.argsort(-w,1); a,b=o[:,0],o[:,1]; i=np.arange(len(p)); wa,wb=w[i,a],w[i,b]; k=wb/np.maximum(wa+wb,1e-9); P3=np.stack([p[:,0],p[:,2],-p[:,1]],1); n3=np.stack([n[:,0],n[:,2],-n[:,1]],1); n3/=np.linalg.norm(n3,axis=1)[:,None]
        e=n3[:,:2]/np.abs(n3).sum(1)[:,None]; fl=(1-np.abs(e[:,::-1]))*np.where(e>=0,1.,-1.); e=np.where(n3[:,2:]>=0,e,fl); e=np.round(e*32000).astype(int); hi=np.round(e/254).astype(int); lo=e-hi*254   # direction folded on a square, 16 bits each way
        r=np.zeros(len(p),np.dtype([('p','<f4',3),('n','i1',4),('c','u1',4),('m','u1',4),('u','<f4',2)])); r['p']=P3; r['n'][:,0]=np.clip(hi[:,0],-127,127); r['n'][:,1]=np.clip(hi[:,1],-127,127); r['n'][:,2]=np.clip(lo[:,0],-127,127); r['n'][:,3]=np.round(A*127); r['c'][:,0]=a; r['c'][:,1]=b; r['c'][:,2]=np.round(k*255); r['c'][:,3]=np.clip(lo[:,1]+127,0,254); r['m'][:,0]=lay; r['m'][:,1]=gl; r['m'][:,3]=25; r['u']=u
        q=r.view(np.dtype((np.void,32))).ravel(); _,ix,inv=np.unique(q,return_index=True,return_inverse=True); inv=inv.ravel(); od=np.argsort(ix); rk=np.empty_like(od); rk[od]=np.arange(len(od)); v=r[ix[od]]; I=rk[inv].astype('<u4'); parts.append((name,v.tobytes(),I.tobytes(),[float(x) for x in P3.min(0)],[float(x) for x in P3.max(0)])); print('MESH',name,len(v),'verts',len(I)//3,'tris')
    for nm,s_ in(('driver',~whl),('dwheel',whl)): emit(nm,p[s_],n[s_],u[s_],w[s_],gl[s_],lay[s_],A[s_])
    # for a few metres away: the same with a quarter of the faces
    q=[]; 
    for k in range(3):
        for g_,w_ in [(a,b) for a in np.unique(gl[lay==k]) for b in(False,True)]:
            s=(lay==k)&(gl==g_)&(whl==w_); c=p[s]
            if not len(c): continue
            me=bpy.data.meshes.new('l'); key=np.round(c*1e5).astype(np.int64); _,ix,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); f=inv.ravel().reshape(-1,3); ok=(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2]); f=f[ok]; me.from_pydata(c[ix].tolist(),[],f.tolist()); o=bpy.data.objects.new('l',me); bpy.context.scene.collection.objects.link(o); uu=u[s].reshape(-1,3,2)[ok].reshape(-1,2); l=me.uv_layers.new(name='u'); 
            if len(me.loops)!=len(uu): print('LOOPS',len(me.loops),len(uu))
            l.data.foreach_set('uv',uu.astype(np.float32).ravel()); me.shade_smooth(); d=o.modifiers.new('d','DECIMATE'); d.ratio=.24; m2=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data=m2; c2,n2,u2=corners(o); kd=KDTree(len(c)); [kd.insert(v,i) for i,v in enumerate(c)]; kd.balance(); j=np.array([kd.find(x)[1] for x in c2]); q.append((c2,n2,u2,w[s][j],gl[s][j],lay[s][j],A[s][j]))
    for nm,b in(('driver_l',False),('dwheel_l',True)): emit(nm,*[np.concatenate([x[i] for x in q if (x[3][0,-1]>.5)==b]) for i in range(7)])
    pickle.dump(parts,open(av[2]+'/driver.part','wb')); clear()
    print('BONES',*['%s %.4f %.4f %.4f'%(b,*D.H0[b]) for b in RUN[1:-1]])
if __name__=='__main__':
    if av[0]=='page': page(int(av[1]))
    else: join()
