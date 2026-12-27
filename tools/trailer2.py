#!/usr/bin/env python3
"""The second trailer (26 Dec): garage, meters, camera views, replay and Photo Mode as they are on the page. Same commands and rules as trailer.py.
`page:` shots are filmed by tools/pagecam/scenes.mjs (`ui draft|4k [names]`, one at a time, game on port 8123); `photo:` shots are finished photos."""
import math,os,random,shutil,struct,subprocess as sp,sys,wave
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import trailer as t
W=t.W;t.PLANS='tools/runs/trailer2';t.AREA=os.environ.get('AREA','2');t.SEED=os.environ.get('SEED','7')
C='clear'
t.RUNS={'co22':('coast',22,2,C),'co33':('coast',33,4,C),'co41':('coast',41,5,C),'co47':('coast',47,0,C),'co26':('coast',26,5,'storm'),'co52':('coast',52,1,C),
 'pa24':('pass',24,4,C),'pa31':('pass',31,5,C),'pa38':('pass',38,2,C),'pa44':('pass',44,3,C),'pa28':('pass',28,1,'mist'),'pa40':('pass',40,0,'mist'),
 'ci21':('city',21,4,'rain'),'ci25':('city',25,0,'rain'),'ci30':('city',30,2,'rain'),'ci34':('city',34,5,'rain'),'ci45':('city',45,1,'rain'),'ci17':('city',17,3,'storm'),
 'br24':('bridge',24,0,'storm'),'br30':('bridge',30,4,'rain'),'br39':('bridge',39,3,C),'br47':('bridge',47,5,C),'tu16':('coast',16,5,C),'tu35':('pass',35,1,C)}
t.RUNS.update({'ci3':('city',3,5,'rain'),'ci9':('city',9,5,'rain'),'co31':('coast',31,5,C),'pa22':('pass',22,5,C),'co12':('coast',12,5,C)})
B=t.BAR
# The intro, bars 1 to 9: one camera goes once around Nocturne. It starts in slow motion in the neon rain; then the world changes on the beat while the car
# keeps its place in the picture (`body:` is bolted to it), and it ends behind the car, where the nitro lights and the name comes in.
def orbit(b,run,at,n,slow=''):
    a=lambda x:30+(x-1)*4 if x<3 else 38+(x-3)*31.5
    return(b,run,at,None,f'body:{a(b):g}>{a(b+n):g},1.25,{"5.2>5.0" if b<3 else "5.4"},42,0.62',slow)
INTRO=[orbit(1,'ci3',14.35,2,'0.315'),orbit(3,'pa22',9.0,.5),orbit(3.5,'co31',7.4,.5),orbit(4,'co31',46.55,.5),orbit(4.5,'co31',29.2,.5),orbit(5,'co26',14.9,.25,'strike'),orbit(5.25,'pa22',22.2,.25),
 orbit(5.5,'ci34',18.6,.25),orbit(5.75,'br47',8.2,.25),orbit(6,'pa31',8.75,.25),orbit(6.25,'co12',20.9,.25),orbit(6.5,'ci9',10.9,.5),(7,'ci9',15.6,None,'drone:212>180,1.5>3.4,6>9.5,44,1.5>2.3','0.35>0.6')]
LATE=4 # everything after the intro was timed from bar 5
t.SHOTS=INTRO+[(b+LATE,*x) for b,*x in[
 (5,'garage',0,None,'page:garage',''),
 (9,'pa38',19.0,None,'drone:35>-10,3.0>2.0,8.5>7,42',''),
 (10,'co33',12.2,None,'seat:0',''),
 (11,'ci25',9.8,None,'drone:215>165,4.6>3.0,9.5>8,46',''),
 (12,'tu35',10.6,None,'drone:205>165,2>4,8.5,44',''),
 (13,'br47',8.0,None,'drone:75>120,2.4,7.5,42',''),
 (14,'co47',17.4,None,'body:48,0.4,2.4,46,0.3',''),
 (14.5,'ci21',12.0,None,'rig:-30>-62,1.5,6.4,42',''),
 (15,'pa40',8.4,None,'seat:0',''),
 (16,'co41',19.2,None,'seat:0',''),
 (17,'pa44',12.0,None,'view:0',''),
 *[(21+k,'ci21',13.4+k*B,None,f'view:{k}','') for k in range(4)],
 (25,'replay',0,None,'page:replay',''),
 (27,'photo',0,None,'page:photo',''),
 *[(31+k/2,f'photo{k}',0,None,f'photo:{k}','') for k in range(4)],
 (33,'tu16',16.9,None,'rig:186>176,1.8,6.6,54',''),
 (35,'ci17',11.0,None,'seat:0',''),
 (36,'co26',14.9,None,'rig:180,0.7,4.6>5.8,54>62','strike'),
 (37,'br24',5.0,None,'drone:200>165,5.5>4,10.5,44',''),
 (38,'pa24',9.6,None,'drone:-50>-12,2.6>1.9,7.5>6.5,42',''),
 (39,'ci30',13.6,None,'seat:0',''),
 (40,'co52',20.2,None,'rig:190>176,1.8,6.2,54',''),
 (40.5,'ci45',9.0,None,'drone:-40>-75,2.2,7,44',''),
 (41,'pa28',15.4,None,'rig:188>174,1.8,6.4,52',''),
 (42,'br30',21.2,None,'rig:182,1.7,6>7,54>60',''),
 (43,'pa31',20.4,None,'rig:35>0,1.7,6.8>5.6,40',''),
 (44,'ci34',16.8,None,'rig:182>176,1.8,6>7.5,54>60',''),
 (45,'br47',17.0,None,'drone:181,1.7>7,6.6>15,42,1.7>4.0','0.8>0.35'),
]]
t.END=49+LATE;t.TITLE=45.25+LATE;t.OPEN=.12
t.CAPTIONS=[(7,1.95,'t_title',.14)]+[(b+LATE,d,w) for b,d,w in[(5.5,3.0,'garage'),(9.25,2.5,'road'),(17.5,3.0,'combo'),*[(21+k+.04,.9,f'v{k}') for k in range(4)],(25.25,1.6,'replay'),(27.1,1.7,'photo'),(35.25,2.5,'sky')]]
t.MUSIC='1=0,3=0.2,5=0.5,7=0.7,9=1,25=0,29=0.3,31=0.6,33=dusk,33=1,45=0'
# the intro has its own stretch of the same score: its third bar is heard first, so that the name (bar 7) falls on the start of a phrase, after the rise
INTRO_MUSIC='1=0,5=0.6,6=0.7,9=1'
def score():
    import numpy as np,wave
    rate=48000;bar=B*rate;t.play(f'{W}/music.wav',49+1,t.MUSIC);t.play(f'{W}/intro.wav',12,INTRO_MUSIC);old,new=t.wav(f'{W}/music.wav'),t.wav(f'{W}/intro.wav')
    n=round(LATE*2*bar);f=1600;new=new[round(2*bar):][:n+f].copy();rest=old[round(4*bar):].copy();new[-f:]*=np.linspace(1,0,f)[:,None];rest[:f]*=np.linspace(0,1,f)[:,None]**.5
    out=np.zeros((n+len(rest),2),np.float32);out[:n+f]+=new;out[n:]+=rest
    # two deep hits, on the first picture and on the name
    for b,loud in((1,.30),(7,.42)):
        k=np.arange(round(1.9*rate))/rate;f0=2*np.pi*np.cumsum(34+46*np.exp(-k/.07))/rate;hit=loud*np.sin(f0)*np.exp(-k/.55)*np.minimum(1,k/.004);s=round((b-1)*bar);out[s:s+len(k)]+=hit[:,None]
    w=wave.open(f'{W}/music.wav','wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(rate);w.writeframes((np.clip(out,-1,1)*32767).astype('<i2').tobytes());w.close()
t.score=score
late=lambda first,at,v:([x for x,_ in first]+[x+LATE for x in at],[y for _,y in first]+v)
# just before the name the music steps back and leaves the nitro alone
t.LIFT=late([(1,2.8),(2.95,3.4),(3,1.1),(6.70,1.15),(6.76,.35),(6.98,.30),(7,1.15),(8.97,1.1)],[5,8.96,9,24.96,25.3,30,32.9,33,44.97,45.1,49],[1.3,1.25,1,1,2.1,1.8,1.3,1,1,2.0,2.0])
t.LEVEL=late([(1,.95),(3,.6),(6.45,.6),(6.5,.95),(6.98,1),(7,.5),(8.97,.5)],[5,8.95,9,16.9,17,24.9,25,32.9,33,44.9,45,46.5],[.8,.8,.5,.5,.62,.62,.8,.8,.5,.55,.5,.0])
WORDS={'garage':'Pick your car|and make it yours','road':'A new road every run','combo':'Chain the drifts|fill the nitro and burn it','v0':'Chase view','v1':'Low view','v2':'High view','v3':'Bonnet view',
 '^replay':'Watch it again|your best drifts, filmed by the game','^photo':'Photo Mode','sky':'Rain, storm and golden hour','t_title':'x'}
# which road and car each screen is filmed with, and where in the replay to start
UI={'garage':dict(CAR='3'),'replay':dict(STAGE='0',CAR='0',FROM='30',TAKE='2',SKIP='88',N='170'),'photo':dict(STAGE='0',CAR='2',FROM='13')}
# name, stage, car, second, degrees, settings; saved as WORK/photos/p00.jpg ... and used as p0.jpg to p3.jpg
PRINTS=[('p0','2','4','9','24','[{"angle":"Rear","stop":2,"film":2,"frame":4}]'),('p1','1','5','12','26','[{"angle":"Front","sun":9,"stop":2,"film":4,"frame":3,"ratio":5}]'),
 ('p2','3','0','8','24','[{"angle":"Rear","stop":2,"film":3,"frame":7}]'),('p3','0','2','13','24','[{"angle":"Front","sun":3,"stop":2,"film":1,"logo":4}]')]
def silent(p,n):
    with wave.open(p,'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(48000);w.writeframes(b'\0'*4*round(n/60*48000))
def click(p,n):
    # a shutter: mirror up, curtain, mirror down
    r=random.Random(4);x=[0.0]*round(n/60*48000)
    for at,loud,fall in((.018,.50,.0030),(.039,.34,.0022),(.092,.42,.0042)):
        lp=0
        for j in range(int(.03*48000)):
            lp+=.42*(r.uniform(-1,1)-lp);i=int(at*48000)+j
            if i<len(x):x[i]+=loud*(lp*1.5+.35*math.sin(2*math.pi*(210 if at else 160)*j/48000))*math.exp(-j/48000/fall)*min(1,j/12)
    with wave.open(p,'wb') as w:
        w.setnchannels(2);w.setsampwidth(2);w.setframerate(48000);w.writeframes(b''.join(struct.pack('<hh',v,v) for v in(int(32000*max(-1,min(1,y))) for y in x)))
COL=['-c:v','h264_videotoolbox','-b:v','150M','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','iec61966-2-1']
def encode(i,q):
    n=t.length(i);cam=t.SHOTS[i][4];o=t.name(i,q);w,h=(3840,2160) if q=='4k' else (640,360);k=cam.split(':')[1]
    if cam.startswith('page:'):src=['-framerate','60','-i',f'{W}/{q}/ui-{k}/%04d.jpg'];vf=f'scale={w}:{h}:flags=lanczos:out_color_matrix=bt709:out_range=tv'
    # a finished photo: comes in with a flash of the shutter, then drifts a little closer
    else:src=['-loop','1','-framerate','60','-i',f'{W}/photos/p{k}.jpg'];vf=f"scale={w*2}:{h*2}:force_original_aspect_ratio=decrease,pad={w*2}:{h*2}:(ow-iw)/2:(oh-ih)/2:color=0x0b0a10,scale=w='trunc({w}*(1.0+0.0004*n)/2)*2':h=-2:eval=frame:flags=bicubic,crop={w}:{h},eq=brightness='0.55*exp(-n/3.2)':eval=frame,scale=out_color_matrix=bt709:out_range=tv"
    sp.run(['ffmpeg','-nostdin','-v','error','-y',*src,'-frames:v',str(n+3),'-vf',vf+',setsar=1',*COL,o],check=True);(click if cam.startswith('photo:') else silent)(o+'.wav',n+3)
    # the page is filmed without sound: under the replay goes the same car on the same coast
    if k=='replay' and os.path.exists(f'{W}/rs.mp4.wav'):shutil.copyfile(f'{W}/rs.mp4.wav',o+'.wav')
if __name__=='__main__':
    c,q=sys.argv[1:3];os.makedirs(f'{W}/{q}',exist_ok=True);want=sys.argv[3:]
    ui=lambda i:t.SHOTS[i][4][:5] in('page:','photo')
    if c=='words':sp.run(['node','tools/pagecam/letters.mjs',f'{t.PLANS}/titles',*[f'{k}={v}' for k,v in WORDS.items() if k!='t_title']],check=True)
    elif c=='prints':
        # the finished photos; needs `tools/pagecam/recv.py WORK/photos` running
        for k in PRINTS:sp.run(['node','tools/pagecam/prints.mjs',*k],check=True)
    elif c=='ui':
        for k in want or['garage','replay','photo']:sp.run(['node','tools/pagecam/scenes.mjs',k,f'{W}/{q}/ui-{k}','1','2.4' if q=='4k' else '0.8'],check=True,env={**os.environ,**UI[k]})
    elif c=='film':
        pick=[i for i in range(len(t.SHOTS)) if not want or f'{t.SHOTS[i][0]:g}' in want]
        with t.ThreadPoolExecutor(int(os.environ.get('JOBS','5' if q=='draft' else '2'))) as p:list(p.map(lambda i:encode(i,q) if ui(i) else t.film(i,q),pick))
    elif c=='sheet':t.sheet(q,want[0],[i for i in range(len(t.SHOTS)) if not want[1:] or f'{t.SHOTS[i][0]:g}' in want[1:]])
    else:t.cut(q,want[0])
