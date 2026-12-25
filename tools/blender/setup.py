from kit import *
def gpu():
    p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='METAL'; p.get_devices()
    for d in p.devices: d.use=d.type!='CPU'
def world_flat(c,s):
    w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; b=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND')
    b.inputs[0].default_value=(*c,1); b.inputs[1].default_value=s; return w,b
def aim(o,loc,t): o.location=loc; o.rotation_euler=(Vector(t)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
def area(loc,t,e,c,sz):
    l=bpy.data.lights.new('a','AREA'); l.energy=e; l.color=c; l.size=sz; o=link(bpy.data.objects.new('a',l)); aim(o,loc,t); return o
def sun(direction,e,c,ang=.6):
    l=bpy.data.lights.new('s','SUN'); l.energy=e; l.color=c; l.angle=math.radians(ang); o=link(bpy.data.objects.new('s',l)); o.rotation_euler=Vector(direction).to_track_quat('-Z','Y').to_euler(); return o
def camera(loc,t,f=35,fstop=None,focus=None,roll=0):
    c=bpy.data.cameras.new('c'); c.lens=f; c.clip_end=20000; o=link(bpy.data.objects.new('c',c)); aim(o,loc,t); bpy.context.scene.camera=o
    if roll: o.rotation_euler.rotate_axis('Z',roll)
    if fstop: c.dof.use_dof=True; c.dof.aperture_fstop=fstop; c.dof.focus_distance=focus or (Vector(t)-Vector(loc)).length
    return o
def render(path,w=1920,h=1080,spp=128,look='AgX - Medium High Contrast',exp=0.,vol=False):
    s=bpy.context.scene; s.render.engine='CYCLES'; gpu(); c=s.cycles; c.device='GPU'; c.samples=spp; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.adaptive_threshold=.02
    c.max_bounces=10; c.diffuse_bounces=5; c.volume_bounces=1; c.sample_clamp_indirect=8
    s.view_settings.view_transform='AgX'
    try: s.view_settings.look=look
    except Exception as e: print('look',e)
    s.view_settings.exposure=exp; s.render.resolution_x=w; s.render.resolution_y=h; s.render.filepath=path; s.render.image_settings.file_format='PNG'
    bpy.ops.render.render(write_still=True)
