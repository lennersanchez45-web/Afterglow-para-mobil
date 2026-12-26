#!/usr/bin/env python3
"""try.py VARIANTS.py SCENE [SHARPNESS=1] [NAME...]   what each change to the shaders does to the time of every pass.
VARIANTS.py holds V = {name: [(file, old text, new text), ...]}; every old text must be there exactly once. "now" is always measured too."""
import sys,os,re,shutil,subprocess,runpy
root=os.path.abspath(os.path.dirname(__file__)+'/../..');os.chdir(root);src='crates/render/shaders'
V={'now':[],**runpy.run_path(sys.argv[1])['V']};scene=sys.argv[2];sharp=sys.argv[3] if len(sys.argv)>3 else '1';names=sys.argv[4:] or list(V);base=None
E={'garage':({'GARAGE':'0'},'coast 0'),'coast':({},'coast 12'),'rain':({'WEATHER':'rain','SMOKE':'1'},'city 24'),'city':({'SMOKE':'1'},'city 24'),'pass':({'PLAN':'tools/runs/pass-22-nocturne.plan','SMOKE':'1'},'pass 20'),'bridge':({},'bridge 12')}
def make(n):
    d=f'target/speed/v/{n}';shutil.rmtree(d,ignore_errors=True);shutil.copytree(src,d)
    for f,a,b in V[n]:
        t=open(f'{d}/{f}.wgsl').read()
        if t.count(a)!=1:sys.exit(f'{n}: {f} has {t.count(a)} of: {a[:70]}')
        open(f'{d}/{f}.wgsl','w').write(t.replace(a,b))
    return d
for n in dict.fromkeys(['now']+names):
    e={**os.environ,'SCALE':sharp,'BENCH':'ultra','PROF':'1','N':os.environ.get('N','110'),**E[scene][0],'WGSL':make(n)}
    o=subprocess.run([os.environ.get('BIN','target/release/afterglow-shot'),'/dev/null',*E[scene][1].split(),'0',os.environ.get('SIZE','3024x1722'),'22','-','-','5'],env=e,capture_output=True,text=True)
    m=re.search(r'^gpu ([\d.]+) ms: (.*)$',o.stdout,re.M)
    if not m:print(n,'FAILED',(o.stderr or o.stdout)[:700]);continue
    p={k:float(v) for k,v in re.findall(r'([a-z ]+?) ([\d.]+)(?:,|$)',m[2].replace(', ',','))};t=float(m[1])
    if base is None:base=(t,p);print(f'{n:10} {t:6.2f}  '+'  '.join(f'{k} {v:.2f}' for k,v in list(p.items())[:10]),flush=True);continue
    ch=sorted(((p.get(k,0)-base[1].get(k,0),k) for k in set(p)|set(base[1])),key=lambda x:-abs(x[0]))[:5]
    print(f'{n:10} {t:6.2f}  {t-base[0]:+.2f}   '+'  '.join(f'{k} {d:+.2f}' for d,k in ch),flush=True)
