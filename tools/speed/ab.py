#!/usr/bin/env python3
"""ab.py SCENE[,SCENE] [SHARPNESS[,...]] NAME=VALUE...   real frame spacing of several versions side by side, best of R rounds.
VALUE: a folder of shaders, or a recorder binary. Rounds alternate, and one that another program disturbed is thrown away and repeated."""
import subprocess,re,sys,os,time
root=os.path.abspath(os.path.dirname(__file__)+'/../..');os.chdir(root)
def others():
    t=subprocess.run(['ioreg','-r','-c','AGXDeviceUserClient','-l','-w0'],capture_output=True,text=True).stdout;d={}
    for b in t.split('+-o ')[1:]:
        c=re.search(r'"IOUserClientCreator" = "pid (\d+), ([^"]+)"',b)
        if c and 'afterglow' not in c[2]:d[c[1]]=d.get(c[1],0)+sum(int(x) for x in re.findall(r'"accumulatedGPUTime"=(\d+)',b))
    return d
def used(a,b):return sum(max(b[k]-a.get(k,b[k]),0) for k in b)/1e6
E={'garage':({'GARAGE':'0'},'coast 0'),'coast':({},'coast 12'),'rain':({'WEATHER':'rain','SMOKE':'1'},'city 24'),'pass':({'PLAN':'tools/runs/pass-22-nocturne.plan','SMOKE':'1'},'pass 20'),'bridge':({},'bridge 12')}
def calm(end):
    while time.time()<end:
        a=others();t=time.time();time.sleep(.35)
        if used(a,others())/((time.time()-t)*1000)<.05:return
        time.sleep(1.2)
def run(scene,s,v,n):
    e={**os.environ,'SCALE':s,'BENCH':'ultra','FLIGHT':'1','N':str(n),**E[scene][0]};b=os.environ.get('BIN','target/release/afterglow-shot')
    if os.path.isdir(v):e['WGSL']=v
    elif v!='now':b=v
    t=time.time();a=others();o=subprocess.run([b,'/dev/null',*E[scene][1].split(),'0',os.environ.get('SIZE','3024x1722'),'22','-','-','5'],env=e,capture_output=True,text=True);d=used(a,others());ms=(time.time()-t)*1000
    m=re.search(r'total\s+median\s+([\d.]+)\s+p95\s+([\d.]+)',o.stdout)
    if not m:sys.exit((o.stderr or o.stdout)[:900])
    return float(m[1]),d/ms
if __name__=='__main__':
    a=sys.argv[1:];sc=a.pop(0).split(',');sh=a.pop(0).split(',') if re.match(r'^[\d.,]+$',a[0]) else ['1'];vs=[x.split('=',1) if '=' in x else (x,x) for x in a];R=int(os.environ.get('R',2));n=int(os.environ.get('N',100));end=time.time()+float(os.environ.get('MAX',85))
    for c in sc:
        for s in sh:
            r={k:[] for k,_ in vs};bad=0
            for _ in range(R*4):
                for k,v in vs:
                    if len(r[k])>=R or time.time()>end:continue
                    calm(end);m,d=run(c,s,v,n)
                    if d<.05:r[k].append(m)
                    else:bad+=1
            print(f'{c} @{s}  '+'  '.join(f'{k} {min(x):.2f}' if x else f'{k} ?' for k,x in r.items())+(f'   ({bad} disturbed runs dropped)' if bad else ''),flush=True)
