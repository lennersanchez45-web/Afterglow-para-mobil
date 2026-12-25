"""Foliage atlas, trees, plants and rocks from CC0 scans (tools/scans).
  nature.py atlas <dir> <n..>   render leaf clusters to <dir>/NN_{rgb,nrm}.png
  nature.py mesh  <dir> <set>   write .part files (set: trees | rocks); set `imp` renders far-distance trees into the atlas dir
Cards carry the atlas layer in the metal byte."""
import sys, os, math
from kit import *
HERE=os.path.dirname(os.path.abspath(__file__)); SC=HERE+'/../scans/model/'
av=sys.argv[sys.argv.index('--')+1:]
LAYERS=['broad_a','broad_b','pine_a','pine_b','fir_a','fir_b','shrub_a','shrub_b','grass_dry','grass_green','grass_seed','fern','grass_dry2','weed','willow','broad_c']

# ------------------------------------------------------------------ atlas
def leafmat(asset,key,mode,gain=1.,sat=1.):
    d=f'{SC}{asset}/textures/'; diff=[f for f in os.listdir(d) if f.endswith('diff_1k.jpg') and (key in f)][0]
    m=bpy.data.materials.new(f'{asset}{mode}'); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; n.clear(); out=n.new('ShaderNodeOutputMaterial'); mix=n.new('ShaderNodeMixShader'); tr=n.new('ShaderNodeBsdfTransparent'); em=n.new('ShaderNodeEmission')
    t=n.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(d+diff,check_existing=True); a=n.new('ShaderNodeTexImage'); a.image=bpy.data.images.load(d+'alpha.jpg',check_existing=True); a.image.colorspace_settings.name='Non-Color'
    th=n.new('ShaderNodeMath'); th.operation='GREATER_THAN'; th.inputs[1].default_value=.45; l.new(a.outputs[0],th.inputs[0]); l.new(th.outputs[0],mix.inputs[0]); l.new(tr.outputs[0],mix.inputs[1]); l.new(em.outputs[0],mix.inputs[2]); l.new(mix.outputs[0],out.inputs[0])
    if mode=='rgb':
        ao=n.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value=.12; ao.samples=8; mr=n.new('ShaderNodeMapRange'); mr.inputs[3].default_value=.42; mr.inputs[4].default_value=gain; l.new(ao.outputs['AO'],mr.inputs[0]); mu=n.new('ShaderNodeVectorMath'); mu.operation='SCALE'; hs=n.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value=sat; l.new(t.outputs[0],hs.inputs['Color']); l.new(hs.outputs[0],mu.inputs[0]); l.new(mr.outputs[0],mu.inputs['Scale']); l.new(mu.outputs[0],em.inputs[0])
    else:   # camera looks along +y: encode x right, z up of the visible side
        g=n.new('ShaderNodeNewGeometry'); s=n.new('ShaderNodeSeparateXYZ'); l.new(g.outputs['Normal'],s.inputs[0]); c=n.new('ShaderNodeCombineXYZ')
        for i,o in((0,'X'),(1,'Z')): q=n.new('ShaderNodeMath'); q.operation='MULTIPLY_ADD'; q.inputs[1].default_value=.5; q.inputs[2].default_value=.5; l.new(s.outputs[o],q.inputs[0]); l.new(q.outputs[0],c.inputs[i])
        l.new(c.outputs[0],em.inputs[0])
    return m
def load(asset,names):
    before=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{SC}{asset}/{asset}.gltf'); new=[o for o in bpy.data.objects if o not in before]; out=[]
    for o in new:
        if o.type=='MESH' and (not names or any(k in o.name for k in names)): out.append(o)
        else: bpy.data.objects.remove(o)
    return out
def shoot(path,objs,mats,size,centre):
    sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=24; sc.cycles.use_denoising=False; sc.cycles.max_bounces=0; sc.cycles.transparent_max_bounces=48; sc.render.film_transparent=True; sc.render.resolution_x=sc.render.resolution_y=512; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'; sc.render.image_settings.color_depth='8'
    cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); bpy.context.collection.objects.link(cam); cam.data.type='ORTHO'; cam.data.ortho_scale=size; cam.location=(centre[0],-20,centre[1]); cam.rotation_euler=(math.pi/2,0,0); sc.camera=cam; sc.view_settings.look='None'
    for mode in('rgb','nrm'):
        sc.view_settings.view_transform='Standard' if mode=='rgb' else 'Raw'
        for o in objs:
            for s in o.material_slots: s.material=mats[mode]
            if not o.material_slots: o.data.materials.append(mats[mode])
        sc.render.filepath=f'{path}_{mode}.png'; bpy.ops.render.render(write_still=True)
def quads(name,items):
    """items: (origin, along, across, uv rect u0,v0,u1,v1, rot) -> bent leaf cards growing from origin along `along`"""
    V=[];F=[];U=[]
    for o,a,b,(u0,v0,u1,v1),flip in items:
        o,a,b=map(np.array,(o,a,b)); nn=np.cross(a,b); nn=nn/np.linalg.norm(nn)*np.linalg.norm(a)*.10; k=len(V)
        for t in(0,.5,1.):
            for s in(-.5,0,.5): V.append(o+a*t+b*s-nn*(t*t+abs(s)*.8)); q=(u0+(u1-u0)*(s+.5),v0+(v1-v0)*t) if not flip else (u0+(u1-u0)*t,v0+(v1-v0)*(s+.5)); U.append(q)
        F+=[(k+i,k+i+1,k+i+4,k+i+3) for i in(0,1,3,4)]
    o=mesh(name,V,F,None); uv=o.data.uv_layers.new()
    for l in o.data.loops: uv.data[l.index].uv=U[l.vertex_index]
    return o
def atlas(i,out):
    reset(); rng=np.random.default_rng(40+i); L=LAYERS[i]; P=f'{out}/{i:02d}'
    def model(asset,key,names,size,c,yaw=0,gain=1.,n=1,spread=0.):
        objs=load(asset,names); objs=objs[:n] if n else objs
        for j,o in enumerate(objs): o.parent=None; o.location=(rng.uniform(-spread,spread) if j else 0,rng.uniform(-.1,.1),0); o.rotation_mode='XYZ'; o.rotation_euler=(math.pi/2 if abs(o.dimensions.z)<1e-3 else o.rotation_euler[0],0,yaw+j*2.1)
        bpy.context.view_layer.update(); w=[o.matrix_world@Vector(q) for o in objs for q in o.bound_box]; lo=np.min(w,0); hi=np.max(w,0); print('BOX',L,np.round(lo,2),np.round(hi,2)); size=size or max(hi[0]-lo[0],hi[2]-lo[2])*1.03; c=c or ((lo[0]+hi[0])/2,lo[2]+size/2)
        shoot(P,objs,{m:leafmat(asset,key,m,gain) for m in('rgb','nrm')},size,c)
    def spray(asset,key,rects,n,long,bend=.5,up=.25,wide=1.,cone=1.0):
        """Twigs of real needles or leaves growing off a curved branch."""
        it=[]
        for j in range(n):
            t=(j+.6)/n; base=np.array([-.5+1.02*t,0,-.02+.16*math.sin(t*2.6)]); sd=1 if j%2 else -1; a=cone*(1.05-.55*t); d=np.array([math.cos(a),rng.uniform(-.45,.45),sd*math.sin(a)+up*.3]); d/=np.linalg.norm(d); R,f=rects[rng.integers(len(rects))]; ln=long*rng.uniform(.75,1.15)*(1.1-.45*t); asp=abs((R[2]-R[0])/(R[3]-R[1])); asp=asp if not f else 1/asp; cr=np.cross(d,[rng.normal(0,.35),-1,rng.normal(0,.35)]); cr/=np.linalg.norm(cr); it.append((base,d*ln,cr*ln*asp*wide,R,f))
        o=quads('spray',it); shoot(P,[o],{m:leafmat(asset,key,m,1.) for m in('rgb','nrm')},1.12,(.08,.03))
    pine=[((.040,.60,.210,.965),False),((.040,.60,.210,.965),False),((.655,.51,.945,.665),True)]
    fir=[((.355,.19,.645,.555),False),((.655,.17,.925,.475),False),((.215,.72,.41,.965),False),((.625,.60,.95,.965),False)]
    jac=[((.17,.52,.99,.98),True),((.99,.02,.28,.42),True)]
    LV=[(.015,.60,.147,.98),(.163,.605,.34,.98),(.36,.64,.483,.97),(.517,.64,.647,.955),(.69,.59,.817,.98),(.013,.025,.183,.37),(.215,.005,.355,.42),(.42,.015,.562,.40)]
    def leaves(tw,per,long):
        """Side twigs off a main stem, each carrying alternate leaves that droop a little."""
        it=[]
        for j in range(tw):
            t=(j+.7)/tw; b0=np.array([-.52+.80*t,0,-.03+.14*math.sin(t*2.4)]); sd=1 if j%2 else -1; a=(.95-.5*t)*rng.uniform(.8,1.2) if j<tw-1 else 0.; dr=np.array([math.cos(a),rng.uniform(-.3,.3),sd*math.sin(a)]); L_=.52*(1.05-.35*t)
            for k in range(per):
                u=(k+.8)/per; p=b0+dr*L_*u+np.array([0,0,-.05*u*u]); s2=1 if (k+j)%2 else -1; r=rng.uniform(.5,1.15) if k<per-1 else 0; d=dr*math.cos(r)+np.cross(dr,[0,1,0])*s2*math.sin(r)+np.array([0,rng.uniform(-.5,.5),-.12]); d/=np.linalg.norm(d); R=LV[rng.integers(8)]; ln=long*rng.uniform(.7,1.15); cr=np.cross(d,[rng.normal(0,.5),-1,rng.normal(0,.5)]); cr/=np.linalg.norm(cr); it.append((p,d*ln,cr*ln*(R[2]-R[0])/(R[3]-R[1])*1.12,R,False))
        o=quads('spray',it); shoot(P,[o],{m:leafmat('island_tree_02','leaves',m,3.6,.22) for m in('rgb','nrm')},1.10,(.03,.03))
    if L=='broad_a': leaves(9,11,.17)
    elif L=='broad_b': leaves(8,9,.20)
    elif L=='broad_c': leaves(11,12,.145)
    elif L=='pine_a': spray('pine_tree_01','twig',pine,46,.42)
    elif L=='pine_b': spray('pine_tree_01','twig',pine,34,.50,cone=1.25)
    elif L=='fir_a': spray('fir_tree_01','twig',fir,26,.46,wide=1.05)
    elif L=='fir_b': spray('fir_tree_01','twig',fir,34,.38,cone=.75)
    elif L=='willow': spray('jacaranda_tree','leaves',jac,16,.55,cone=1.1)
    elif L=='shrub_a': model('searsia_lucida','diff',['_e'],0,None)
    elif L=='shrub_b': model('shrub_02','diff',['_a'],0,None)
    elif L=='grass_dry': model('grass_medium_01','diff',['large_b'],0,None)
    elif L=='grass_green': model('grass_medium_01','diff',['large_a'],0,None)
    elif L=='grass_seed': model('grass_medium_01','diff',['tall_'],0,None,n=3,spread=.12)
    elif L=='grass_dry2': model('grass_medium_02','diff',['_d'],0,None)
    elif L=='fern': model('fern_02','diff',['_b'],0,None)
    elif L=='weed': model('shrub_04','diff',[],0,None)

# ------------------------------------------------------------------ meshes
IMP=None; NIMP=[0]
def impmat(layer,mode):
    """Leaves from the finished atlas (layer>=0) or plain bark, shaded by the baked crown depth."""
    m=bpy.data.materials.new(f'imp{layer}{mode}'); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; n.clear(); out=n.new('ShaderNodeOutputMaterial'); mix=n.new('ShaderNodeMixShader'); tr=n.new('ShaderNodeBsdfTransparent'); em=n.new('ShaderNodeEmission'); mix.inputs[0].default_value=1; l.new(tr.outputs[0],mix.inputs[1]); l.new(em.outputs[0],mix.inputs[2]); l.new(mix.outputs[0],out.inputs[0])
    if layer>=0: t=n.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(f'{IMP}/{layer:02d}_rgb.png',check_existing=True); th=n.new('ShaderNodeMath'); th.operation='GREATER_THAN'; th.inputs[1].default_value=.4; l.new(t.outputs[1],th.inputs[0]); l.new(th.outputs[0],mix.inputs[0])
    if mode=='rgb':
        mu=n.new('ShaderNodeVectorMath'); mu.operation='MULTIPLY'; l.new(mu.outputs[0],em.inputs[0])
        if layer>=0: a=n.new('ShaderNodeVertexColor'); a.layer_name='tone'; l.new(t.outputs[0],mu.inputs[0]); l.new(a.outputs[0],mu.inputs[1])
        else: mu.inputs[0].default_value=(.16,.12,.10); mu.inputs[1].default_value=(1,1,1)
    else:
        g=n.new('ShaderNodeNewGeometry'); q=n.new('ShaderNodeSeparateXYZ'); l.new(g.outputs['Normal'],q.inputs[0]); c=n.new('ShaderNodeCombineXYZ')
        for i,o in((0,'X'),(1,'Z')): k=n.new('ShaderNodeMath'); k.operation='MULTIPLY_ADD'; k.inputs[1].default_value=.5; k.inputs[2].default_value=.5; l.new(q.outputs[o],k.inputs[0]); l.new(k.outputs[0],c.inputs[i])
        l.new(c.outputs[0],em.inputs[0])
    return m
def impostor(name,objs):
    bpy.context.view_layer.update(); w=[o.matrix_world@Vector(q) for o in objs for q in o.bound_box]; lo=np.min(w,0); hi=np.max(w,0); size=1.03*max(hi[2],2*max(abs(lo[0]),abs(hi[0]))); i=16+NIMP[0]; NIMP[0]+=1; print('IMP',name,i,'size %.2f'%size)
    base={}
    for o in objs: base[o]=[int(s.material.name[4:].split('.')[0]) if s.material.name.startswith('leaf') else -1 for s in o.material_slots]
    sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=32; sc.cycles.use_denoising=False; sc.cycles.max_bounces=0; sc.cycles.transparent_max_bounces=64; sc.render.film_transparent=True; sc.render.resolution_x=sc.render.resolution_y=512; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'
    cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); bpy.context.collection.objects.link(cam); cam.data.type='ORTHO'; cam.data.ortho_scale=size; cam.location=(0,-60,size/2); cam.rotation_euler=(math.pi/2,0,0); cam.data.clip_end=200; sc.camera=cam
    for mode in('rgb','nrm'):
        sc.view_settings.view_transform='Standard' if mode=='rgb' else 'Raw'; ms={k:impmat(k,mode) for v in base.values() for k in v}
        for o in objs:
            for k,sl in enumerate(o.material_slots): sl.material=ms[base[o][k]]
        sc.render.filepath=f'{IMP}/{i:02d}_{mode}.png'; bpy.ops.render.render(write_still=True)
def branches(rng,trunk,limbs,cfg):
    """Recursive limbs. Returns tube list [(points, radii)] and tips [(position, direction, level)]"""
    T=[];tips=[]
    def grow(p,d,ln,r,lv):
        n=6 if lv==0 else 5; pts=[p]; dd=np.array(d,float)
        for k in range(n): dd=dd+rng.normal(0,cfg['wob'],3)+np.array([0,0,cfg['up'][min(lv,len(cfg['up'])-1)]])/n; dd/=np.linalg.norm(dd); pts.append(pts[-1]+dd*ln/n)
        t=np.linspace(0,1,n+1); T.append((np.array(pts),r*(1-t*.72),lv)); 
        if lv+1<cfg['levels']:
            m=cfg['kids'][lv]
            for j in range(m):
                u=cfg['from'][lv]+(1-cfg['from'][lv])*(j+rng.uniform(.2,.9))/m; q=u*n; i=min(int(q),n-1); pp=pts[i]+(pts[i+1]-pts[i])*(q-i); ax=pts[i+1]-pts[i]; ax/=np.linalg.norm(ax); a=j*2.399+rng.uniform(-.4,.4); s=np.cross(ax,[0,0,1] if abs(ax[2])<.9 else [1,0,0]); s/=np.linalg.norm(s); s2=np.cross(ax,s); sp=cfg['angle'][lv]*rng.uniform(.8,1.2); d2=ax*math.cos(sp)+(s*math.cos(a)+s2*math.sin(a))*math.sin(sp); grow(pp,d2,ln*cfg['len'][lv]*rng.uniform(.75,1.15)*(1.15-.5*u),r*(1-u*.72)*.55,lv+1)
        else:
            for u in cfg['tips']: q=u*n; i=min(int(q),n-1); tips.append((pts[i]+(pts[i+1]-pts[i])*(q-i),(pts[i+1]-pts[i])/np.linalg.norm(pts[i+1]-pts[i])))
    grow(np.array(trunk[0],float),np.array(trunk[1],float),trunk[2],trunk[3],0); return T,tips
def cards(rng,tips,size,layers,centre,rad,keep=1.,grow=1.,flat=0.,sphere=.65,hang=0.):
    """One bent card per tip, growing from the twig. Normals lean towards the crown's surface so light rolls round the tree."""
    V=[];N=[];T=[];U=[];M=[]; ids=np.arange(len(tips)); rng.shuffle(ids); ids=ids[:max(1,int(len(ids)*keep))]
    for i in ids:
        p,d=tips[i]; s=size*rng.uniform(.75,1.2)*grow; d=np.array(d)+rng.normal(0,.30,3)+np.array([0,0,-hang]); d/=np.linalg.norm(d); x=rng.normal(size=3)*np.array([1,1,1-flat]); x=x-d*np.dot(x,d); x/=np.linalg.norm(x)+1e-6
        if flat: x=np.cross(d,[0,0,1.])+rng.normal(0,.35*(1-flat)+.12,3); x-=d*np.dot(x,d); x/=np.linalg.norm(x)
        nn=np.cross(d,x); o=p-d*s*.42; out=(p-centre)/rad; ln=np.linalg.norm(out)+1e-6; dep=np.clip(ln,0,1); ow=out/ln
        if np.dot(nn,ow)<0: nn=-nn
        fl=rng.random()<.5
        for t in(0,1.):
            for w in(-.5,.5):
                q=o+d*s*t+x*s*w-nn*s*.16*(t*t+w*w*1.2); V.append(q); m=nn*(1-sphere)+ow*sphere+d*(t-.5)*.5+x*w*.6; N.append(m/np.linalg.norm(m)); T.append([(.60+.40*dep)*rng.uniform(.93,1.05)]); U.append((t,(w+.5) if fl else (.5-w))); 
        M.append(layers[rng.integers(len(layers))])
    V=np.array(V); f=[(4*k,4*k+1,4*k+3,4*k+2) for k in range(len(V)//4)]; mats=[m_(f'leaf{l}','#ffffff',.55,l/255,0,FOL) for l in sorted(set(M))]; key={l:k for k,l in enumerate(sorted(set(M)))}
    o=mesh('leaves',V,f,mats,mi=[key[l] for l in M]); o.data.shade_smooth(); o.data.normals_split_custom_set_from_vertices(np.array(N).tolist()); uv=o.data.uv_layers.new(); ca=o.data.color_attributes.new('tone','FLOAT_COLOR','POINT'); ca.data.foreach_set('color',np.concatenate([np.repeat(np.array(T),3,1),np.ones((len(T),1))],1).astype(np.float32).ravel())
    for l in o.data.loops: uv.data[l.index].uv=U[l.vertex_index]
    return o
def wood(T,lod,bark):
    o=[]; 
    for pts,r,lv in T:
        if lv>[2,0 if len(T)>200 and lod else 1,0][lod]: continue
        sides=[[10,6,3,3],[6,3],[4]][lod][lv]; step=2 if lod==2 or lv>1 else 1; o.append(tobj('w',pts[::step],r[::step],bark,sides))
    return o
def tree(name,seed,trunk,cfg,size,layers,flat=0.,sphere=.65,lods=((1,1),(.42,1.5),(.13,2.6)),bark=None,extra=None,hang=0.):
    rng=np.random.default_rng(seed); T,tips=branches(rng,trunk,None,cfg); 
    if extra: tips=extra(rng,T,tips)
    P=np.array([t[0] for t in tips]); c=(P.max(0)+P.min(0))/2; c[2]-=(P[:,2].max()-P[:,2].min())*.12; rad=np.maximum((P.max(0)-P.min(0))/2+size*.4,.3); print('TREE',name,len(tips),'tips height %.1f'%P[:,2].max(),'span',np.round(P.max(0)-P.min(0),1))
    for lv,(k,g) in enumerate(lods):
        r2=np.random.default_rng(seed+1); o=wood(T,lv,bark or BK)+[cards(r2,tips,size,layers,c,rad,k,g,flat,sphere,hang)]
        if IMP:
            if lv==0: impostor(name,o)
            fresh(); continue
        put(f'{name}{lv}',o,aov=lambda p:np.clip(.34+.66*np.linalg.norm((p-c)/rad,axis=1)**1.3,.3,1)); fresh()
def rock(name,asset,size,tris,rot=(0,0,0),names=None):
    """Decimated scan that keeps the shading of the full-detail one."""
    o=load(asset,names)[0]; o.parent=None; bpy.context.view_layer.objects.active=o; o.select_set(True); o.rotation_mode='XYZ'; o.rotation_euler=(o.rotation_euler[0]+rot[0],rot[1],rot[2]); bpy.ops.object.transform_apply(location=True,rotation=True,scale=True); co=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',co); co=co.reshape(-1,3); lo,hi=co.min(0),co.max(0); k=size/max(hi-lo); co=(co-[(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]])*k; o.data.vertices.foreach_set('co',co.ravel()); o.data.update()
    w=o.modifiers.new('w','WELD'); w.merge_threshold=size*1e-4
    hp=o.copy(); hp.data=o.data.copy(); hp.name='src'; bpy.context.collection.objects.link(hp); hp.hide_render=True; q=o.modifiers.new('d','DECIMATE'); q.ratio=min(1,tris/len(o.data.polygons)) if tris/len(o.data.polygons)>.02 else tris/len(o.data.polygons); t=o.modifiers.new('n','DATA_TRANSFER'); t.object=hp; t.use_loop_data=True; t.data_types_loops={'CUSTOM_NORMAL'}; t.loop_mapping='POLYINTERP_NEAREST'
    o.data.materials.clear(); o.data.materials.append(m_('stone','#d8d0c4',.9,0,0,ROCK)); print('ROCK',name,np.round((hi-lo)*k,2)); put(name,[o],ao=10,dist=size*.3,ground=False); fresh()
if __name__=='__main__':
    if av[0]=='atlas':
        for i in map(int,av[2:]): atlas(i,av[1])
    else:
        import pickle; src=open(HERE+'/assets.py').read(); exec(src[:src.index('# ---------------- models')]); reset(); BK=m_('bark','#8a7a6c',.95,0,0,BARK); BP=m_('barkp','#a5705a',.95,0,0,BARK)
        if av[2] in('trees','imp'):
            if av[2]=='imp': IMP=av[1]
            mc=dict(levels=4,kids=[9,6,4],**{'from':[.22,.25,.25]},angle=[.95,.8,.7],len=[.62,.52,.5],wob=.13,up=[.5,.25,.12],tips=(.45,.72,1.))
            tree('maple_a',4,((0,0,-.4),(.06,.03,1),6.3,.21),mc,1.25,[0,1,15]); tree('maple_b',9,((0,0,-.4),(-.05,.08,1),8.0,.26),dict(mc,kids=[11,6,4],len=[.55,.5,.5]),1.4,[0,1,15])
            pc=dict(levels=4,kids=[13,5,4],**{'from':[.74,.35,.35]},angle=[1.15,.75,.7],len=[.42,.55,.5],wob=.10,up=[.5,.75,.2],tips=(.5,.8,1.))
            tree('pine_a',3,((0,0,-.5),(.10,.02,1),9.0,.27),pc,1.15,[2,3],.55,.7,bark=BP); tree('pine_b',8,((0,0,-.5),(-.14,.10,1),10.5,.30),dict(pc,kids=[15,5,4],len=[.38,.55,.5]),1.2,[2,3],.55,.7,bark=BP)
            def col(r,T,tips):   # flame-shaped evergreen: tips on a tapering column, all sweeping up
                out=[]
                for j in range(330): u=((j+.5)/330)**.85; a=j*2.399; z=.25+u*8.6; R=.92*math.sin(min(1,(u*1.15+.12))*math.pi*.94)**.8*(1-.42*u)*r.uniform(.72,1.0); out.append((np.array([math.cos(a)*R,math.sin(a)*R,z]),np.array([math.cos(a)*.30,math.sin(a)*.30,1.])))
                return out
            tree('cypress',5,((0,0,-.4),(0,0,1),8.,.15),dict(mc,levels=1,tips=(1.,)),.95,[4,5],0,.75,extra=col)
            fc=dict(levels=3,kids=[44,7],**{'from':[.12,.2]},angle=[1.45,.75],len=[.36,.42],wob=.05,up=[.4,-.12,0],tips=(.4,.7,1.))
            tree('cedar',6,((0,0,-.4),(.01,.02,1),12.5,.26),fc,1.35,[4,5],.6,.6,bark=BP)
            def dome(R,H,n):
                def f(r,T,tips): out=[]; [out.append((np.array([math.cos(j*2.399)*R*math.sqrt(1-((j+.5)/n)**2)*q,math.sin(j*2.399)*R*math.sqrt(1-((j+.5)/n)**2)*q,H*(j+.5)/n*q+.08]),np.array([math.cos(j*2.399)*.6,math.sin(j*2.399)*.6,.75]))) for j in range(n) for q in [r.uniform(.6,1.)]]; return out
                return f
            b1=dict(mc,levels=1,tips=(1.,)); L3=((1,1),(.5,1.4),(.2,2.2)); tree('bush_a',5,((0,0,-.1),(0,0,1),.5,.03),b1,.85,[6,14],0,.6,L3,extra=dome(.75,.95,34)); tree('bush_b',7,((0,0,-.1),(0,0,1),.5,.03),b1,.80,[7,13],0,.6,L3,extra=dome(.62,.7,26))
        if av[2]=='rocks':
            rock('rock_a','namaqualand_boulder_02',1.8,900); rock('rock_b','namaqualand_boulder_05',1.6,800); rock('rock_c','boulder_01',1.0,320); rock('cliff_a','namaqualand_cliff_02',14.,5200); rock('cliff_b','rock_face_02',9.,3600); rock('scarp','mountainside',420.,14000)
        if not IMP:
          for n,v,t,lo,hi in PACK: pickle.dump([(n,v,t,[float(x) for x in lo],[float(x) for x in hi])],open(f'{av[1]}/{n}.part','wb'))
