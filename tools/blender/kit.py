"""Shared Blender helpers: numpy meshes, materials, lofts. Units are metres, Z up, car forward +X."""
import bpy, bmesh, math, numpy as np
from mathutils import Vector, Matrix

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def srgb(h):
    h=h.lstrip('#'); c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in c)

def mat(name, col, rough=.5, metal=0., emit=None, es=0., coat=0., trans=0., sss=0., bump=0., bscale=20., var=0., vscale=3.):
    m=bpy.data.materials.new(name); m.use_nodes=True
    nt=m.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    c=srgb(col) if isinstance(col,str) else col
    b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    if coat: b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.04
    if trans: b.inputs['Transmission Weight'].default_value=trans
    if sss: b.inputs['Subsurface Weight'].default_value=sss; b.inputs['Subsurface Radius'].default_value=(.3,.2,.08)
    if emit: b.inputs['Emission Color'].default_value=(*(srgb(emit) if isinstance(emit,str) else emit),1); b.inputs['Emission Strength'].default_value=es
    if bump or var:
        geo=nt.nodes.new('ShaderNodeNewGeometry')
        if bump:
            n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=bscale; n.inputs['Detail'].default_value=6
            nt.links.new(geo.outputs['Position'],n.inputs['Vector'])
            bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=1/bscale
            nt.links.new(n.outputs[0],bp.inputs['Height']); nt.links.new(bp.outputs[0],b.inputs['Normal'])
        if var:
            n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=vscale; n.inputs['Detail'].default_value=8
            nt.links.new(geo.outputs['Position'],n.inputs['Vector'])
            r=nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.3; r.color_ramp.elements[1].position=.7
            r.color_ramp.elements[0].color=(*[x*(1-var) for x in c],1); r.color_ramp.elements[1].color=(*[min(1,x*(1+var)) for x in c],1)
            nt.links.new(n.outputs[0],r.inputs[0]); nt.links.new(r.outputs[0],b.inputs['Base Color'])
    return m

def link(ob, parent=None):
    bpy.context.scene.collection.objects.link(ob)
    if parent: ob.parent=parent
    return ob

def mesh(name, v, f, m=None, smooth=None, parent=None, mi=None):
    """v: Nx3, f: MxK int array (constant K) or list. smooth: auto-smooth angle in degrees."""
    me=bpy.data.meshes.new(name); v=np.asarray(v,np.float32)
    if isinstance(f,np.ndarray):
        k=f.shape[1]; me.vertices.add(len(v)); me.vertices.foreach_set('co',v.ravel())
        me.loops.add(f.size); me.loops.foreach_set('vertex_index',f.astype(np.int32).ravel())
        me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,f.size,k,dtype=np.int32))
        me.update(calc_edges=True)
    else: me.from_pydata(v.tolist(),[],f); me.update()
    for x in (m if isinstance(m,(list,tuple)) else [m]):
        if x: me.materials.append(x)
    if mi is not None: me.polygons.foreach_set('material_index',np.asarray(mi,np.int32))
    if smooth: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(smooth))
    return link(bpy.data.objects.new(name,me),parent)

def recalc(ob):
    b=bmesh.new(); b.from_mesh(ob.data); bmesh.ops.recalc_face_normals(b,faces=b.faces); b.to_mesh(ob.data); b.free(); return ob

def grid_faces(n,k,closed=False):
    i=np.arange(n-1)[:,None]; j=np.arange(k if closed else k-1)[None]; j2=(j+1)%k
    a=i*k+j; b=i*k+j2; return np.stack([a,b,b+k,a+k],-1).reshape(-1,4)

def box(name,c,s,m,bev=.0,rot=None,parent=None,seg=2):
    x,y,z=[q/2 for q in s]
    v=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    f=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    o=mesh(name,v,f,m,parent=parent); o.location=c
    if rot: o.rotation_euler=rot
    if bev: bevel(o,bev,seg)
    return o

def bevel(o,w,seg=2,ang=35):
    b=o.modifiers.new('b','BEVEL'); b.width=w; b.segments=seg; b.limit_method='ANGLE'; b.angle_limit=math.radians(ang)
    o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(50)); b.harden_normals=True; return o

def lathe(name,prof,m,n=48,parent=None,mi=None,smooth=35):
    """prof: [(radius, y)] revolved around the Y axis."""
    p=np.array(prof); a=np.linspace(0,2*np.pi,n,endpoint=False)
    v=np.stack([p[:,0][:,None]*np.cos(a),np.broadcast_to(p[:,1][:,None],(len(p),n)),p[:,0][:,None]*np.sin(a)],-1).reshape(-1,3)
    f=grid_faces(len(p),n,True)
    return recalc(mesh(name,v,f,m,smooth,parent,None if mi is None else np.repeat(mi,n)))

def prism(name,poly,axis,d,m,bev=0.,parent=None):
    """Extrude a 2D polygon. axis 'y': poly is (x,z); axis 'x': poly is (y,z)."""
    n=len(poly); v=[]
    for t in d: v+=[(p[0],t,p[1]) if axis=='y' else (t,p[0],p[1]) for p in poly]
    f=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
    o=recalc(mesh(name,v,f,m,parent=parent))
    if bev: bevel(o,bev)
    return o

def cut(ob,cutter):
    b=ob.modifiers.new('c','BOOLEAN'); b.object=cutter; b.operation='DIFFERENCE'; b.solver='EXACT'
    cutter.hide_render=True; cutter.hide_viewport=True

def interp(keys,x):
    """Monotone cubic through (x,y) keys."""
    k=np.array(sorted(keys)); X,Y=k[:,0],k[:,1]; h=np.diff(X); d=np.diff(Y)/h
    m=np.zeros(len(X)); m[0],m[-1]=d[0],d[-1]
    for i in range(1,len(X)-1): m[i]=0 if d[i-1]*d[i]<=0 else 2*d[i-1]*d[i]/(d[i-1]+d[i])
    x=np.clip(x,X[0],X[-1]); i=np.clip(np.searchsorted(X,x)-1,0,len(h)-1); t=(x-X[i])/h[i]
    return (2*t**3-3*t**2+1)*Y[i]+(t**3-2*t**2+t)*h[i]*m[i]+(-2*t**3+3*t**2)*Y[i+1]+(t**3-t**2)*h[i]*m[i+1]

def fillet(pts,rad,seg=4):
    out=[]; P=[np.array(p,float) for p in pts]
    for i,p in enumerate(P):
        r=rad[i]
        if i in(0,len(P)-1) or r==0: out+= [p] if i in(0,len(P)-1) else [p]*(seg+1); continue
        a=P[i-1]-p; b=P[i+1]-p; la,lb=np.linalg.norm(a),np.linalg.norm(b); r=min(r,la*.45,lb*.45)
        A=p+a/la*r; B=p+b/lb*r
        for t in np.linspace(0,1,seg+1): out.append((1-t)**2*A+2*t*(1-t)*p+t*t*B)
    return np.array(out)
