"""The race suit: a garment cut around the standing body, then sat down at the wheel as simulated cloth, so that every fold comes from the movement.
dsuit.py <out folder>  -> suit.npz (seated shape, standing shape, skin weights) and body.npz"""
import sys, os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kit import *
import dbody as B
from dbody import V,sm
OUT=os.path.abspath(sys.argv[sys.argv.index('--')+1]); os.makedirs(OUT,exist_ok=True); reset()

# ------------------------------------------------------------------ body and skeleton
bv,bf=B.nets(lambda p:B.body(p,True),(-.24,-.80,-.92),(.24,.80,.90),.0105); body=mesh('body',bv,bf); body.data.shade_smooth(); print('BODY',len(bv))
arm=bpy.data.armatures.new('rig'); rig=link(bpy.data.objects.new('rig',arm)); bpy.context.view_layer.objects.active=rig; bpy.ops.object.mode_set(mode='EDIT')
for n,(a,b,par) in B.BONES.items(): e=arm.edit_bones.new(n); e.head=a; e.tail=b; e.parent=arm.edit_bones[par] if par else None
bpy.ops.object.mode_set(mode='OBJECT'); body.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active=rig; bpy.ops.object.parent_set(type='ARMATURE_AUTO')
NB=list(B.BONES); WB=np.zeros((len(bv),len(NB)))
for v in body.data.vertices:
    for g in v.groups: WB[v.index,NB.index(body.vertex_groups[g.group].name)]=g.weight
WB/=WB.sum(1)[:,None]+1e-9; print('UNWEIGHTED',int((WB.sum(1)<.5).sum()))
# ------------------------------------------------------------------ the garment: the body plus room to move
Zc=.606        # upper edge at the neck
CUFF=.225; ANK=.375   # along forearm and shin: where the knitted cuffs end
def ease(p):
    q=p.copy(); q[:,1]=np.abs(q[:,1]); e=np.full(len(q),.0105); z=q[:,2]
    e+=.016*sm(.30,.12,z)*sm(-.06,.06,z)*(q[:,1]<.30)                    # blouses over the belt
    tu=(q-B.SH)@B.ARM; r=np.linalg.norm(q-B.SH-np.clip(tu,0,.57)[:,None]*B.ARM,axis=1); on=(r<.13)&(tu>0)
    e+=on*(.010*sm(.03,.12,tu)*(1-sm(.40,.54,tu)))                       # sleeve
    e+=.012*sm(-.05,-.14,z)*(1-sm(-.62,-.77,z))                          # legs
    e+=.022*np.exp(-(((z+.02)/.10)**2+((q[:,0]+.10)/.06)**2))              # seat: the back of the body grows longer when it sits
    e+=.012*np.exp(-(((z+.415)/.09)**2))*(q[:,1]<.25)                      # knees
    e+=.012*np.exp(-((z-.345)**2+(q[:,1]-.19)**2)/.004)                  # gusset under the arm
    return e
def cloth(p): return B.body(p,True)-ease(p)
sv,sf=B.nets(cloth,(-.26,-.82,-.90),(.26,.82,.64),float(os.environ.get('CELL','.0105')))
q=sv.copy(); q[:,1]=np.abs(q[:,1]); ta=(q-B.EL)@B.ARM; near=np.linalg.norm(q-B.EL-ta[:,None]*B.ARM,axis=1)<.12; dl=B.unit(B.AN-B.KN); tl=(q-B.KN)@dl
neckl=lambda q: q[:,2]-(Zc-.40*(q[:,0]+.03)+.25*q[:,1])
cutv=(neckl(q)>0)|(near&(ta>CUFF))|((q[:,2]<-.45)&(tl>ANK)); keepf=~cutv[sf].any(1); sf=sf[keepf]; use=np.unique(sf); new=np.full(len(sv),-1); new[use]=np.arange(len(use)); sv=sv[use]; sf=new[sf]
suit=mesh('suit',sv,sf); suit.data.shade_smooth(); b=bmesh.new(); b.from_mesh(suit.data)
for _ in range(8):   # even out the cells; open edges stay
    bmesh.ops.smooth_vert(b,verts=[v for v in b.verts if not v.is_boundary],factor=.5,use_axis_x=True,use_axis_y=True,use_axis_z=True)
bmesh.ops.recalc_face_normals(b,faces=b.faces); b.to_mesh(suit.data); b.free(); sv=np.empty(len(sv)*3,np.float32); suit.data.vertices.foreach_get('co',sv); sv=sv.reshape(-1,3).astype(float); print('SUIT',len(sv),len(sf))
# skin weights from the nearest skin, softened over the cloth
from mathutils.kdtree import KDTree
kd=KDTree(len(bv)); [kd.insert(v,i) for i,v in enumerate(bv)]; kd.balance(); W=np.zeros((len(sv),len(NB)))
for i,v in enumerate(sv):
    for _,j,d in kd.find_n(v,6): W[i]+=WB[j]/(d*d+1e-5)
W/=W.sum(1)[:,None]; ed=np.empty(len(suit.data.edges)*2,np.int32); suit.data.edges.foreach_get('vertices',ed); ed=ed.reshape(-1,2); deg=np.bincount(ed.ravel(),minlength=len(sv))[:,None]
def soften(A,n):
    for _ in range(n): S=np.zeros_like(A); np.add.at(S,ed[:,0],A[ed[:,1]]); np.add.at(S,ed[:,1],A[ed[:,0]]); A=.5*A+.5*S/deg
    return A
W=soften(W,14); W/=W.sum(1)[:,None]
# what holds the cloth: both cuffs, the ankles, the collar seam, a little at the belt
q=sv.copy(); q[:,1]=np.abs(q[:,1]); ta=(q-B.EL)@B.ARM; near=np.linalg.norm(q-B.EL-ta[:,None]*B.ARM,axis=1)<.12; tl=(q-B.KN)@dl
pin=np.zeros(len(sv)); pin=np.maximum(pin,near*sm(CUFF-.040,CUFF-.012,ta)); pin=np.maximum(pin,(q[:,2]<-.45)*.12*sm(ANK-.05,ANK-.015,tl)); pin=np.maximum(pin,sm(-.045,-.016,neckl(q))); belt=np.exp(-((q[:,2]-.150)/.020)**2)*(q[:,1]<.25); pin=np.maximum(pin,.30*belt)

# ------------------------------------------------------------------ sitting down. Position based cloth: seams do not stretch, folds form freely but no tighter than the thick quilted fabric allows
import time; t0=time.time(); rng=np.random.default_rng(int(os.environ.get('SEED','4'))); ev=lambda k,d: float(os.environ.get(k,d)); n=len(sv)
def normals(P,F): u=P[F[:,2]]-P[F[:,0]]; v=P[F[:,3]]-P[F[:,1]]; c=np.cross(u,v); N=np.stack([np.bincount(F.ravel(),np.repeat(c[:,k],4),len(P)) for k in range(3)],1); return N/(np.linalg.norm(N,axis=1)[:,None]+1e-12)
Bn=normals(bv,bf); Sn=normals(sv,sf); Bn*=np.sign((Bn*(bv-V(0,0,.2))).sum()); 
if (Sn*np.array([Bn[kd.find(v)[1]] for v in sv])).sum()<0: Sn=-Sn; sf=sf[:,::-1]
dia=np.concatenate([sf[:,[0,2]],sf[:,[1,3]]]); ks=KDTree(n); [ks.insert(v,i) for i,v in enumerate(sv)]; ks.balance()
def reach(r,m):
    """Pairs a given distance apart along the fabric, spread over all directions."""
    o=[]
    for i in range(n):
        c=[j for _,j,d in ks.find_range(sv[i],r*1.12) if d>r*.88 and j>i and Sn[i]@Sn[j]>.5]; o+=[(i,c[k]) for k in rng.permutation(len(c))[:m]]
    return np.array(o)
b2,b4=reach(ev('R1',.028),4),reach(ev('R2',.055),4); 
# the cut is a little longer than the body on sleeves, chest and legs
slack=1+ev('SLA',.045)*np.clip(W[:,[NB.index(k) for k in('uarmL','farmL','uarmR','farmR')]].sum(1),0,1)*(1-pin)+ev('SLB',.030)*(W[:,NB.index('chest')]+W[:,NB.index('pelvis')])*(1-pin)+ev('SLC',.035)*W[:,[NB.index(k) for k in('thighL','shinL','thighR','shinR')]].sum(1)*(1-pin)
rest=lambda e: np.linalg.norm(sv[e[:,0]]-sv[e[:,1]],axis=1)*.5*(slack[e[:,0]]+slack[e[:,1]])
# pairs, shortest and longest share of the cut length, how firmly
C=[(ed,ev('ED0',.90),1.01,1.),(dia,.86,1.05,.5),(b2,ev('B2',.90),1.04,ev('S2',.6)),(b4,ev('B4',.72),1.04,ev('S4',.45))]; I=np.concatenate([c[0][:,0] for c in C]); J=np.concatenate([c[0][:,1] for c in C]); L=np.concatenate([rest(c[0]) for c in C]); LO=np.concatenate([L0*c[1] for c,L0 in zip(C,[rest(c[0]) for c in C])]); HI=np.concatenate([L0*c[2] for c,L0 in zip(C,[rest(c[0]) for c in C])]); KS=np.concatenate([np.full(len(c[0]),c[3]) for c in C]); cnt=np.bincount(I,KS,n)+np.bincount(J,KS,n)
R1,_=B.pose(); STEPS=int(ev('STEPS',44)); T=.0075; x=sv.copy(); far=lambda i,j: np.linalg.norm(sv[i]-sv[j],axis=1)>.035; last=B.bend(sv,W,*B.between(0,R1)); arm_=W[:,[NB.index(k) for k in('uarmL','farmL','handL','uarmR','farmR','handR')]].sum(1)
WA=WB[:,[NB.index(k) for k in('uarmL','farmL','handL','uarmR','farmR','handR')]].sum(1)
def step(x,t,iters,g):
    global last
    R,H=B.between(t,R1); now=B.bend(sv,W,R,H); x=x+(now-last); last=now; P,N=B.bend(bv,WB,R,H,Bn)
    # the nearest skin of the same limb: a sleeve is never pushed out through the chest
    out=[]
    for sel in(WA>.4,WA<.6):
        k_=KDTree(int(sel.sum())); ids=np.nonzero(sel)[0]; [k_.insert(P[i],int(i)) for i in ids]; k_.balance(); out.append(k_)
    near=lambda: np.array([out[0 if a>.5 else 1].find(v)[1] for v,a in zip(x,arm_)])
    kc=KDTree(n); [kc.insert(v,i) for i,v in enumerate(x)]; kc.balance(); pr=np.array([(i,j) for i in range(n) for _,j,d in kc.find_range(x[i],.013) if j>i] or [(0,0)]); pr=pr[far(pr[:,0],pr[:,1])]; nb=near()
    for k in range(iters):
        if k%12==11: nb=near()
        d=x[J]-x[I]; l=np.sqrt((d*d).sum(1))+1e-9; w=np.where(l>HI,l-HI,np.where(l<LO,l-LO,0))*KS/l; d*=w[:,None]*.5; mv=np.stack([np.bincount(I,d[:,q],n)-np.bincount(J,d[:,q],n) for q in range(3)],1)/cnt[:,None]*3.1; x=x+mv; x[:,2]-=g
        if len(pr):
            d=x[pr[:,1]]-x[pr[:,0]]; l=np.sqrt((d*d).sum(1))+1e-9; w=np.maximum(.011-l,0)/l*.35; d*=w[:,None]; x+=np.stack([np.bincount(pr[:,1],d[:,q],n)-np.bincount(pr[:,0],d[:,q],n) for q in range(3)],1)
        h=((x-P[nb])*N[nb]).sum(1); x+=np.maximum(T-h,0)[:,None]*N[nb]; x+=(now-x)*(pin[:,None]*.5)
    return x
for s_ in range(1,STEPS+1): x=step(x,s_/STEPS,int(ev('IT',26)),1.2e-5)
x=step(x,1.,int(ev('END',220)),1.2e-5); print('CLOTH',n,'pairs',len(I),'%.0fs'%(time.time()-t0))
x=np.where(pin[:,None]>.5,x,soften(x,2)); Bp,_=B.bend(bv,WB,*B.pose()),0
np.savez_compressed(OUT+'/suit.npz',seated=x,rest=sv,faces=sf,weights=W.astype(np.float32),pin=pin); np.savez_compressed(OUT+'/body.npz',seated=Bp,rest=bv,faces=bf,weights=WB.astype(np.float32)); print('SAVED %.0fs'%(time.time()-t0))
