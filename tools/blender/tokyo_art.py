"""City artwork: signs, posters, vending fronts, shop interiors and screens, drawn in Blender and saved as 1024 px atlas pages.
tokyo_art.py <outdir> [page ...]   pages: 0 vertical signs 8x2, 1 shop boards 2x8, 2 posters 4x2 + vending 4x1, 3 interiors 2x4, 4 screens 2x2"""
import sys, os, random
from kit import *
A=sys.argv[sys.argv.index('--')+1:]; OUT=A[0]; PAGES=[int(x) for x in A[1:]] or [0,1,2,3,4]; os.makedirs(OUT,exist_ok=True)
F='/System/Library/Fonts/'; FN=dict(heavy='ヒラギノ角ゴシック W9.ttc',bold='ヒラギノ角ゴシック W7.ttc',mid='ヒラギノ角ゴシック W5.ttc',round='ヒラギノ丸ゴ ProN W4.ttc',serif='ヒラギノ明朝 ProN.ttc')
def em(c,s=1.):
    k=f'e{c}{s}'; m=bpy.data.materials.get(k)
    if m: return m
    m=bpy.data.materials.new(k); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); e=nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value=(*srgb(c),1); e.inputs[1].default_value=s; o=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0],o.inputs[0]); return m
Z=[0.]
def zz(): Z[0]+=.002; return Z[0]
def rect(x0,y0,x1,y1,c,s=1.): z=zz(); return mesh('r',[(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)],[(0,1,2,3)],em(c,s))
def frame(x0,y0,x1,y1,w,c,s=1.): rect(x0,y0,x1,y0+w,c,s); rect(x0,y1-w,x1,y1,c,s); rect(x0,y0,x0+w,y1,c,s); rect(x1-w,y0,x1,y1,c,s)
def disc(x,y,r,c,s=1.,n=40,k=1.): z=zz(); return mesh('d',[(x+r*math.cos(i/n*6.2832),y+r*k*math.sin(i/n*6.2832),z) for i in range(n)],[tuple(range(n))],em(c,s))
def text(t,x,y,h,c,font='heavy',s=1.,w=None,tube=0.):
    """Centred line, h tall, squeezed to width w. tube>0 draws glowing glass outlines instead of solid letters."""
    p=F+FN[font]; f=next((q for q in bpy.data.fonts if q.filepath==p),None) or bpy.data.fonts.load(p); cu=bpy.data.curves.new('t','FONT'); cu.body=t; cu.font=f; cu.size=1; cu.align_x='CENTER'; cu.align_y='CENTER'
    if tube: cu.fill_mode='NONE'; cu.bevel_depth=tube; cu.bevel_resolution=2
    o=link(bpy.data.objects.new('t',cu)); cu.materials.append(em(c,s)); bpy.context.view_layer.update(); bb=np.array(o.bound_box); dx,dy=(bb[:,0].max()-bb[:,0].min()),(bb[:,1].max()-bb[:,1].min()); cx,cy=(bb[:,0].max()+bb[:,0].min())/2,(bb[:,1].max()+bb[:,1].min())/2
    k=h; kx=min(k,(w/dx) if w else k); o.scale=(kx,k,1); o.location=(x-cx*kx,y-cy*k,zz()+.02); 
    if tube: Z[0]+=.05
    return o
def vtext(t,x,y0,y1,w,c,font='heavy',s=1.,tube=0.):
    n=len(t); st=(y1-y0)/n
    for i,ch in enumerate(t):
        o=text(ch,x,y1-(i+.5)*st,min(st*.92,w),c,font,s,w,tube)
        if ch=='ー': o.rotation_euler=(0,0,math.pi/2); bb=np.array(o.bound_box); cx,cy=(bb[:,0].max()+bb[:,0].min())/2,(bb[:,1].max()+bb[:,1].min())/2; k=o.scale[1]; o.scale=(k,k,1); o.location=(x+cy*k,y1-(i+.5)*st-cx*k,o.location[2])
def shot(name,w,h,px,py,samples=16,engine='BLENDER_EEVEE'):
    sc=bpy.context.scene; cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=max(w,h); o=link(bpy.data.objects.new('c',cam)); o.location=(w/2,h/2,Z[0]+20); cam.clip_end=1000; sc.camera=o; go(name,px,py,samples,engine)
def go(name,px,py,samples,engine):
    sc=bpy.context.scene; r=sc.render; r.engine=engine; r.resolution_x=px; r.resolution_y=py; r.resolution_percentage=100; sc.view_settings.view_transform='Standard'; r.image_settings.file_format='PNG'; r.filepath=f'{OUT}/{name}.png'
    if engine=='CYCLES': sc.cycles.samples=samples; sc.cycles.use_denoising=True; sc.cycles.device='CPU'; sc.cycles.max_bounces=5
    else: sc.eevee.taa_render_samples=samples
    if not sc.world: sc.world=bpy.data.worlds.new('w')
    sc.world.use_nodes=True; bg=sc.world.node_tree.nodes.get('Background') or sc.world.node_tree.nodes.new('ShaderNodeBackground'); bg.inputs[0].default_value=(0,0,0,1); bpy.ops.render.render(write_still=True)
def start(): reset(); Z[0]=0.; bpy.context.preferences.edit.use_global_undo=False
R=random.Random(5)
def stars(x0,y0,x1,y1,n,c,s=1.):
    for _ in range(n): disc(R.uniform(x0,x1),R.uniform(y0,y1),R.uniform(.01,.03),c,s,10)
if 0 in PAGES:
    start(); W=['ラーメン','居酒屋','カラオケ','焼肉','寿司処','純喫茶','ホテル','くすり','麻雀','大衆酒場','スナック','電気街','ゲーム','古本','サウナ','占い館']
    # background, letters, style: b lightbox, n neon tubes on dark, r reversed with a border
    ST=[('#d3170f','#ffe9c8','b'),('#0a0a0d','#ff5a1c','n'),('#0b0820','#ff3fa4','n'),('#fff3dc','#c4120a','b'),('#103a86','#ffffff','b'),('#0d0a08','#ffb347','n'),('#0a0714','#8f5bff','n'),('#f4fff8','#0b8f4a','b'),('#0c1a10','#3dff9a','n'),('#fff1cf','#1a1208','r'),('#1a0618','#ff62c0','n'),('#ffd21f','#0f0f12','b'),('#06121c','#35e0ff','n'),('#f7f2e6','#23408f','r'),('#0a1c30','#5fd0ff','n'),('#2a0838','#ffd84a','r')]
    for i,(t,(bg,fg,k)) in enumerate(zip(W,ST)):
        x,y=i%8,4*(1-i//8); rect(x,y,x+1,y+4,bg,.9 if k!='n' else .35)
        if k=='n': frame(x+.05,y+.05,x+.95,y+3.95,.022,fg,1.); vtext(t,x+.5,y+.25,y+3.75,.74,fg,'round',1.3,.022)
        elif k=='r': frame(x+.06,y+.06,x+.94,y+3.94,.035,fg); vtext(t,x+.5,y+.62,y+3.8,.72,fg,'serif' if i==9 else 'heavy'); disc(x+.5,y+.36,.20,fg); text(['酒','営','夜','本','福'][i%5],x+.5,y+.36,.24,bg,'bold')
        else: vtext(t,x+.5,y+.75,y+3.85,.80,fg); rect(x,y,x+1,y+.62,fg); text(['24時間','営業中','2F','B1F','3F→'][i%5],x+.5,y+.31,.26,bg,'bold',w=.86)
    shot('p0',8,8,1024,1024,48)
if 1 in PAGES:
    start(); W=['中華そば 龍','元祖 とんこつ','大衆酒場 まる','純喫茶 ルナ','くすり・化粧品','カメラ 時計','串カツ 焼鳥','ゲームセンター','カレーハウス','まんぷく食堂','花と緑','立ち飲み処','牛丼 うどん','カプセルホテル','レコード 楽器','質・買取']
    ST=[('#b3110a','#ffe27a','heavy'),('#141110','#ff8a2a','serif'),('#f3e2bf','#7a1408','serif'),('#3a1f14','#ffd9a0','round'),('#ffffff','#0a8a3c','heavy'),('#ffd400','#111111','heavy'),('#5a0f0a','#ffffff','heavy'),('#12103a','#4ff0ff','round'),('#ff8a00','#4a1400','heavy'),('#fff6e6','#d01818','heavy'),('#eafff0','#1f7a3a','round'),('#0e1420','#ffffff','serif'),('#e85a10','#ffffff','heavy'),('#0a2a4a','#bfe8ff','bold'),('#18181c','#ff4f7a','bold'),('#d00f2a','#fff200','heavy')]
    for i,(t,(bg,fg,fo)) in enumerate(zip(W,ST)):
        x,y=(i%2)*4,7-i//2; rect(x,y,x+4,y+1,bg,.95); 
        if i%3==0: rect(x,y,x+4,y+.09,fg); rect(x,y+.91,x+4,y+1,fg)
        if i%3==1: frame(x+.05,y+.06,x+3.95,y+.94,.03,fg)
        if i%4==2: disc(x+.52,y+.5,.36,fg); text(t[0],x+.52,y+.5,.44,bg,'bold'); text(t,x+2.4,y+.5,.62,fg,fo,w=2.7)
        elif fo=='round': text(t,x+2,y+.5,.58,fg,fo,1.2,3.4,.022 if i==7 else 0)
        else: text(t,x+2,y+.52,.66,fg,fo,w=3.6)
    shot('p1',8,8,1024,1024,48)
if 2 in PAGES:
    start()
    for i in range(8):
        x,y=(i%4)*2,6-(i//4)*2; bg=['#f3ead6','#ffd31a','#101418','#c81e12','#e8f4ff','#1b5a34','#ffffff','#ff7ab0'][i]; fg=['#b01208','#c00a0a','#ffb020','#ffffff','#0a4aa0','#fff3c0','#111111','#ffffff'][i]; rect(x,y,x+2,y+2,bg)
        if i in(0,2,5): # menu: rows of dishes and prices
            text(['お品書き','','本日のおすすめ','','','珈琲 甘味'][i],x+1,y+1.72,.26,fg,'serif',w=1.7)
            for r in range(6): text(R.choice(['醤油ラーメン','味噌','餃子','生ビール','唐揚げ','枝豆','焼そば','珈琲','紅茶','冷奴','おでん','刺身']),x+.62,y+1.42-r*.24,.15,fg,'mid',w=1.0); text(f'{R.randrange(28,98)*10}円',x+1.55,y+1.42-r*.24,.15,fg,'mid')
        elif i==1: text('大特価',x+1,y+1.35,.62,fg,w=1.8); text('50%',x+1,y+.62,.80,'#111111',w=1.7); 
        elif i==3: disc(x+1,y+1,.82,fg); disc(x+1,y+1,.74,bg); text('祭',x+1,y+1,.95,fg,'serif')
        elif i==4: text('夏',x+.55,y+1.35,.8,fg); [disc(x+1.35+R.uniform(-.3,.3),y+.6+R.uniform(-.3,.7),R.uniform(.05,.2),R.choice(['#35b0ff','#0a4aa0','#9fe0ff'])) for _ in range(16)]
        elif i==6: disc(x+1,y+1.15,.55,'#e21a1a'); text('東京',x+1,y+.32,.36,fg,w=1.4)
        else: text('LIVE',x+1,y+1.45,.5,fg,w=1.6); [rect(x+.2+j*.2,y+.2,x+.33+j*.2,y+.3+R.uniform(.1,.7),fg) for j in range(8)]
    for i in range(4): # vending machines, 1:2
        x=i*2; body=['#e9ecef','#c5121a','#1657b8','#f4f4f0'][i]; rect(x,0,x+2,4,body,.35); rect(x+.12,1.62,x+1.88,3.86,'#f8fbff',1.); rect(x+.12,3.52,x+1.88,3.86,['#1657b8','#ffffff','#ffffff','#e2570f'][i]); text(['つめた〜い','あったか〜い','飲料','おいしい水'][i],x+1,3.69,.2,['#ffffff','#c5121a','#1657b8','#ffffff'][i],'heavy',w=1.6)
        for r in range(3):
            y=2.86-r*.57
            rect(x+.12,y-.06,x+1.88,y-.03,'#8a9098',.6)
            for j in range(8):
                cx=x+.25+j*.215; c=R.choice(['#d01818','#1657b8','#118a3a','#f2a20a','#5a2a10','#ffffff','#10a0c0','#7a1fa0','#111111','#e85a10']); 
                if (r+i)%3==1: rect(cx-.055,y,cx+.055,y+.36,c,.9); rect(cx-.03,y+.36,cx+.03,y+.44,'#f0f0f0',.8); rect(cx-.055,y+.12,cx+.055,y+.24,'#ffffff',.85)
                else: rect(cx-.065,y,cx+.065,y+.29,c,.9); rect(cx-.065,y+.10,cx+.065,y+.16,'#ffffff',.8)
                rect(cx-.05,y-.12,cx+.05,y-.08,R.choice(['#2a7aff','#ff3a2a','#2a7aff']),1.)
        rect(x+.25,.35,x+1.3,.85,'#0a0b0d',.6); rect(x+1.5,.9,x+1.8,1.45,'#22252a',.8); rect(x+1.55,1.2,x+1.75,1.38,'#7affb0',.9); text('100円',x+.75,1.2,.26,'#ffffff' if i in(1,2) else '#c01010','heavy',w=1.1)
    shot('p2',8,8,1024,1024,32)
def pbr(c,r=.5,m=0.,e=0.): 
    k=f'q{c}{r}{m}{e}'; q=bpy.data.materials.get(k); return q or mat(k,c,r,m,emit=c if e else None,es=e)
if 3 in PAGES:
    PAL=dict(shop=['#d01818','#1657b8','#118a3a','#f2a20a','#ffffff','#10a0c0','#e85a10','#f6e04a','#7a1fa0'],book=['#7a2a1a','#274a78','#d8c8a0','#3a5a3a','#b04a2a','#e8e0d0','#222830'],drug=['#ffffff','#eaf4ff','#ff9ac0','#9ae0ff','#ffe08a','#8affb0','#ff5a5a'],wear=['#20242c','#8a8f98','#c8b8a0','#4a3a30','#e8e4dc','#6a2a2a','#2a4a6a'],bottle=['#3a5a1a','#7a4a10','#101418','#c8e0d0','#b08030','#5a1010'])
    for k in range(8):
        start(); R=random.Random(40+k); wl,fl,lc,ls=[('#c9cccc','#9a9ea2','#f4faff',2.6),('#8a4a22','#3a2418','#ffc27a',6),('#15122a','#1a1626','#b070ff',2.2),('#cfd4d6','#a8b0b6','#f6fbff',2.6),('#d8c8a8','#6a4a30','#ffe2b8',6),('#5a3a26','#3a2618','#ffb870',5),('#e4ded4','#8a7a68','#fff0dc',8),('#6a3418','#2a1a12','#ffa860',5)][k]
        # room 5 wide (x), 6 deep (y), 2.8 high; the camera stands in the window
        box('fl',(0,3,-.05),(5,6,.1),pbr(fl,.25)); box('cl',(0,3,2.85),(5,6,.1),pbr(wl,.8)); box('bk',(0,6.05,1.4),(5,.1,2.8),pbr(wl,.7)); [box('sd',(s*2.55,3,1.4),(.1,6,2.8),pbr(wl,.7)) for s in(1,-1)]
        for y in(1.,2.7,4.4): [box('lt',(x,y,2.78),(1.3,.18,.05),pbr(lc,.5,0,ls*2.2)) for x in((-1.5,0,1.5) if k in(0,3,6) else (-1.2,1.2))]
        def shelf(cx,cy,w,ax,pal,h=2.1,rows=5,sz=(.10,.26)):
            """ax 0: runs along x facing the camera; 1: runs along y (side wall or gondola)."""
            d=.42; box('sh',(cx,cy,h/2),((w,d,h) if ax==0 else (d,w,h)),pbr('#9aa0a4' if k in(0,3) else '#4a2e1c',.6)) if False else None
            for r in range(rows):
                z=.12+r*h/rows; box('b',(cx,cy,z),((w,d,.03) if ax==0 else (d,w,.03)),pbr('#e6e8ea' if k in(0,3) else '#5a3a24',.5)); t=-w/2+.04
                while t<w/2-.05:
                    g=R.randrange(2,6); c=R.choice(pal); bw=R.uniform(*sz)*.6; bh=R.uniform(.45,.88)*h/rows-.05
                    for _ in range(g):
                        if t>w/2-.05: break
                        for f in((-1,) if ax==0 else (1,-1)): box('p',((cx+t,cy+f*.12,z+.02+bh/2) if ax==0 else (cx+f*.13,cy+t,z+.02+bh/2)),((bw*.9,.16,bh) if ax==0 else (.16,bw*.9,bh)),pbr(c,.4))
                        t+=bw
                    t+=.01
            for e in(-1,1): box('e',((cx+e*w/2,cy,h/2) if ax==0 else (cx,cy+e*w/2,h/2)),((.03,d,h) if ax==0 else (d,.03,h)),pbr('#d8dadc' if k in(0,3) else '#4a2e1c',.5))
        if k in(0,3): shelf(0,5.7,4.8,0,PAL['shop' if k==0 else 'drug']); shelf(-1.2,3.2,3.4,1,PAL['shop' if k==0 else 'drug'],1.45,4); shelf(.6,3.2,3.4,1,PAL['shop' if k==0 else 'drug'],1.45,4); shelf(2.3,3.2,4.6,1,PAL['drug']); shelf(-2.3,3.4,4.4,1,PAL['shop']); [box('pr',(x,1.2,2.35),(.7,.02,.3),pbr(c,.5,0,1.5)) for x,c in((-1.2,'#ff3a2a'),(.6,'#ffd400'),(2.0,'#2a8aff'))]
        elif k in(1,7,5): # counters
            box('ct',(.1,3.0,.98),(4.2,.55,.08),pbr('#8a5430',.3)); box('cf',(.1,2.85,.48),(4.2,.1,.95),pbr('#5a3018',.5)); shelf(0,5.75,4.6,0,PAL['bottle'],2.2,4,(.08,.12)); [tobj_(x) for x in()]
            for x in(-1.6,-.8,0.,.8,1.6): box('st',(x,2.2,.62),(.34,.34,.07),pbr('#b01810' if k!=5 else '#3a2418',.5),.03); box('sl',(x,2.2,.3),(.06,.06,.6),pbr('#a0a4a8',.3,1)); box('bw',(x+.1,2.95,1.07),(.2,.2,.1),pbr('#e8e0d0',.3),.03)
            if k!=5: 
                for x in(-2.,-1.2,-.4,.4,1.2,2.): o=lathe('ln',[(0,-.2),(.1,-.19),(.17,-.1),(.19,0),(.17,.1),(.1,.19),(0,.2)],pbr('#ff3a14',.6,0,3.2),14); o.rotation_euler=(math.pi/2,0,0); o.location=(x,1.8,2.3)
                for i in range(13): box('mn',(-2.1+i*.35,5.4,2.35),(.24,.02,.62),pbr(R.choice(['#fff4d8','#fff4d8','#ffe08a']),.6,0,.5))
            else: [box('tb',(x,1.2,.72),(.7,.7,.05),pbr('#6a4024',.3),.02) for x in(-1.5,1.4)]; [box('lp',(x,2.6,2.0),(.3,.3,.2),pbr('#ffcf8a',.5,0,8),.06) for x in(-1.4,0,1.4)]
            for x in(-1.1,.5,1.5): box('ck',(x,4.0,1.15),(.42,.26,.7),pbr(R.choice(['#f0f0f0','#20242c']),.8),.1); box('hd',(x,4.0,1.62),(.18,.2,.24),pbr('#c89878',.6),.09)
        elif k==2: # arcade
            for y in(1.4,2.7,4.0,5.3):
                for x in(-1.9,-.65,.65,1.9): c=R.choice(['#ff3fa4','#35e0ff','#ffd84a','#7a5bff','#3dff9a']); box('m',(x,y,.45),(.95,.85,.9),pbr(c,.4,0,.35),.04); box('g',(x,y,1.4),(.9,.8,.95),pbr('#8a5a9a',.4,0,.22)); box('t',(x,y,2.02),(.98,.88,.26),pbr(c,.4,0,1.1),.03); [box('q',(x+R.uniform(-.35,.35),y-.41,1.05+R.uniform(0,.25)),(.14,.05,.14),pbr(R.choice(PAL['shop']),.6,0,.7),.03) for _ in range(9)]
        elif k==4: shelf(0,5.7,4.8,0,PAL['book'],2.5,7,(.05,.09)); shelf(-2.3,3.2,5,1,PAL['book'],2.5,7,(.05,.09)); shelf(2.3,3.2,5,1,PAL['book'],2.5,7,(.05,.09)); shelf(0,3.4,3.,1,PAL['book'],1.2,3,(.05,.12)); box('tb',(0,1.2,.6),(2.6,.9,.08),pbr('#8a5a34',.4)); [box('bk',(R.uniform(-1.2,1.2),1.2+R.uniform(-.3,.3),.68+R.uniform(0,.1)),(.2,.28,.08),pbr(R.choice(PAL['book']),.5)) for _ in range(26)]
        else: # clothes
            for y in(2.,3.8): 
                for x in(-1.5,1.3):
                    box('rl',(x,y,1.55),(1.7,.03,.03),pbr('#c0c4c8',.2,1)); [box('cl',(x-.8+i*.075,y,1.12),(.05,.42,.8),pbr(R.choice(PAL['wear']),.85),.02) for i in range(22)]
            shelf(0,5.7,4.6,0,PAL['wear'],2.2,5,(.3,.4)); 
            for x in(-1.9,2.): box('bd',(x,.9,1.15),(.42,.24,.62),pbr(R.choice(['#2a4a6a','#c8b8a0','#6a2a2a']),.8),.09); box('lg',(x,.9,.45),(.3,.2,.85),pbr('#20242c',.8),.06); box('hd',(x,.9,1.62),(.17,.2,.24),pbr('#e8e0d8',.4),.09)
        cam=bpy.data.cameras.new('c'); cam.lens_unit='FOV'; cam.angle=math.radians(94); o=link(bpy.data.objects.new('c',cam)); o.location=(0,-4,1.4); o.rotation_euler=(math.pi/2,0,0); cam.angle=2*math.atan(.70); bpy.context.scene.camera=o; go(f'i{k}',512,256,40,'CYCLES')
if 4 in PAGES:
    start()
    # night bay, abstract waves, portrait of a car's tail light, geometric fashion board
    x,y=0,4; [rect(x,y+i*.1,x+4,y+i*.1+.11,'#%02x%02x%02x'%(int(255*(1-i/40)**.6),int(130*(1-i/40)+20),int(60+150*i/40))) for i in range(40)]; disc(x+2,y+1.7,.85,'#fff0b0',1.2,64); [rect(x+.9,y+1.0+i*.17,x+3.1,y+1.04+i*.17+.02*i*0,'#e0486a') for i in range(5)]; rect(x,y,x+4,y+.95,'#1a1038'); [rect(x+R.uniform(1.,2.8),y+j*.06,x+R.uniform(2.9,3.2),y+j*.06+.02,'#ffb070') for j in range(14)]; text('夕焼け',x+2,y+3.35,.62,'#ffffff','serif',w=2.6)
    x,y=4,4; rect(x,y,x+4,y+4,'#06101e'); [disc(x+2+math.cos(i*.42)*i*.045,y+2.1+math.sin(i*.42)*i*.045,.05+i*.006,['#35e0ff','#ff3fa4','#7a5bff','#ffd84a'][i%4],1.2,20) for i in range(44)]; text('未来',x+2,y+2.1,1.2,'#ffffff','heavy')
    x,y=0,0; rect(x,y,x+4,y+4,'#f0e7da'); disc(x+2.7,y+2.3,1.35,'#e0301e'); rect(x+.3,y+.3,x+.42,y+3.7,'#16140f'); vtext('秋の味覚',x+1.,y+.5,y+3.6,.7,'#16140f','serif'); 
    x,y=4,0; rect(x,y,x+4,y+4,'#ff2a6a'); [rect(x+i*.5,y,x+i*.5+.25,y+4,'#ff5a8a') for i in range(8)]; disc(x+2,y+2.2,1.3,'#ffe14a'); text('NEON',x+2,y+2.4,1.0,'#12103a','heavy',w=2.8); text('歌 と 踊り',x+2,y+1.55,.42,'#12103a','bold'); text('毎夜 開催',x+2,y+.5,.5,'#ffffff','heavy',w=2.8)
    shot('p4',8,8,1024,1024,32)
print('ART done')
