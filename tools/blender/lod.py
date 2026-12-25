"""Distance versions of heavy meshes. lod.py out.agp in.agp name:tris ...   -> meshes called <name>_l
Works on the packed vertices, so colours, materials and texture coordinates survive."""
import sys, struct, bpy, numpy as np
a=sys.argv[sys.argv.index('--')+1:]; b=open(a[1],'rb').read(); n,vb=struct.unpack('<II',b[4:12]); VT=np.dtype([('p','<f4',3),('n','i1',4),('c','u1',4),('m','u1',4),('u','<f4',2)])
def exact(n):
    """Directions of mirror-like surfaces, to full precision: folded onto a square (offset by 4 to tell them from texture coordinates)."""
    p=n[:,:2]/np.abs(n).sum(1)[:,None]; w=(1-np.abs(p[:,::-1]))*np.where(p>=0,1.,-1.); return np.where(n[:,2:]>=0,p,w)+4.
M={}; vo=0; io=0
for i in range(n):
    o=16+48*i; nm=b[o:o+16].rstrip(b'\0').decode(); vc,ic=struct.unpack('<II',b[o+16:o+24]); M[nm]=(vo,vc,io,ic); vo+=vc; io+=ic
V=np.frombuffer(b,VT,vo,16+48*n); I=np.frombuffer(b,'<u4',io,16+48*n+vb); out=[]
for spec in a[2:]:
    nm,tris=spec.split(':'); tris=int(tris); v0,vc,i0,ic=M[nm]; v=V[v0:v0+vc]; t=I[i0:i0+ic].reshape(-1,3)
    # weld by position, keep per-corner data as attributes
    key=np.round(v['p']*2000).astype(np.int64); _,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); inv=inv.ravel(); f=inv[t]; ok=(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2]); f=f[ok]; t=t[ok]
    me=bpy.data.meshes.new(nm); me.from_pydata(v['p'][first].tolist(),[],f.tolist()); q=t.ravel(); mats,mi=np.unique(v['m'][t[:,0]],axis=0,return_inverse=True); mi=mi.ravel()
    for k in range(len(mats)): me.materials.append(bpy.data.materials.new(f'{k}'))
    me.polygons.foreach_set('material_index',mi.astype(np.int32)); uv=me.uv_layers.new(name='u'); uv.data.foreach_set('uv',v['u'][q].ravel()); ca=me.color_attributes.new('c','BYTE_COLOR','CORNER'); ca.data.foreach_set('color_srgb',(np.concatenate([v['c'][q][:,:3],np.maximum(v['n'][q][:,3:4],0).astype(np.int32)*2],1)/255.).astype(np.float32).ravel())
    al=v['c'][t[:,0],3]
    me.polygons.foreach_set('use_smooth',[True]*len(f)); me.validate(); me.set_sharp_from_angle(angle=.7); o=bpy.data.objects.new(nm,me); bpy.context.collection.objects.link(o); d=o.modifiers.new('d','DECIMATE'); d.ratio=min(1,tris/len(f)); e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()); r=bpy.data.meshes.new_from_object(e); r.set_sharp_from_angle(angle=.7); r.calc_loop_triangles(); nt=len(r.loop_triangles)
    li=np.empty(nt*3,np.int32); r.loop_triangles.foreach_get('loops',li); vi=np.empty(nt*3,np.int32); r.loop_triangles.foreach_get('vertices',vi); mm=np.empty(nt,np.int32); r.loop_triangles.foreach_get('material_index',mm); co=np.empty(len(r.vertices)*3,np.float32); r.vertices.foreach_get('co',co); cn=np.empty(len(r.loops)*3,np.float32); r.corner_normals.foreach_get('vector',cn); u=np.empty(len(r.loops)*2,np.float32); r.uv_layers['u'].data.foreach_get('uv',u); c=np.empty(len(r.loops)*4,np.float32); r.color_attributes['c'].data.foreach_get('color_srgb',c)
    w=np.zeros(nt*3,VT); w['p']=co.reshape(-1,3)[vi]; w['n'][:,:3]=np.round(cn.reshape(-1,3)[li]*127); c=np.clip(c.reshape(-1,4)[li]*255+.5,0,255); w['n'][:,3]=np.minimum(c[:,3]/2,127); w['c'][:,:3]=c[:,:3]; w['c'][:,3]=255; w['m']=mats[mm].repeat(3,0); w['u']=u.reshape(-1,2)[li]
    q=np.isin(w['m'][:,3],(4,11)); N_=cn.reshape(-1,3)[li][q].astype(float); N_/=np.linalg.norm(N_,axis=1)[:,None]+1e-9; w['u'][q]=exact(N_)
    raw=w.view(np.dtype((np.void,32))).ravel(); _,ix,iv=np.unique(raw,return_index=True,return_inverse=True); W=w[ix]; out.append((nm+'_l',W,iv.ravel().astype('<u4'))); print(f'LOD {nm} {ic//3} -> {nt} tris, {len(W)} verts')
with open(a[0],'wb') as f:
    vt=sum(len(x[1]) for x in out)*32; f.write(b'AGP2'+struct.pack('<III',len(out),vt,0))
    for nm,W,i in out: f.write(nm.encode().ljust(16,b'\0')+struct.pack('<II6f',len(W),len(i),*W['p'].min(0).tolist(),*W['p'].max(0).tolist()))
    for _,W,_i in out: f.write(W.tobytes())
    for _,W,i in out: f.write(i.tobytes())
