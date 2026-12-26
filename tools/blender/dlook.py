"""Quick pictures of driver parts: dlook.py <out.png> <file.npz[:colour]> ... [view=front|side|back|all]"""
import sys, os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'setup.py')).read())
a=sys.argv[sys.argv.index('--')+1:]; reset(); view=next((x[5:] for x in a if x.startswith('view=')),'all'); res=int(next((x[4:] for x in a if x.startswith('res=')),'620')); spp=int(next((x[4:] for x in a if x.startswith('spp=')),'24'))
for x in a[1:]:
    if '=' in x: continue
    f,_,c=x.partition(':'); k='seated'
    if '@' in f: f,k=f.split('@')
    d=np.load(f); mesh('o',d[k],d['faces'],mat('m'+f,c or '#b9b4aa',.75)).data.shade_smooth()
world_flat((.55,.60,.70),.45); area((2.2,1.8,2.2),(0,0,.3),90,(1,.95,.88),1.2); area((1.5,-2.5,1.4),(0,0,.3),45,(.7,.8,1),1.5); area((-2,.5,2.2),(0,0,.4),60,(1,1,1),1)
VW=dict(front=((2.2,.9,1.0),(.10,0,.28),62),side=((.12,2.6,.45),(.12,0,.25),62),back=((-1.9,1.3,1.1),(.0,0,.28),62),top=((.6,.3,2.4),(.1,0,.3),62),chest=((1.1,.45,.75),(-.12,0,.38),62),arm=((.35,1.25,.75),(.08,.18,.36),62),lap=((1.2,.2,1.1),(.1,0,.1),60),rest=((3.2,1.6,.3),(0,0,-.05),50))
vs=['front','side','back','chest'] if view=='all' else view.split(',')
for v in vs: camera(*VW[v]); render(a[0].replace('.png',f'_{v}.png'),res,res,spp,exp=.2)
