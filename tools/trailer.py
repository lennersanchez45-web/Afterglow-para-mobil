#!/usr/bin/env python3
"""Films and cuts the trailer: trailer.py film draft|4k [bars...] | cut draft|4k OUT.mp4 | sheet draft OUT.jpg
Every shot starts on a bar line of the music (174 beats a minute, four beats a bar). WORK is where the pieces go, SHOT the recorder."""
import os,subprocess as sp,sys
from concurrent.futures import ThreadPoolExecutor
W=os.environ['WORK'];SHOT=os.environ.get('SHOT','target/release/afterglow-shot');FPS=60;BAR=240/174
RUNS={ # plan: area, seed, car, weather
 'alba':('coast',5,0,'clear'),'cinder':('pass',6,1,'clear'),'tide':('bridge',5,2,'storm'),'tides':('bridge',8,2,'storm'),'vio':('city',12,3,'rain'),'cit':('coast',7,4,'clear'),'citp7':('pass',7,4,'mist'),
 'bore1':('pass',16,3,'clear'),'bore2':('coast',10,2,'clear'),'bore3':('coast',14,4,'clear'),
 'noct12':('coast',12,5,'clear'),'noct2':('coast',2,5,'clear'),'nocc3':('city',3,5,'rain'),'nocr':('city',9,5,'rain'),'nocp':('pass',7,5,'clear'),'tidep':('pass',4,2,'clear')}
# first bar, run, second of the run, light, camera, speed of time
SHOTS=[
 (1,'hall',5,None,'5,3.02>2.62,0.05>0.07,4.5>5.0,36','9,9,9,9,9,0.62'),
 (3,'hall',5,None,'4.3>0.7,0.80,0.08,6.0,44','2.07,1.72,1.03,0.34,-1,-1'),
 (5,'alba',13.6,.6,'drone:150>188,2.6>5,8>11,42',''),
 (7,'cinder',8.0,None,'post:0.8,-4.6,0.6,28>34',''),
 (8,'noct2',13.95,.45,'body:160>172,0.5>0.75,3.9>4.8,42,0.5',''),
 (9,'nocp',3.4,.4,'rig:30>56,0.45,5.6>6.2,46',''),
 (10,'alba',7.6,.62,'rig:120>95,0.6,5,46',''),
 (11,'cit',6.0,.5,'post:0.45,-4.6,0.5,30>36',''),
 (11.5,'vio',4.0,.12,'rig:25>5,0.45,4.6,44',''),
 (12,'tide',6.0,.14,'rig:200>172,1.3,6,54',''),
 (13,'nocc3',4.2,.1,'rig:62>150,0.5,5.2,48',''),
 (15,'cinder',11.0,None,'drone:178>150,6>8.5,12,44',''),
 (16,'bore2',18.6,.16,'rig:22>-8,0.45,4.8,44',''),
 (16.5,'vio',9.0,.12,'body:128,0.35,2.4,50,0.3',''),
 (17,'cit',12.0,.3,'rig:215>130,0.6>0.8,5.4,44',''),
 (19,'nocc3',12.6,.1,'post:1.05,4.4,0.5,30>38',''),
 (20,'nocp',6.9,.34,'rig:183>176,0.6,4.8,56',''),
 (21,'alba',17.0,.55,'body:48,0.4,2.4,46,0.3',''),
 (21.5,'cinder',14.0,.5,'rig:10>-4,0.55,4.3,40',''),
 (22,'vio',13.6,.12,'rig:200>180,0.7,4.8,52',''),
 (22.5,'citp7',6.8,.6,'rig:-20>-35,0.5,4.8,42',''),
 (23,'bore1',21.25,.12,'rig:188>176,0.85,5.4,54',''),
 (24,'nocr',12.0,.12,'rig:178,0.75,4.6>6.4,52>62',''),
 (25,'vio',16.62,.1,'rig:80>105,0.42,4.8>4.5,40','0.9>0.28'),
 (27,'tide',12.4,.12,'drone:186>172,8>12,20>26,42','0.6'),
 (29,'alba',7.6,.14,'rig:150>184,1.0,6.0>7.0,44',''),
 (31,'cinder',12.4,.16,'rig:14>-10,0.5,6.2>4.4,38',''),
 (32,'nocc3',8.8,.1,'post:1.02,3.6,0.45,24>34',''),
 (33,'bore3',15.5,.34,'rig:200>182,0.75,5.6,52',''),
 (34,'citp7',16.2,.6,'rig:-12>18,0.45,4.8,42',''),
 (35,'cinder',7.2,None,'rig:60>40,0.45,4.8,44',''),
 (35.5,'tidep',12.7,.36,'rig:176,0.7,4.6>5.4,54>60',''),
 (36,'vio',17.6,.12,'rig:-30>-60,0.45,4.8,46',''),
 (36.5,'alba',18.4,.5,'post:0.45,4.6,0.5,30>36',''),
 (37,'noct12',17.0,.32,'drone:30>-24,1.2>2.2,7.2,46',''),
 (39,'tides',14.5,.14,'rig:182>172,0.7,4.8>5.8,54>60',''),
 (40,'alba',21.0,.3,'rig:180,0.75,4.6>6.6,52>64',''),
 (41,'nocp',18.2,.24,'drone:181,1.2>2.2,6.2>11,42,1.9>3.6','0.8>0.35'),
]
END=45;PLANS='tools/runs/trailer';AREA='0';SEED='11'
# loudness of the music and of the cars under it, bar by bar
LIFT=([1,4.6,5,24.96,25.3,28.7,29,40.97,41.1,45],[2.0,2.0,1.25,1,2.1,2.1,1.25,1,2.0,2.0])
LEVEL=([1,3,4.9,5,8.95,9,24.9,25,28.9,29,32.9,33,40.9,41,42.5],[.95,.8,.8,.85,.85,.50,.50,.95,.8,.7,.7,.50,.55,.5,.0])
CAPTIONS=[(5.5,3.0,'t_1'),(17,2.0,'t_2'),(27.25,3.0,'t_3')]; TITLE=41;OPEN=0.9
MUSIC='1=0,5=0.3,7=0.5,8=0.7,9=1,25=0,29=0.3,31=0.5,32=0.7,33=dusk,33=1,41=0'
at=lambda b:round((b-1)*BAR*FPS)
def length(i):return at(SHOTS[i+1][0] if i+1<len(SHOTS) else END)-at(SHOTS[i][0])
def name(i,q):return f'{W}/{q}/{i:02d}-{SHOTS[i][1]}.mp4'
def film(i,q):
    b,run,t,light,cam,slow=SHOTS[i];n=length(i);e=dict(os.environ,QUIET='1',KEEPWAV='1',WARM='50',SCALE='1',RATE='150M' if q=='4k' else '6M')
    size='3840x2160' if q=='4k' else '640x360'
    if run=='hall':e.update(GARAGE='0,0,5',HALL=cam,LIT=slow);a=['0','0'];tail=['22','-','-',str(t)]
    else:
        area,seed,car,sky=RUNS[run];e.update(PLAN=f'{PLANS}/{run}.plan',WEATHER=sky)
        # `view:0..3` is what the player sees: the game's own seat, meters and all
        if cam.startswith('view:'):e.update(VIEW=cam[5:],HUD='1')
        elif cam.startswith('seat:'):e['VIEW']=cam[5:] # the same without meters
        else:e['CAM']=cam
        if slow=='strike':e['STRIKE']='1'
        elif slow:e['SLOW']=slow
        a=[area,str(t)];tail=[str(seed),str(light) if light else '-','-',str(car)]
    o=name(i,q);r=sp.run([SHOT,o,*a,str((n+.05)/FPS),size,*tail],env=e,capture_output=True,text=True)
    print(f'{b:5} {run:7} {n:4} frames',(r.stdout.strip().splitlines() or [r.stderr[-300:]])[-1].split(': ')[-1][:90],flush=True)
def sheet(q,out,pick):
    f=[];n=len(pick)
    for i in pick:
        k=length(i);f+=['-i',name(i,q)]
    g=';'.join(f"[{j}]select='eq(n,2)+eq(n,{length(i)//2})+eq(n,{length(i)-3})',scale=426:240,tile=3x1[a{j}]" for j,i in enumerate(pick))
    cols=2;rows=[f"[a{j}]"+(f"[a{j+1}]" if j+1<n else '') for j in range(0,n,2)]
    if n%2:g+=f";color=black:s=1278x240:d=1[z]";rows[-1]+='[z]'
    g+=''.join(f";{r}hstack[r{k}]" for k,r in enumerate(rows))+';'+''.join(f'[r{k}]' for k in range(len(rows)))+(f'vstack={len(rows)}' if len(rows)>1 else 'null')
    sp.run(['ffmpeg','-nostdin','-v','error','-y',*f,'-filter_complex',g,'-frames:v','1','-update','1',out],check=True)
def play(out,bars,energy):sp.run([os.path.join(os.path.dirname(SHOT) if '/' in SHOT and 'target' in SHOT else 'target/release','score'),out,AREA,SEED,str(bars),energy],check=True)
def score():play(f'{W}/music.wav',END+1,MUSIC)
def cut(q,out):
    size=(3840,2160) if q=='4k' else (640,360);total=at(END);f=[];n=len(SHOTS)
    score()
    for i in range(n):f+=['-i',name(i,q)]
    g=''.join(f'[{i}:v]trim=end_frame={length(i)},setpts=PTS-STARTPTS[v{i}];' for i in range(n))+''.join(f'[v{i}]' for i in range(n))+f'concat=n={n}:v=1:a=0,setpts=N/{FPS}/TB,fade=t=in:st=0:d={OPEN}'
    end=(at(TITLE))/FPS;fin=total/FPS
    # a name in the middle of the film (with how far up it stands): the picture behind it is dimmed for as long as it shows
    for b,d,png,*up in CAPTIONS:
        if png=='t_title':x=at(b)/FPS;k=f'clip((t-{x:.3f})/0.12,0,1)*clip(({x+d*BAR:.3f}-t)/0.9,0,1)';g+=f",eq=contrast='1-0.18*{k}':brightness='-0.09*{k}':eval=frame"
    g+=f",eq=brightness='-0.045*clip((t-{end:.3f})/1.2,0,1)':saturation='1-0.08*clip((t-{end:.3f})/1.2,0,1)':eval=frame,fade=t=out:st={fin-1.1:.3f}:d=1.05,format=gbrp[p0];";k=n
    for j,(b,d,png,*up) in enumerate(CAPTIONS+[(TITLE,END-TITLE,'t_title')]):
        a=at(b)/FPS;e=a+d*BAR;big=png=='t_title';f+=['-i',f'{PLANS}/titles/{png}.png']
        if big:a+=.06
        zoom=f",scale=w='trunc({size[0]}*(1+0.035*clip(t/{e-a:.3f},0,1))/2)*2':h=-2:eval=frame" if big else ''
        g+=f"[{k}:v]format=rgba,scale={size[0]}:-1,settb=AVTB,loop=loop={int((e-a)*FPS)+1}:size=1,setpts=N/{FPS}/TB{zoom},fade=t=in:st=0:d={.10 if big else .25}:alpha=1,fade=t=out:st={e-a-(1.0 if big else .3):.3f}:d={.95 if big else .3}:alpha=1,setpts=PTS+{a:.3f}/TB[c{j}];[p{j}][c{j}]overlay=x='(W-w)/2':y='(H-h)/2-H*{up[0] if up else 0}':eof_action=pass:enable='between(t,{a:.3f},{e:.3f})':format=gbrp[p{j+1}];";k+=1
    g+=f'[p{len(CAPTIONS)+1}]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v]'
    mix(q);f+=['-i',f'{W}/mix.wav']
    enc=['-c:v','hevc_videotoolbox','-b:v','90M'] if q=='4k' else ['-c:v','libx264','-crf','20']
    sp.run(['ffmpeg','-nostdin','-v','error','-y',*f,'-filter_complex',g,'-map','[v]','-map',f'{k}:a','-t',f'{fin:.4f}',*enc,'-tag:v','hvc1' if q=='4k' else 'avc1','-colorspace','bt709','-color_primaries','bt709','-color_trc','iec61966-2-1','-c:a','aac','-b:a','320k','-movflags','+faststart',out],check=True)
def wav(p):
    import wave,numpy as np
    w=wave.open(p);return np.frombuffer(w.readframes(1<<30),'<i2').reshape(-1,2).astype(np.float32)/32768
def mix(q):
    import wave,numpy as np
    R=48000;n=round(at(END)/FPS*R);m=wav(f'{W}/music.wav')[:n].copy();m=np.pad(m,((0,max(0,n-len(m))),(0,0)))
    t=np.arange(n)/R/BAR+1
    # the calm passages are written very softly for driving; in a film they may speak up, and the last chord rings out
    lift=np.interp(t,*LIFT);m*=lift[:,None]*.80
    fx=np.zeros((n,2),np.float32)
    # how loud the car is under the music, bar by bar
    level=np.interp(t,*LEVEL)
    for i in range(len(SHOTS)):
        a=wav(name(i,q)+'.wav');s=round(at(SHOTS[i][0])/FPS*R);k=min(len(a),round(length(i)/FPS*R)+1200,n-s);a=a[:k].copy();f=1200
        a[:f]*=np.linspace(0,1,f)[:,None]**.5
        if i+1<len(SHOTS) and k>f:a[-f:]*=np.linspace(1,0,f)[:,None]**.5
        fx[s:s+k]+=a
    o=m+fx*level[:,None];fade=np.interp(np.arange(n)/R,[0,.05,n/R-1.2,n/R],[0,1,1,0]);o*=fade[:,None]
    # a gentle ceiling: only the loudest moments are held back
    win=480;pk=np.abs(o).max(1);pad=np.pad(pk,(win,win));blk=np.maximum.reduceat(pad,np.arange(0,len(pad),win));need=np.minimum(1,.89/np.maximum(blk,1e-6))
    need=np.minimum.reduce([np.roll(need,k) for k in range(-4,5)]);need=np.convolve(np.pad(need,4,mode='edge'),np.ones(9)/9,'valid');gain=np.interp(np.arange(n)+win,np.arange(len(need))*win+win/2,need);o*=gain[:,None]
    db=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-9)
    print('sound: rms %.1f dB, peak %.2f, held back at most %.1f dB, music %.1f, cars %.1f'%(db(o),np.abs(o).max(),20*np.log10(gain.min()),db(m),db(fx*level[:,None])))
    w=wave.open(f'{W}/mix.wav','wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(R);w.writeframes((np.clip(o,-1,1)*32767).astype('<i2').tobytes());w.close()
if __name__=='__main__':
    c,q=sys.argv[1:3];os.makedirs(f'{W}/{q}',exist_ok=True)
    if c=='film':
        want=[float(x) for x in sys.argv[3:]];pick=[i for i in range(len(SHOTS)) if not want or SHOTS[i][0] in want]
        with ThreadPoolExecutor(int(os.environ.get('JOBS','4' if q=='draft' else '2'))) as p:list(p.map(lambda i:film(i,q),pick))
    elif c=='sheet':
        want=[float(x) for x in sys.argv[4:]];sheet(q,sys.argv[3],[i for i in range(len(SHOTS)) if not want or SHOTS[i][0] in want])
    else:cut(q,sys.argv[3])
