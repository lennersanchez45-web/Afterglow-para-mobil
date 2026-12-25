"""Parametric drift cars. One smooth shell is lofted from silhouette curves, fenders are blended into it,
light pockets, intakes and wheel arches are cut out, and glass, gaps and trim are projected onto the surface.
Shapes follow the proportions of famous drift cars; no badges or names are modelled. Run with an output path to write assets/cars.agp, or `preview <dir> [n..]`."""
import sys,os
sys.path.insert(0,__import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from kit import *
import form,carforms,carfaces
import arches
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
WR=.318
COL=dict(paint='#e9e6de',lower='#111214',glass='#0a0d10',trim='#0b0b0c',rubber='#0d0d0e',rim='#c9a35a',steel='#8f9296',dark='#030303',tail='#ff1a0c',brake='#ff1a0c',taildim='#4a0806',head='#fff1d0',lens='#aab2ba',clear='#dfe6ea',cabin='#1b1c1f',seat='#101114',belt='#a3160e',suit='#23262c',helm='#e8e6e0',cage='#4a4e54',plateink='#12391f',bowl='#c9ced2',amber='#d9660a',plate='#d8d8d2',carbon='#15161a',caliper='#b3150c',accent='#c9a35a')
def sm(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)

# ------------------------------------------------------------------ designs
# Proportions follow published dimensions of well-known drift cars (length, width, height, wheelbase, overhangs), lowered
# and widened the way drift builds are. No badges, names or logos are modelled.
BASE=dict(hood=(.42,.27),hoodh=.013,edge=1.,blister=0.,bulge=.040,zm=.54,arch=(.020,.026),crest=(.010,.60,.13),crease=(.735,.02,.011),npow=2.5,doors=2,vents='none',two=None,ride=.115,wheel=0)
def D(**k): d=dict(BASE); d.update(k); return d
CARS=[
 # 0 Alba / S15-type: 4445 x 1695 x 1285, wheelbase 2525. Wedge nose, short deck, sharp lamps.
 D(ax=(1.262,-1.262,.842,.850), zb0=.125, crest=(.016,.60,.12),
   zt=[(-2.275,.925),(-2.18,.962),(-1.95,.955),(-1.60,.940),(-1.38,1.005),(-1.08,1.130),(-.80,1.212),(-.45,1.248),(-.15,1.236),(.02,1.195),(.32,1.055),(.62,.918),(.74,.888),(1.05,.862),(1.5,.800),(1.9,.708),(2.17,.625)],
   zs=[(-2.275,.875),(-1.95,.905),(-1.5,.905),(-.9,.880),(0,.862),(.74,.842),(1.26,.800),(1.7,.715),(2.0,.625),(2.17,.565)],
   wr=[(-2.275,.60),(-1.7,.60),(-1.38,.555),(-.8,.515),(-.15,.520),(.12,.545),(.80,.64),(1.0,.665),(1.5,.61),(2.17,.50)], ws=[(-2.275,.72),(-1.9,.775),(-1.3,.800),(-.6,.790),(.3,.785),(1.2,.790),(1.7,.765),(2.17,.67)],
   nose=[(.12,2.00),(.22,2.125),(.34,2.17),(.46,2.165),(.56,2.13),(.66,2.03)], nbow=.27, npow=2.4, tail=[(.18,-2.08),(.32,-2.22),(.50,-2.275),(.68,-2.262),(.88,-2.215),(.97,-2.19)], tbow=.17,
   crease=(.700,-.015,.013), win=dict(front=(.56,.13),rear=(-.88,-1.14),div=(-.55,-.59)), rb=-1.52, cowl=.86, heads='s15', tails='s15', front='s15', wing='gt'),
 # 1 Cinder / AE86-type hatch: 4205 x 1625 x 1335, wheelbase 2400. Upright box, flat sides, pop-ups, two-tone.
 D(ax=(1.200,-1.200,.815,.822), edge=.42, zb0=.145, flare=True, two=[(-9,-2.08,(.455,.548,.600),(.455,.548,.600)),(-2.08,-1.2,(.455,.548,.600),(.410,.433,.552)),(-1.2,1.2,(.442,.495,.551),(.442,.495,.551)),(1.2,1.94,(.387,.448,.559),(.503,.555,.559)),(1.94,9,(.503,.555,.559),(.503,.555,.559))],   # from the road up: black, a body-colour bar, black, paint; station by station
   bulge=.016, zm=.60, arch=(.010,.010), crest=(0.,.6,.1), wheel=1,
   zt=[(-2.17,.865),(-2.10,.930),(-1.96,.945),(-1.80,.985),(-1.45,1.120),(-1.10,1.232),(-.85,1.282),(-.45,1.302),(-.12,1.290),(.04,1.245),(.30,1.100),(.56,.945),(.66,.905),(1.0,.880),(1.5,.835),(1.85,.785),(2.02,.735)],
   zs=[(-2.17,.820),(-1.96,.870),(-1.2,.880),(0,.868),(.66,.862),(1.2,.825),(1.7,.770),(2.02,.690)],
   wr=[(-2.17,.655),(-1.80,.62),(-1.3,.575),(-.85,.560),(-.3,.562),(0,.575),(.56,.645),(.8,.68),(1.5,.655),(2.02,.62)], ws=[(-2.17,.735),(-1.8,.760),(-1,.768),(0,.768),(1,.765),(1.6,.752),(2.02,.715)],
   nose=[(.14,1.95),(.24,2.005),(.36,2.055),(.50,2.055),(.55,2.01),(.68,1.985),(.76,1.945)], nbow=.095, npow=3.4, tail=[(.18,-2.04),(.30,-2.14),(.40,-2.19),(.54,-2.19),(.58,-2.145),(.80,-2.125),(.94,-2.075)], tbow=.075,
   crease=(.700,.0,.008), win=dict(front=(.46,.02),rear=(-1.00,-1.42),div=(-.58,-.60)), rb=-1.90, cowl=.64, heads='popup', tails='ae86', front='ae86', wing='duck'),
 # 2 Tidewater / A80-type: 4515 x 1810 x 1275, wheelbase 2550. Long nose, cab back, round haunches, hoop wing.
 D(ax=(1.275,-1.275,.895,.915), edge=1.35, zb0=.12, bulge=.036, arch=(.022,.030), crest=(.022,.62,.14), wheel=2,
   zt=[(-2.31,.835),(-2.20,.905),(-2.02,.955),(-1.78,1.000),(-1.40,1.095),(-1.05,1.180),(-.75,1.228),(-.45,1.244),(-.18,1.222),(.02,1.155),(.28,1.020),(.46,.935),(.58,.912),(.95,.888),(1.45,.815),(1.85,.705),(2.20,.575)],
   zs=[(-2.31,.79),(-2.0,.885),(-1.6,.935),(-1.27,.945),(-.8,.905),(-.2,.868),(.58,.850),(1.27,.832),(1.7,.735),(2.0,.61),(2.20,.51)],
   wr=[(-2.31,.52),(-1.8,.555),(-1.4,.535),(-1.0,.525),(-.6,.525),(-.15,.545),(.40,.635),(.7,.665),(1.4,.605),(2.20,.44)], ws=[(-2.31,.68),(-1.9,.790),(-1.3,.838),(-.7,.805),(.1,.790),(.8,.800),(1.3,.815),(1.75,.780),(2.20,.63)],
   nose=[(.12,2.02),(.22,2.14),(.33,2.195),(.44,2.19),(.54,2.13),(.64,2.00)], nbow=.36, npow=2.2, tail=[(.18,-2.06),(.34,-2.23),(.50,-2.305),(.66,-2.30),(.80,-2.255),(.92,-2.17)], tbow=.29,
   crease=(.64,-.03,.006), win=dict(front=(.28,-.18),rear=(-1.06,-1.36),div=None), rb=-1.86, cowl=.54, heads='a80', tails='a80', front='a80', wing='hoop'),
 # 3 Violetta / JZX100-type saloon: 4715 x 1755 x 1400, wheelbase 2730.
 D(ax=(1.365,-1.365,.880,.890), edge=.75, zb0=.135, bulge=.022, arch=(.014,.016), crest=(.008,.62,.12), doors=4, wheel=2,
   zt=[(-2.48,.985),(-2.38,1.028),(-2.05,1.032),(-1.62,1.022),(-1.42,1.100),(-1.15,1.245),(-.92,1.322),(-.45,1.362),(-.02,1.350),(.17,1.300),(.47,1.135),(.76,.972),(.88,.938),(1.2,.918),(1.65,.858),(2.0,.782),(2.22,.725)],
   zs=[(-2.48,.930),(-2.0,.970),(-1.4,.960),(-.7,.935),(0,.915),(.88,.890),(1.37,.850),(1.8,.775),(2.22,.670)],
   wr=[(-2.48,.63),(-1.75,.625),(-1.4,.575),(-.95,.545),(-.2,.548),(.22,.570),(.84,.650),(1.05,.68),(1.65,.63),(2.22,.56)], ws=[(-2.48,.745),(-1.9,.795),(-1.2,.808),(0,.808),(1,.806),(1.7,.785),(2.22,.705)],
   nose=[(.13,2.05),(.24,2.165),(.36,2.215),(.50,2.215),(.58,2.185),(.70,2.155),(.76,2.11)], nbow=.18, npow=2.9, tail=[(.18,-2.28),(.32,-2.43),(.50,-2.485),(.68,-2.470),(.90,-2.435),(1.03,-2.40)], tbow=.12,
   crease=(.775,.012,.014), win=dict(front=(.72,.27),rear=(-1.04,-1.36),div=(-.30,-.32)), rb=-1.56, cowl=.88, heads='jzx', tails='jzx', front='jzx', wing='lip'),
 # 4 Citrine / FD3S-type: 4285 x 1760 x 1230, wheelbase 2425. Low, organic, tiny cabin.
 D(ax=(1.212,-1.212,.880,.892), edge=1.5, zb0=.11, bulge=.036, zm=.50, arch=(.024,.030), crest=(.036,.58,.14), wheel=1,
   zt=[(-2.10,.775),(-2.00,.850),(-1.80,.900),(-1.50,.930),(-1.20,1.000),(-.90,1.105),(-.65,1.172),(-.38,1.198),(-.14,1.172),(.04,1.105),(.28,.970),(.42,.885),(.54,.862),(.9,.835),(1.35,.762),(1.75,.650),(2.15,.520)],
   zs=[(-2.10,.73),(-1.85,.835),(-1.5,.880),(-1.21,.885),(-.8,.845),(-.2,.812),(.54,.800),(1.21,.800),(1.6,.690),(1.9,.575),(2.15,.46)],
   wr=[(-2.10,.50),(-1.7,.545),(-1.3,.520),(-.9,.495),(-.5,.490),(-.1,.515),(.35,.600),(.6,.635),(1.3,.555),(2.15,.40)], ws=[(-2.10,.64),(-1.75,.770),(-1.25,.812),(-.7,.770),(.1,.755),(.7,.770),(1.2,.795),(1.65,.750),(2.15,.59)],
   nose=[(.11,1.98),(.20,2.10),(.30,2.155),(.40,2.145),(.49,2.08),(.58,1.95)], nbow=.38, npow=2.15, tail=[(.18,-1.90),(.32,-2.04),(.48,-2.105),(.62,-2.10),(.76,-2.055),(.88,-1.96)], tbow=.30,
   crease=(.60,-.05,.005), win=dict(front=(.24,-.14),rear=(-.90,-1.12),div=None), rb=-1.40, cowl=.50, heads='fd', tails='fd', front='fd', wing='arch'),
 # 5 Nocturne / R34-type: 4600 x 1785 x 1360, wheelbase 2665. Slab sides, blistered arches, four round lamps.
 D(ax=(1.332,-1.332,.895,.905), edge=.55, blister=.55, zb0=.125, bulge=.018, zm=.56, arch=(.034,.040), crest=(.007,.64,.10), wheel=0,
   zt=[(-2.39,.960),(-2.30,1.010),(-2.0,1.008),(-1.60,.998),(-1.38,1.085),(-1.10,1.215),(-.85,1.290),(-.42,1.326),(-.02,1.310),(.14,1.265),(.42,1.115),(.70,.965),(.80,.935),(1.15,.918),(1.6,.880),(1.95,.838),(2.12,.802),(2.19,.768)],
   zs=[(-2.39,.910),(-1.9,.950),(-1.3,.945),(-.7,.920),(0,.900),(.80,.885),(1.33,.862),(1.8,.818),(2.19,.722)],
   wr=[(-2.39,.65),(-1.7,.62),(-1.4,.570),(-.9,.540),(-.2,.545),(.16,.565),(.80,.650),(1.0,.69),(1.6,.675),(2.19,.635)], ws=[(-2.39,.765),(-1.8,.800),(-1.2,.806),(0,.802),(1,.804),(1.7,.802),(2.19,.752)],
   nose=[(.11,2.06),(.22,2.16),(.34,2.20),(.53,2.20),(.64,2.183),(.74,2.150),(.80,2.095)], vents='pair', nbow=.115, npow=3.7, tail=[(.18,-2.20),(.32,-2.34),(.50,-2.392),(.68,-2.380),(.90,-2.345),(1.01,-2.31)], tbow=.10,
   crease=(.760,.0,.012), win=dict(front=(.58,.17),rear=(-.88,-1.12),div=(-.44,-.48)), rb=-1.54, cowl=.82, heads='r34', tails='r34', front='r34', wing='gtr'),
]
for i_,k_ in enumerate((dict(dend=-.60,wing='lip'),dict(dend=-.68),dict(dend=-.56),dict(exh=(.44,),wing='post'),dict(dend=-.50),dict(dend=-.58,vents='none'))): CARS[i_].update(k_)
for i_,w_ in((3,.030),(5,.028)): CARS[i_]['ws']=[(x,y+w_) for x,y in CARS[i_]['ws']]
FRONT=dict(
 s15=([(-.42,.205),(.42,.205),(.50,.36),(.45,.415),(-.45,.415),(-.50,.36)],[(.57,.215),(.715,.255),(.715,.37),(.60,.395)],(.492,.518,.27,1,'trim')),
 ae86=([(-.46,.225),(.46,.225),(.44,.335),(-.44,.335)],None,(.575,.632,.44,3,'trim')),
 a80=([(-.37,.195),(.37,.195),(.44,.29),(.35,.405),(-.35,.405),(-.44,.29)],[(.51,.225),(.69,.265),(.69,.365),(.54,.375)],None),
 jzx=([(-.50,.215),(.50,.215),(.46,.365),(-.46,.365)],[(.58,.25),(.71,.265),(.71,.345),(.585,.35)],(.585,.690,.315,4,'steel')),
 fd=([(-.38,.165),(.38,.165),(.46,.26),(.34,.365),(-.34,.365),(-.46,.26)],[(.53,.185),(.66,.225),(.655,.305),(.55,.32)],None),
 r34=([(-.50,.195),(.50,.195),(.545,.435),(-.545,.435)],[(.605,.225),(.735,.250),(.745,.420),(.640,.430)],(.590,.672,.325,3,'trim')))

# ------------------------------------------------------------------ faces
# Lamps, seams and intakes are points in space read off side, front and rear photographs of the real cars. They are dropped onto the
# body and cut along its own normal there, so a lamp wraps round its corner and meets the bonnet edge the way the real one does.
# lamp: outline; bulbs: (x,y,z,radius); strip: light guide; hl: bonnet shut line (x,y); seam: bumper joint (x,z); mouths in (y,z).
FACE=[
 dict(lamp=[(2.17,.345,.560),(2.13,.52,.522),(1.99,.70,.545),(1.80,.80,.600),(1.82,.78,.640),(1.96,.66,.668),(2.09,.48,.640),(2.15,.355,.606)],bulbs=[(2.12,.455,.580,.027),(2.03,.600,.602,.030)],strip=[(2.13,.40,.545),(2.10,.53,.535),(1.97,.70,.560),(1.85,.775,.600)],floor='lower',
  hl=[(1.60,.722),(1.78,.705),(1.90,.690)],hc=[(2.15,.350,.606),(2.19,.18,.612),(2.20,0,.614)],seam=[(1.80,.600),(1.70,.555),(1.60,.545)],
  mouth=([(-.40,.215),(.40,.215),(.455,.34),(.40,.405),(-.40,.405),(-.455,.34)],),side=[(.535,.215),(.735,.245),(.730,.365),(.575,.395)],fog=(.625,.300,.036),lip=.035),
 dict(mbulbs=[(2.00,.600,.634,.024)],mamber=[(1.965,.715,.604),(1.80,.769,.612),(1.80,.767,.666),(1.955,.715,.670)],pod=(1.575,1.865,.505,.330,.120,.012,.016,'trim'),marker=[(2.03,.52,.600),(1.95,.735,.603),(1.80,.770,.610),(1.80,.768,.668),(1.95,.728,.672),(2.02,.52,.668)],
  hl=[(1.60,.728),(1.80,.722),(1.905,.705)],hc=[(1.92,.700,.692),(2.00,.52,.692),(2.02,.25,.692),(2.03,0,.692)],seam=[(1.74,.585),(1.62,.585)],
  mouth=([(-.46,.245),(.46,.245),(.44,.365),(-.44,.365)],[(-.47,.600),(.47,.600),(.47,.672),(-.47,.672)]),slats=(.600,.672,.465,3),blink=[(.50,.440),(.71,.445),(.71,.485),(.50,.480)],lip=.030),
 dict(lamp=[(2.16,.385,.500),(2.11,.53,.462),(2.00,.685,.485),(1.86,.775,.555),(1.775,.765,.635),(1.83,.665,.682),(1.96,.53,.650),(2.09,.41,.580)],bulbs=[(2.10,.480,.520,.034),(2.01,.600,.560,.040),(1.89,.700,.605,.030)],floor='steel',round=.05,
  hl=[(1.55,.735),(1.72,.705),(1.82,.668)],hc=[(2.09,.405,.582),(2.15,.20,.600),(2.17,0,.605)],seam=[(1.80,.560),(1.70,.545),(1.62,.545)],
  mouth=([(-.40,.250),(.40,.250),(.455,.315),(.40,.385),(-.40,.385),(-.455,.315)],),side=[(.515,.335),(.665,.350),(.665,.392),(.530,.398)],fog=(.590,.368,.024),lip=.030),
 dict(lamp=[(2.17,.365,.585),(2.10,.66,.585),(1.97,.775,.592),(1.80,.812,.605),(1.79,.808,.690),(1.95,.760,.712),(2.06,.66,.712),(2.13,.375,.700)],bulbs=[(2.13,.455,.645,.040),(2.10,.590,.648,.040)],floor='steel',amber=[(2.055,.690,.592),(1.95,.780,.598),(1.81,.810,.612),(1.80,.806,.684),(1.95,.754,.704),(2.045,.682,.704)],
  hl=[(1.62,.750),(1.80,.752),(1.95,.750)],hc=[(2.13,.370,.703),(2.15,.20,.710),(2.16,0,.710)],seam=[(1.80,.572),(1.74,.556),(1.66,.550)],
  mouth=([(-.40,.235),(.40,.235),(.385,.375),(-.385,.375)],[(-.325,.585),(.325,.585),(.335,.690),(-.335,.690)]),slats=(.585,.690,.325,2),side=[(.57,.262),(.735,.275),(.735,.350),(.575,.352)],fog=(.630,.308,.030),lip=.030),
 dict(mbulbs=[(2.07,.550,.462,.027),(2.00,.660,.470,.026,'amber')],side=[(.600,.232),(.715,.248),(.700,.318),(.612,.312)],pod=(1.480,1.800,.475,.300,.118,.050,.075,'paint'),marker=[(2.135,.462,.412),(2.05,.625,.418),(1.945,.738,.446),(1.95,.728,.502),(2.03,.628,.516),(2.115,.466,.492)],
  hl=[(1.30,.655),(1.50,.628)],hc=[(1.782,.345,.66),(1.835,.18,.655),(1.852,0,.655)],seam=[(1.752,.655),(1.70,.590),(1.635,.530),(1.575,.500)],
  mouth=([(-.47,.215),(.47,.215),(.535,.270),(.47,.335),(-.47,.335),(-.535,.270)],),fog=(.455,.275,.036),lip=.050),
 dict(lamp=[(2.20,.395,.612),(2.16,.62,.606),(2.10,.745,.606),(1.95,.800,.618),(1.93,.798,.700),(2.00,.775,.752),(2.09,.680,.762),(2.14,.405,.732)],bulbs=[(2.16,.500,.672,.046),(2.12,.640,.678,.046)],floor='steel',amber=[(2.09,.745,.625),(1.98,.795,.628),(1.95,.795,.690),(1.99,.780,.735),(2.05,.750,.740)],
  hl=[(1.62,.770),(1.85,.768),(1.99,.762)],hc=[(2.14,.400,.736),(2.15,.365,.712),(2.17,.20,.706),(2.17,0,.706)],seam=[(1.93,.594),(1.84,.575),(1.74,.565)],
  mouth=([(-.375,.255),(.375,.255),(.365,.435),(-.365,.435)],[(-.340,.608),(.340,.608),(.345,.690),(-.345,.690)]),slats=(.608,.690,.340,2),side=[(.500,.290),(.725,.300),(.725,.385),(.500,.385)],blink=[(.555,.495),(.690,.500),(.690,.545),(.555,.542)],lip=.035)]
# tail: outline, then what sits in it: red, amber and clear panels, round lamps (x,y,z,radius,colour)
REARS=[
 dict(lamp=[(-2.26,.330,.735),(-2.23,.56,.668),(-2.12,.77,.655),(-1.95,.830,.668),(-1.90,.825,.760),(-1.98,.79,.822),(-2.14,.68,.826),(-2.24,.40,.782)],red=[[(-2.22,.52,.695),(-2.12,.76,.670),(-1.96,.825,.684),(-1.93,.822,.745),(-2.10,.74,.752),(-2.21,.50,.752)]],amber=[[(-2.20,.52,.766),(-2.09,.735,.766),(-1.94,.815,.762),(-1.98,.79,.808),(-2.13,.69,.812),(-2.20,.53,.796)]],clear=[[(-2.24,.37,.737),(-2.22,.49,.708),(-2.22,.48,.782),(-2.235,.41,.770)]],seam=[(-1.90,.655),(-1.80,.610),(-1.67,.585)],plate=.480),
 dict(lamp=[(-2.13,.400,.628),(-2.12,.62,.626),(-2.09,.735,.628),(-2.00,.775,.640),(-1.98,.770,.790),(-2.07,.725,.800),(-2.10,.62,.802),(-2.11,.400,.800)],red=[[(-2.13,.545,.640),(-2.115,.690,.640),(-2.10,.685,.786),(-2.11,.545,.788)],[(-2.12,.415,.715),(-2.12,.530,.715),(-2.11,.530,.788),(-2.12,.415,.786)]],amber=[[(-2.10,.705,.642),(-2.00,.770,.652),(-1.985,.765,.780),(-2.07,.705,.785)]],clear=[[(-2.13,.415,.640),(-2.12,.530,.640),(-2.12,.530,.700),(-2.13,.415,.700)]],seam=[(-1.98,.600),(-1.62,.600)],plate=.700,panel=[(-.392,.632),(.392,.632),(.392,.796),(-.392,.796)]),
 dict(lamp=[(-2.28,.255,.715),(-2.27,.35,.668),(-2.22,.55,.650),(-2.08,.73,.660),(-2.00,.790,.705),(-2.02,.780,.765),(-2.14,.68,.800),(-2.24,.48,.808),(-2.28,.30,.785)],rounds=[(-2.27,.335,.730,.043,'lens'),(-2.25,.450,.730,.050,'tail'),(-2.19,.575,.730,.052,'tail'),(-2.09,.700,.730,.046,'amber')],seam=[(-2.00,.620),(-1.86,.600),(-1.70,.595)],plate=.520,round=.055),
 dict(lamp=[(-2.46,.405,.735),(-2.43,.60,.733),(-2.38,.745,.735),(-2.26,.815,.745),(-2.25,.812,.862),(-2.36,.755,.882),(-2.41,.60,.886),(-2.44,.410,.886)],red=[[(-2.45,.420,.818),(-2.42,.60,.816),(-2.37,.750,.816),(-2.27,.810,.812),(-2.27,.808,.856),(-2.36,.750,.872),(-2.41,.60,.874),(-2.44,.422,.874)],[(-2.43,.600,.746),(-2.38,.742,.747),(-2.27,.812,.755),(-2.27,.812,.802),(-2.38,.742,.806),(-2.43,.600,.806)]],clear=[[(-2.45,.420,.748),(-2.43,.585,.746),(-2.43,.585,.806),(-2.45,.420,.808)]],seam=[(-2.25,.690),(-2.10,.660),(-1.80,.640)],plate=.800),
 dict(lamp=[(-2.08,.38,.600),(-1.98,.66,.604),(-1.82,.775,.625),(-1.78,.785,.675),(-1.84,.760,.722),(-1.98,.64,.738),(-2.06,.38,.744)],band=(.600,.744,.40),rounds=[(-2.00,.590,.670,.046,'tail'),(-2.045,.475,.670,.046,'tail'),(-1.90,.700,.672,.036,'amber')],seam=[(-1.80,.600),(-1.72,.575),(-1.62,.565)],plate=.470,round=.03),
 dict(circ=[(-2.36,.600,.795,.094),(-2.37,.385,.795,.074)],seam=[(-2.18,.690),(-1.95,.655),(-1.78,.645)],plate=.500)]
# Reference boxes (length, width, height, wheelbase), checked at build time.
REAL=[(4.445,1.695,1.285,2.525),(4.205,1.625,1.335,2.400),(4.515,1.810,1.275,2.550),(4.715,1.755,1.400,2.730),(4.285,1.760,1.230,2.425),(4.600,1.785,1.360,2.665),(4.715,1.755,1.400,2.730),(4.235,1.760,1.515,2.600),(4.560,1.695,1.850,2.825)]
# Road cars for traffic: the same modeller without the race parts.
ROAD=dict(stock=True,wing=None,vents='none',tails='ae86',front='jzx',bulge=.030,arch=(.028,.030),wheel=2,two=None,edge=1.,ax=(1.30,-1.30,.845,.845),zb0=.17)
sal=dict(CARS[3]); sal.update(ROAD,tails='jzx',ax=(1.365,-1.365,.850,.850)); CARS.append(sal)
hat=dict(BASE); hat.update(ROAD,doors=4,heads='jzx',cowl=.92,rb=None,
   zt=[(-2.02,1.02),(-1.92,1.12),(-1.72,1.32),(-1.45,1.43),(-.9,1.475),(-.3,1.485),(.10,1.445),(.40,1.33),(.80,1.08),(.98,.985),(1.2,.945),(1.55,.89),(1.9,.80),(2.12,.72)],
   zs=[(-2.02,.96),(-1.4,.97),(-.8,.95),(0,.93),(.9,.90),(1.3,.855),(1.9,.74),(2.12,.66)], wr=[(-2.02,.66),(-1.6,.60),(-1.2,.59),(-.3,.595),(.2,.61),(.8,.66),(1.0,.69),(1.5,.63),(2.12,.55)], ws=[(-2.02,.76),(-1.6,.80),(-1,.805),(1,.80),(1.7,.785),(2.12,.715)],
   nose=[(.17,1.98),(.27,2.06),(.40,2.10),(.52,2.09),(.64,2.05),(.73,1.98)], nbow=.22, npow=2.6, tail=[(.20,-1.92),(.34,-2.02),(.55,-2.05),(.75,-2.03),(.95,-1.98),(1.05,-1.95)], tbow=.12, crease=(.80,.01,.012), win=dict(front=(.72,.30),rear=(-1.36,-1.62),div=(-.22,-.25)))
CARS.append(hat)
van=dict(hat); van.update(cowl=1.30,rb=None,
   zt=[(-2.2,1.72),(-2.1,1.80),(-1.6,1.86),(-.5,1.88),(.2,1.86),(.55,1.76),(1.0,1.36),(1.28,1.10),(1.45,1.035),(1.8,.94),(2.1,.86),(2.25,.79)],
   zs=[(-2.2,1.06),(0,1.06),(1.2,1.02),(1.6,.95),(2.0,.84),(2.25,.74)], wr=[(-2.2,.70),(0,.70),(.6,.69),(1.2,.69),(1.5,.66),(2.25,.57)], ws=[(-2.2,.80),(0,.82),(1.2,.81),(1.8,.79),(2.25,.73)],
   nose=[(.20,2.04),(.30,2.14),(.42,2.19),(.56,2.18),(.68,2.15),(.80,2.08)], nbow=.20, tail=[(.22,-2.06),(.36,-2.16),(.55,-2.20),(1.0,-2.20),(1.6,-2.14),(1.9,-2.06)], tbow=.06, win=dict(front=(1.0,.56),rear=(-1.70,-1.76),div=(.10,.08)))
CARS.append(van)

# ------------------------------------------------------------------ shell
SEG=[2,3,24,14,3,10,22]; RADN=[4,6,4,3,7]   # subdivisions between corners, and per fillet
def section(p,rad):
    """Rounded polyline with constant topology: straight runs are subdivided, corners become arcs."""
    P=[np.array(q,float) for q in p]; out=[P[0][None]]; prev=P[0]
    for i in range(1,len(P)-1):
        a=P[i-1]-P[i]; b=P[i+1]-P[i]; la,lb=np.linalg.norm(a)+1e-9,np.linalg.norm(b)+1e-9; r=min(rad[i-1],la*.47,lb*.47); A=P[i]+a/la*r; B=P[i]+b/lb*r
        n=SEG[i-1]; out.append(np.array([prev+(A-prev)*t for t in np.linspace(0,1,n+2)[1:]])); t=np.linspace(0,1,RADN[i-1]+1)[1:,None]; out.append((1-t)**2*A+2*t*(1-t)*P[i]+t*t*B); prev=B
    n=SEG[len(P)-2]; out.append(np.array([prev+(P[-1]-prev)*t for t in np.linspace(0,1,n+2)[1:]])); return np.concatenate(out)
# Greenhouse in side view: screen base, front header, rear header, backlight base, crown of the roof line, header radii.
# Screens are nearly straight and the roof nearly flat between tight header corners, the way pressed steel and laminated glass are.
CAB=[dict(A=(.880,.885),B=(.120,1.222),C=(-.82,1.212),D=(-1.56,.950),sag=.020,rB=.13,rC=.16),
 dict(A=(.655,.908),B=(.035,1.280),C=(-1.00,1.282),D=(-1.93,.958),sag=.016,rB=.10,rC=.14),
 dict(A=(.560,.915),B=(-.115,1.212),C=(-.84,1.212),D=(-1.90,.985),sag=.026,rB=.16,rC=.22),
 dict(A=(.900,.942),B=(.215,1.330),C=(-1.03,1.330),D=(-1.68,1.030),sag=.026,rB=.12,rC=.15),
 dict(A=(.530,.868),B=(-.085,1.162),C=(-.70,1.166),D=(-1.42,.936),sag=.028,rB=.16,rC=.20),
 dict(A=(.840,.938),B=(.150,1.296),C=(-.88,1.292),D=(-1.52,1.000),sag=.022,rB=.11,rC=.13),
 dict(A=(.900,.942),B=(.215,1.330),C=(-1.03,1.330),D=(-1.68,1.030),sag=.026,rB=.12,rC=.15),
 dict(A=(.985,.988),B=(.235,1.440),C=(-1.62,1.420),D=(-2.00,1.08),sag=.045,rB=.14,rC=.16),
 dict(A=(1.385,1.055),B=(.600,1.800),C=(-2.02,1.840),D=(-2.19,1.74),sag=.040,rB=.16,rC=.12)]
for d_,q_ in zip(CARS,CAB): d_['cab']=q_
ROADF,ROADT=[],[]
for i_ in range(9):   # every car, those in traffic too, uses a body fitted to photographs
    k_=3 if i_==6 else i_; CARS[i_].update(carforms.FORMS[k_].get('d',{}),cab=carforms.CABS[k_],form=carforms.FORMS[k_])
    if i_<6: FACE[i_],REARS[i_]=carfaces.tables(i_)
    else: t_=carfaces.tables(k_); ROADF.append(t_[0]); ROADT.append(t_[1])
def lay(d):
    """Set up the fitted body and read the simple curves off it that the fittings are placed by."""
    F=form.Form(d); d['_F']=F; A,B,C,D=F.cab; X=np.linspace(-2.05,1.95,81); z=np.full_like(X,1.0)
    for _ in range(12): z=.5*z+.5*F.roof(np.clip(X,D,A),np.clip(F.glass(np.clip(X,D,A),z),.05,.9))
    zf=F.top(X,F.yb(X)); cab=(X>D)&(X<A)&(z>zf); belt=np.where((X>D-.05)&(X<A+.05),F.top(X,F.yb(X)),F.ze(X)); wr=np.where(cab,F.glass(X,np.maximum(z,zf)),F.yb(np.clip(X,D,A)))
    if F.mono: belt=np.interp(X,*zip(*F.q['belt'])); wr=F.side(X,belt+.4)
    d['zs']=list(zip(X,belt)); d['wr']=list(zip(X,wr)); d['ws']=list(zip(X,np.max([F.side(X,np.full_like(X,q)) for q in(.35,.45,.55,.65,.75)],0))); d['tbow']=.12
    V,P=F.mesh(); d['zt']=[(x,float(F.zt(x))) for x in np.linspace(V[:,0].min(),V[:,0].max(),60)]; xs=np.linspace(-2.1,1.95,280); d['_rows']=(xs,F.rows(xs)); return V,P
def cabline(d,n=160):
    """The roof line as a dense polyline, rear to front."""
    q=d['cab']; A,B,C,D=[np.array(q[k],float) for k in 'ABCD']
    def bow(p0,p1,s,m): t=np.linspace(0,1,m)[:,None]; e=p1-p0; nn=np.array([e[1],-e[0]])/np.linalg.norm(e); nn=nn if nn[1]>0 else -nn; return p0+e*t+nn*s*4*t*(1-t)
    out=[]; L=[bow(D,C,.022 if np.linalg.norm(C-D)>.45 else .006,40),bow(C,B,q['sag'],40),bow(B,A,.020,40)]; P=L[0]
    for nx_,r in((L[1],q['rC']),(L[2],q['rB'])):
        p=P[-1]; da=np.linalg.norm(P-p,axis=1); db=np.linalg.norm(nx_-p,axis=1); r1=min(r,da.max()*.45); r2=min(r,db.max()*.45); a=P[da>r1]; b=nx_[db>r2]; t=np.linspace(0,1,12)[:,None]; P=np.concatenate([a,(1-t)**2*a[-1]+2*t*(1-t)*p+t*t*b[0],b])
    return P[np.argsort(P[:,0])]
def topline(d,x):
    """Height of the car's centre line, and how far the cabin stands above the body there (0..1)."""
    if '_F' in d: F=d['_F']; x=np.asarray(x,float); low=F.zt(x); top=np.where((x<F.cab[0])&(x>F.cab[3]),F.roof(x,0*x),-9); return np.maximum(low,top),np.where(top>low,top-low,0.)
    q=d['cab']; keys=[k for k in d['zt'] if k[0]>=q['A'][0]-.02 or k[0]<=q['D'][0]+.02]; low=interp(keys,x); P=cabline(d); top=np.interp(x,P[:,0],P[:,1],left=-9,right=-9); return np.maximum(low,top),np.where(top>low,top-low,0.)
def shell(d):
    if d.get('form'): return lay(d)
    eg=d['edge']; FX,RX=d['ax'][:2]; q=d['cab']; Ax,Bx,Cx,Dx=[q[k][0] for k in 'ABCD']
    x1=max(k[0] for k in d['zt']); x0=min(k[0] for k in d['zt']); nx,tx=1.72,-1.72
    if x0>-2.1: tx=x0+.40
    # a strongly bowed end must start wrapping early enough never to fold back over itself
    nx=min(nx,d['nose'][-1][1]-d['nbow']-.02); tx=max(tx,d['tail'][-1][1]+d['tbow']+.02) if x0<=-2.1 else tx
    xs=np.concatenate([np.linspace(x0,tx,26),np.linspace(tx,nx,270)[1:],np.linspace(nx,x1,28)[1:]]); rows=[]; ZT,UP=topline(d,xs)
    for x,zt,up in zip(xs,ZT,UP):
        zs,zb,wr,ws=[float(interp(d[k],np.array([x]))[0]) for k in('zs','zs','wr','ws')]; zb=max(d['zb0'],d['zb0']+.10*float(sm(-1.75,-2.2,x))+.02*float(sm(1.9,2.2,x))); zs=min(zs,zt-.03); zm=min(d['zm'],zs-.09); cab=float(sm(.02,.20,up)); wm=ws+d['bulge']; wr=wr+.030*cab
        crown=.030+.004*cab; r=[.05,.20,.040+.055*(1-cab),.030,.072+.10*float(sm(.7,1.2,x))]; zr=zt-crown
        t=.18; mid=np.array([ws+(wr-ws)*t,zs+(zr-zs)*t]); wg=ws-.050; g=np.array([wg+(wr-wg)*.05,zs+.026]); m=mid+(g-mid)*cab
        rows.append(section([(0,zb),(wm-.045,zb),(wm,zm),(ws,zs),tuple(m),(wr,zr),(0,zr)],[.055,.22,r[2]*eg,r[3],r[4]*(eg if cab<.5 else .55+.45*eg)]))
        S_=rows[-1]; k=S_[:,1]>zr-.06*0-.0001; c=np.abs(S_[:,0]/wr); lift=crown*(1-np.clip(c,0,1)**2.1)*sm(zr-.075,zr,S_[:,1])*(S_[:,1]>zs); S_[:,1]+=lift
    R=np.array(rows); Y,Z=R[...,0].copy(),R[...,1].copy(); X=np.repeat(xs[:,None],Y.shape[1],1); UPg=UP[:,None]
    # laminated glass is curved in plan: the middle of the front screen runs forward of its pillars, the rear one backward
    WR_=np.array([float(interp(d['wr'],np.array([x]))[0]) for x in xs])[:,None]+.03; belt=np.array([float(interp(d['zs'],np.array([x]))[0]) for x in xs])[:,None]; c=1-np.clip(np.abs(Y)/WR_,0,1)**2; high=sm(belt-.02,belt+.06,Z)
    mid=.5*(Bx+Cx); X=X+c*high*(.105*sm(mid+.05,Bx+.22,X)*(1-sm(Ax-.02,Ax+.42,X))-(.075 if Cx-Dx>.3 else .02)*(1-sm(Cx-.10,mid,X))*sm(max(Dx-.42,x0+.10),Dx+.02,X))
    # pressed bonnet: the middle stands a little proud between two soft folds that close in towards the nose
    h0,h1=d['hood']; t=np.clip((X-Ax)/(1.95-Ax),0,1); wd=h0+(h1-h0)*t; Z+=d['hoodh']*(1-sm(wd-.016,wd+.022,np.abs(Y)))*sm(Ax+.10,Ax+.24,X)*(1-sm(1.42,1.80,X))*sm(belt-.10,belt-.03,Z)
    side=sm(.60,.76,Y)*(Z>.20)
    # character line: a crisp step running up towards the tail
    zc,sl,dp=d['crease']; line=zc-sl*X; Y-=dp*sm(line-.014,line+.026,Z)*(1-sm(line+.05,line+.18,Z)*.8)*sm(.60,.72,Y)*sm(1.95,1.5,X)*sm(-2.2,-1.9,X)
    # lower sill tuck
    Y-=.022*sm(.42,.24,Z)*side*sm(1.9,1.2,np.abs(X))
    # fenders swell around the wheels; box flares keep a flat face and end in a crisp fold
    for ao,cx,am in zip(arches.pair(3,(FX,RX)),(FX,RX),d['arch']):
        eo=ao.out(X,Z); b=1-sm(-.04,.33,eo); bl=1-sm(.05,.21,eo); b=b*(1-d['blister'])+bl*d['blister']; Y+=am*b*side*sm(.99,.84,Z-.05*(cx<0)); r2=np.hypot(X-cx,(Z-WR)*.75); Z+=.016*(1-d['blister'])*(1-sm(.40,.72,r2))*sm(.55,.72,Y)*sm(.6,.7,Z)*(1-sm(.95,1.05,Z))
    # front wings stand proud of the bonnet in a soft ridge over each wheel
    ch,cy,cw=d['crest']; Z+=ch*np.exp(-((Y-cy)/cw)**2)*sm(Ax-.10,Ax+.35,X)*(1-sm(1.55,2.02,X))*sm(belt-.16,belt-.05,Z)
    # wrap the ends round the bumpers
    for keys,bow,pw,a,lim in((d['nose'],d['nbow'],d['npow'],nx,x1),(d['tail'],d['tbow'],2.6,tx,x0)):
        e=np.clip((X-a)/(lim-a),0,1); en=interp(keys,Z.ravel()).reshape(Z.shape); en=en-np.sign(lim)*bow*np.abs(Y/.80)**pw; rr=(en-a)/(lim-a); pp=np.clip(.92/np.maximum(1-rr,.05),1.,2.2); X=np.where(e>0,a+(lim-a)*(e-(1-rr)*e**pp),X)
        # soften the corner where flank meets face
        q=sm(.80,1.0,e); cz=.50; Y*=1-.055*q*q; Z=cz+(Z-cz)*(1-.055*q*q)
    n,k=X.shape; H=np.stack([X,Y,Z],-1); full=np.concatenate([H,(H*[1,-1,1])[:,-2:0:-1]],1); K=full.shape[1]; F=[grid_faces(n,K,True)]; base=n*K; caps=[]
    for row,keys,bow,pw,sg in((n-1,d['nose'],d['nbow'],d['npow'],1),(0,d['tail'],d['tbow'],2.6,-1)):
        C_=[]; o=full[row]; prev=row*K+np.arange(K); cz=.45*(o[:,2].min()+o[:,2].max())+.05; zz0=interp(keys,o[:,2]); c0=o[:,0]-(zz0-sg*bow*np.abs(o[:,1]/.80)**pw)
        for s in np.linspace(1,0,25)[1:]:
            y=o[:,1]*s; z=cz+(o[:,2]-cz)*s; x=interp(keys,z)-sg*bow*np.abs(y/.80)**pw+c0*s**6
            if s>0: C_.append(np.stack([x,y,z],1)); cur=base+np.arange(K); base+=K; q=np.stack([prev,np.roll(prev,-1),np.roll(cur,-1),cur],1); F.append(q if sg>0 else q[:,::-1]); prev=cur
            else: C_.append(np.tile([x[0],0,cz],(K,1))); caps.append(np.array(C_)); last=[(int(prev[i]),int(prev[(i+1)%K]),base)[::sg] for i in range(K)]; base+=1; F.append(last)
    faces=[tuple(map(int,f)) for q in F for f in (q.tolist() if isinstance(q,np.ndarray) else q)]; tl_,full,ns_=fair(d,full,(caps[1],caps[0])); d['_rows']=(xs,full); return np.concatenate([full.reshape(-1,3),ns_[:-1].reshape(-1,3),ns_[-1][:1],tl_[:-1].reshape(-1,3),tl_[-1][:1]]),faces

def spline(P,L,loop=False,fix=None):
    """Lay a drafting spline through every line of points at once: P (lines, points, 3), L the shortest wave each spot may keep, in metres.
    It minimises the change of curvature, which is what makes a reflection glide instead of wobble."""
    m,n,_=P.shape
    if loop: q=n//2; P=np.concatenate([P[:,-q:],P,P[:,:q]],1); L=np.concatenate([L[:,-q:],L,L[:,:q]],1)
    h=np.maximum(np.linalg.norm(np.diff(P,axis=1),axis=2),1e-3); N=P.shape[1]; s=np.concatenate([np.zeros((m,1)),np.cumsum(h,1)],1); C=[]; r=np.arange(N-3)
    for k in range(4):   # third derivative by divided differences
        c=np.ones((m,N-3))*6.
        for o in range(4):
            if o!=k: c/=(s[:,r+k]-s[:,r+o])
        C.append(c)
    g=(np.minimum(np.minimum(L[:,:-3],L[:,1:-2]),np.minimum(L[:,2:-1],L[:,3:]))/(2*np.pi))**3*np.sqrt((s[:,3:]-s[:,:-3])/3); C=[c*g for c in C]; w=np.zeros((m,N)); w[:,:-1]+=h/2; w[:,1:]+=h/2
    if fix is not None and not loop: w[:,fix]*=1e4
    out=np.empty_like(P)
    for a in range(0,m,48):
        A=np.zeros((len(P[a:a+48]),N,N)); i=np.arange(N); A[:,i,i]=w[a:a+48]
        for p_ in range(4):
            for q_ in range(4): A[:,r+p_,r+q_]+=C[p_][a:a+48]*C[q_][a:a+48]
        out[a:a+48]=np.linalg.solve(A,P[a:a+48]*w[a:a+48,:,None])
    return out[:,q:q+n] if loop else out
def fair(d,full,caps):
    """One sheet from the middle of the tail, over the car, to the middle of the nose: every line along it and round it becomes a smooth spline."""
    tail,nose=caps; G=np.concatenate([tail[::-1],full,nose]); t0=len(tail); n1=t0+len(full); FX,RX=d['ax'][:2]; Ax,Dx=d['cab']['A'][0],d['cab']['D'][0]; e=min(1.4,d['edge']); up=lambda a,b,t: a+(b-a)*t
    for turn in range(2):
        X,Y,Z=G[...,0],np.abs(G[...,1]),G[...,2]; belt=interp(d['zs'],X.ravel()).reshape(X.shape); zc,sl,_=d['crease']
        front=np.maximum(sm(FX+.30,FX+.62,X),sm(RX-.30,RX-.62,X)); cab=sm(belt-.03,belt+.01,Z)*sm(Dx-.16,Dx-.02,X)*(1-sm(Ax+.02,Ax+.16,X)); line=np.exp(-((Z-zc+sl*X-.01)/.035)**2)*(Y>.6)*(1-front); low=1-sm(d['zb0']+.02,d['zb0']+.10,Z)
        k=np.arange(len(G)); ring=np.minimum(np.abs(k-t0),np.abs(k-n1+1)); corner=np.exp(-(ring/9.)**2)[:,None]; inner=np.maximum(sm(t0-11,t0-20,k),sm(n1+11,n1+20,k))[:,None]; pole=np.maximum(sm(t0-17,t0-23,k),sm(n1+17,n1+23,k))[:,None]
        along=up(up(.62-.30*d['blister'],.40,front),.13+.16*e,corner); along=up(up(along,.03,cab),.004,pole); G=spline(G.transpose(1,0,2),along.T,fix=[0,-1]).transpose(1,0,2)
        round_=up(up(.20+.10*e,.24+.10*e,front),.05,line); round_=up(up(round_,.04,np.maximum(cab,low)),.002,inner); G[1:-1]=spline(G[1:-1],np.broadcast_to(round_,X.shape)[1:-1],loop=True); G[...,1]=.5*(G[...,1]-np.roll(G[...,1][:,::-1],1,1)); m_=np.roll(G[:,::-1],1,1); G[...,0]=.5*(G[...,0]+m_[...,0]); G[...,2]=.5*(G[...,2]+m_[...,2])
    out=[G[:t0][::-1],G[t0:n1],G[n1:]]
    for c in(0,2):   # all lines meet in one point here: lay one even surface through the ring around it and let that carry the middle
        q=out[c]; k_=np.arange(len(q)); y0,z0=.8,q[-1,0,2]; B_=lambda p: (lambda y,z: np.stack([y**a*z**b for a in(0,2,4) for b in range(5) if a+b<6],-1))(p[...,1]/y0,(p[...,2]-z0)/.3); r=q[7:17].reshape(-1,3); cf=np.linalg.lstsq(B_(r),r[:,0],rcond=None)[0]; f=sm(8,15,k_)[:,None]; q[...,0]=q[...,0]*(1-f)+(B_(q)@cf)*f
    return tuple(out)
# ------------------------------------------------------------------ projecting details onto the shell
class Skin:
    def __init__(s,V,F,form=None):
        s.f=form; s.b=BVHTree.FromPolygons([tuple(v) for v in V.tolist()],F); s.V=V; s.F=F; N=np.zeros_like(V)
        q=np.array([f if len(f)==4 else f+(f[-1],) for f in F]); n=np.cross(V[q[:,2]]-V[q[:,0]],V[q[:,3]]-V[q[:,1]]); n[(q[:,2]==q[:,3])]=np.cross(V[q[:,1]]-V[q[:,0]],V[q[:,2]]-V[q[:,0]])[q[:,2]==q[:,3]]
        n/=np.linalg.norm(n,axis=1)[:,None]+1e-12
        for k in range(4): np.add.at(N,q[:,k],n)
        c=V.mean(0); s.sg=1. if (n*(V[q].mean(1)-c)).sum()>0 else -1.; s.N=N/(np.linalg.norm(N,axis=1)[:,None]+1e-9)*s.sg
    def nrm(s,p):
        """Interpolated normal of the pristine surface and the distance to it."""
        if s.f is not None: n,dst=s.nrms([p]); return n[0],dst[0]
        q,_,i,dst=s.b.find_nearest(Vector(p)); f=list(s.F[i]); q=np.array(q); T=s.V[f]; best=None
        if len(f)==4:   # find the place inside the four corners, then blend evenly
            a,b,c,e=T[0],T[1]-T[0],T[3]-T[0],T[0]-T[1]+T[2]-T[3]; u=v=.5
            for _ in range(6):
                r=a+b*u+c*v+e*u*v-q; J=np.stack([b+e*v,c+e*u],1); du=np.linalg.lstsq(J,-r,rcond=None)[0]; u=min(1.,max(0.,u+du[0])); v=min(1.,max(0.,v+du[1]))
            w=np.array([(1-u)*(1-v),u*(1-v),u*v,(1-u)*v])
        else:
            J=np.stack([T[1]-T[0],T[2]-T[0]],1); u,v=np.linalg.lstsq(J,q-T[0],rcond=None)[0]; w=np.array([1-u-v,u,v]+[0.]*(len(f)-3))
        n=(s.N[f]*w[:,None]).sum(0); return n/np.linalg.norm(n),dst
    def nrms(s,P):
        P=np.array([tuple(p) for p in P],float)
        if s.f is None: R=[s.nrm(p) for p in P]; return np.array([r[0] for r in R]),np.array([r[1] for r in R])
        g=np.concatenate([s.f.grad(P[a:a+4000]) for a in range(0,len(P),4000)]); l=np.linalg.norm(g,axis=1)+1e-9; return g/l[:,None],np.abs(s.f(P))/l
    def hit(s,o,d):
        p,n,_,_=s.b.ray_cast(Vector(o),Vector(d).normalized())
        if p is None: p,n,_,_=s.b.find_nearest(Vector(o))
        n=np.array(n); n=n if np.dot(n,d)<0 else -n; return np.array(p),n
def F_side(sg): return lambda u,v:((u,sg*2.,v),(0,-sg,0))
F_top=lambda u,v:((u,v,3.),(0,0,-1))
def F_front(k=0.): return lambda u,v:((3.,u,v+(3-2.1)*k),(-1,0,-k))
def F_rear(k=0.): return lambda u,v:((-3.,u,v+(3-2.15)*k),(1,0,-k))
def F_at(c,P3,yaw=None):
    """A flat frame laid against the body where the given points sit: returns it with the points in its own coordinates."""
    H=[]; N=[]
    for p in P3: q,_,_,_=c.sk.b.find_nearest(Vector(p)); H.append(np.array(q)); N.append(c.sk.nrm(q)[0])
    H=np.array(H); n=np.mean(N,0); n/=np.linalg.norm(n); u=np.cross([0,0,1.],n); u/=np.linalg.norm(u); v=np.cross(n,u); o=H.mean(0)
    to=lambda p: (float((np.array(p)-o)@u),float((np.array(p)-o)@v)); fr=lambda a,b: (tuple(o+u*a+v*b+n*.35),tuple(-n)); return fr,[to(p) for p in P3],to
def rp(pts,r=.03,seg=5):
    """Closed polygon with rounded corners."""
    n=len(pts); P=[np.array(p,float) for p in pts]; out=[]; r=r if isinstance(r,(list,tuple)) else [r]*n
    for i,p in enumerate(P):
        a=P[i-1]-p; b=P[(i+1)%n]-p; la,lb=np.linalg.norm(a),np.linalg.norm(b); q=min(r[i],la*.48,lb*.48); A=p+a/la*q; B=p+b/lb*q; out+=[(1-t)**2*A+2*t*(1-t)*p+t*t*B for t in np.linspace(0,1,seg+1)]
    return np.array(out)
def inset(P,k):
    """The same outline drawn k further in."""
    P=np.asarray(P,float); a=np.roll(P,1,0); b=np.roll(P,-1,0); t=b-a; t/=np.linalg.norm(t,axis=1)[:,None]+1e-12; n=np.stack([-t[:,1],t[:,0]],1); x,y=P.T; A=(x*np.roll(y,-1)-np.roll(x,-1)*y).sum(); return P+n*(k if A>0 else -k)
def soft(P,r=.020):
    """A picked outline as a drawn one: gentle corners flow, real corners keep a small radius."""
    Q=[np.array(p,float) for p in P]; R=[]
    for i,p in enumerate(Q): a=Q[i-1]-p; b=Q[(i+1)%len(Q)]-p; c=float(a@b/(np.linalg.norm(a)*np.linalg.norm(b)+1e-12)); R.append(.5 if c<-.80 else r)
    return rp(Q,R,5)
def lid_of(xa,xb,yc,wd,r0,r1,sg):
    if isinstance(r0,list): return soft([(x,sg*y) for x,y in r0],.024)
    b=.050 if r1>.05 else 0.; w=wd/2; P=[(xa,yc-w),(xb,yc-w),(xb-b,yc+w),(xa+b*.3,yc+w)]; return rp([(x,sg*y) for x,y in P],[r0,r1*.75,r1,r0],9)
def up_inv(p,xh,zh,th): c,s_=math.cos(th),math.sin(th); return np.stack([xh+(p[:,0]-xh)*c+(p[:,2]-zh)*s_,p[:,1],zh-(p[:,0]-xh)*s_+(p[:,2]-zh)*c],1)
def dense(P,step,closed=True):
    out=[]; m=len(P) if closed else len(P)-1
    for i in range(m): a,b=np.array(P[i],float),np.array(P[(i+1)%len(P)],float); k=max(1,int(np.ceil(np.linalg.norm(b-a)/step))); out+=[a+(b-a)*j/k for j in range(k)]
    if not closed: out.append(np.array(P[-1],float))
    return np.array(out)
def inside(P,q):
    x,y=q[:,0][:,None],q[:,1][:,None]; a=P; b=np.roll(P,-1,0); c=((a[:,1]>y)!=(b[:,1]>y))&(x<(b[:,0]-a[:,0])*(y-a[:,1])/(b[:,1]-a[:,1]+1e-12)+a[:,0]); return c.sum(1)%2==1
QUICK=os.environ.get('QUICK','')   # 'rear' or 'front': only that end of the car in full, for trying shapes out
class Car:
    def __init__(s,d): s.gl=[]; s.lamps=[]; s.lite=False; s.pop=[]; s.popgl=[]; s.hinge=None; s.d=d; s.root=link(bpy.data.objects.new('Car',None)); s.m={k:None for k in COL}
    def mt(s,k):
        if s.m[k] is None:
            c=COL[k]; r={'paint':.24,'glass':.03,'lower':.4,'trim':.5,'rubber':.85,'rim':.22,'steel':.3,'dark':.95,'head':.1,'lens':.06,'carbon':.3,'plate':.5,'cabin':.8,'seat':.8,'suit':.8,'belt':.6,'bowl':.12,'clear':.02}.get(k,.25); e={'tail':6,'brake':14,'head':25,'taildim':.5,'amber':.8}.get(k)
            s.m[k]=mat(k,c,r,1. if k in('rim','steel','lens','bowl') else 0.,emit=c if e else None,es=e or 0,coat=1. if k in('paint','glass','taildim','carbon') else 0)
        return s.m[k]
    def patch(s,poly,fr,m,off=.002,step=.045,smooth=60,pane=False,holes=()):
        ribs=m=='amber' and not s.lite; step=.013 if ribs else step; P=dense(poly,step); lo,hi=P.min(0),P.max(0); gx=np.arange(lo[0]+step*.6,hi[0],step); gy=np.arange(lo[1]+step*.6,hi[1],step); G=np.stack(np.meshgrid(gx,gy),-1).reshape(-1,2)
        if len(G): G=G[inside(P,G)]; G=G[[np.min(np.linalg.norm(P-g,axis=1))>step*.45 for g in G]] if len(G) else G
        for h in holes: G=G[~inside(np.asarray(h),G)] if len(G) else G
        A=np.concatenate([P,G]) if len(G) else P; n=n_p=len(P); ed_=[(i,(i+1)%n) for i in range(n)]
        for h in holes: k=len(A); A=np.concatenate([A,h]); ed_+=[(k+i,k+(i+1)%len(h)) for i in range(len(h))]
        vs,_,fs,*_=delaunay_2d_cdt([Vector(a) for a in A],ed_,[],1,1e-6); W=[]
        if holes: q_=np.array([np.mean([tuple(vs[i]) for i in f],0) for f in fs]); bad=np.zeros(len(fs),bool)
        for h in holes: bad|=inside(np.asarray(h),q_)
        if holes: fs=[f for f,x in zip(fs,bad) if not x]
        for v in vs: p,nn=s.sk.hit(*fr(v.x,v.y)); W.append(p+nn*off)
        o=mesh('patch',W,[tuple(f) for f in fs],s.mt(m),smooth,s.root); s.face_out(o,fr); o.data.shade_smooth(); N=list(s.sk.nrms(W)[0])
        if m=='glass':   # a window is one sheet bent to a single smooth sweep: lay an even surface through it so it mirrors without ripples
            uv=np.array([(v.x,v.y) for v in vs]); W=np.array(W); c0=uv.mean(0); k0=np.abs(uv-c0).max(0); q=(uv-c0)/k0; dd=np.array(fr(0,0)[1],float); dd/=np.linalg.norm(dd); O=np.array([fr(*p)[0] for p in uv]); h=(W-O)@dd; x,y=q[:,0],q[:,1]
            A_=np.stack([x**0,x,y,x*x,x*y,y*y,x*x*y,x*y*y,x**3,y**3],1); cf=np.linalg.lstsq(A_,h,rcond=None)[0]; z=np.zeros_like(x); hx=np.stack([z,z+1,z,2*x,y,z,2*x*y,y*y,3*x*x,z],1)@cf/k0[0]; hy=np.stack([z,z,z+1,z,x,2*y,x*x,2*x*y,z,3*y*y],1)@cf/k0[1]
            U_=np.array(fr(1,0)[0])-np.array(fr(0,0)[0]); V_=np.array(fr(0,1)[0])-np.array(fr(0,0)[0]); e=np.clip(A_@cf-h,-.004,.004); e[:n]=0; n_=np.cross(U_[None]+dd*hx[:,None],V_[None]+dd*hy[:,None]); n_/=np.linalg.norm(n_,axis=1)[:,None]; n_*=-np.sign(n_@dd)[:,None]; N=list(n_)
            if pane: o.data.vertices.foreach_set('co',(W+dd*e[:,None]).ravel()); o.data.update()
        if ribs: U_=np.array(fr(1,0)[0])-np.array(fr(0,0)[0]); U_/=np.linalg.norm(U_); N=[n+U_*.38*math.cos(math.pi*v.x/.013)*(k>=n_p) for k,(n,v) in enumerate(zip(N,vs))]; N=[n/np.linalg.norm(n) for n in N]
        o.data.normals_split_custom_set_from_vertices([n.tolist() for n in N])
        if pane: s.gl.append(o); o.name='pane'
        return o
    def unit(s,P3,rad,bulbs,floor,sg,depth=.055,amber=None,strip=None):
        """A lamp as a thing of its own: a hole in the wing with rolled edges, a black gasket, deep walls, a reflector panel with real holes, a round bowl
        with its own bezel behind each hole, and a clear cover that sits just inside the opening and carries the body's curve."""
        free=floor=='free'; floor='lower' if free else floor   # free: large bowls stand in a dark housing, their edges hidden behind the wing
        fh,Q,to=F_at(s,P3); Q=dense(rp(Q,rad),.012); s.pocket(Q,fh,.17,'dark'); s.line(Q,fh,.0040,'dark',True,hole=True); q=lambda k: inset(Q,k)
        s.rim(q(.0025),q(.0085),fh,'trim',-.0015,-.0075); s.rim(q(.0085),q(.0105),fh,floor,-.0075,-depth); ats=lambda P: (lambda H_: H_-s.sk.nrms(H_)[0]*depth)(np.array([s.sk.hit(*fh(*p))[0] for p in P])); at=lambda p: ats([p])[0]; I=q(.0105); H=[]
        lo,hi=I.min(0),I.max(0); gu,gv=np.meshgrid(np.linspace(lo[0],hi[0],72),np.linspace(lo[1],hi[1],36),indexing='ij'); UV=np.stack([gu,gv],-1).reshape(-1,2); M=ats(UV).reshape(72,36,3)
        def meet(y,z,r,A):   # where a round tube running along the lamp's axis meets the slanted panel
            T=np.stack([y+r*np.cos(A),z+r*np.sin(A)],1); f=MP.reshape(-1,2); out=[]
            for t in T:
                i,j=divmod(int(((f-t)**2).sum(1).argmin()),36); i=min(max(i,1),70); j=min(max(j,1),34); J=np.stack([(MP[i+1,j]-MP[i-1,j])/2,(MP[i,j+1]-MP[i,j-1])/2],1); k=np.linalg.lstsq(J,t-MP[i,j],rcond=.05)[0].clip(-1.5,1.5); out.append((gu[i,j]+k[0]*(gu[1,0]-gu[0,0]),gv[i,j]+k[1]*(gv[0,1]-gv[0,0])))
            return np.array(out)
        A=np.linspace(0,2*math.pi,36,endpoint=False)
        for x,y,z,r,*col in bulbs:
            p0=np.array(to((x,sg*y,z))); n0=s.sk.nrm(s.sk.hit(*fh(*p0))[0])[0]; ax=np.array([1.,0,0])*.55+n0*.45; ax/=np.linalg.norm(ax); e1=np.cross([0,0,1.],ax); e1/=np.linalg.norm(e1); e2=np.cross(ax,e1); MP=np.stack([M@e1,M@e2],-1); p0=at(p0); y0,z0=p0@e1,p0@e2; r0=r*1.45; hit_=None
            if free:
                ring=lambda q: q+r*np.cos(A)[:,None]*e1+r*np.sin(A)[:,None]*e2; c0=p0+ax*depth
                while True:
                    R_=ring(c0); m_=inside(Q,np.array([to(p) for p in R_])); f_=s.d['_F'](R_[m_] if m_.any() else R_)
                    if f_.max()<-.009: break
                    c0=c0-ax*.002
                hit_=True
            for k in range(0 if free else 20):   # the largest bowl that fits, allowed to move a little to get there
                r=r0*.955**k
                for e in sorted(((dy,dz) for dy in(-.036,-.024,-.012,0,.012,.024,.036) for dz in(-.030,-.020,-.010,0,.010,.020,.030)),key=lambda q:abs(q[0])+abs(q[1])):
                    U=meet(y0+e[0],z0+e[1],r,A)
                    if inside(I,U).all() and not any(inside(h,U).any() or inside(U,h).any() for h in H): hit_=(y0+e[0],z0+e[1]); break
                if hit_: break
            if not hit_: print('SKIP bulb did not fit',x,y); continue
            if not free: y,z=hit_
            if not free: H.append(U); W=ats(U); print('SKIP? BULB','%.3f'%r); n=36; xc=(W@ax).min()-.003; c0=ax*xc+e1*y+e2*z; C=c0+r*np.cos(A)[:,None]*e1+r*np.sin(A)[:,None]*e2
            if not free:
                o=mesh('sleeve',np.concatenate([W,C]),[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],s.mt(floor),50,s.root); me=o.data
                if sum(np.dot(np.array(p_.normal),c0-np.array(p_.center)) for p_ in me.polygons)<0: me.flip_normals()
            t=np.linspace(0,1,9); B=lathe('bowl',[(r*1.02,-.004),(r*1.0,.0015),(r*.955,.0035),(r*.92,.0005)]+[(r*(.92-.66*u),-r*.95*(1-(1-u)**2)) for u in t[1:]]+[(0,-r*.95)],s.mt('bowl'),40,s.root,smooth=45); L=lathe('bulb',[(r*.50,-r*.62),(r*.52,-r*.40),(r*.47,-r*.24),(r*.36,-r*.13),(r*.20,-r*.06),(0,-r*.035)],s.mt(col[0] if col else 'head'),32,s.root,smooth=70); K=lathe('collar',[(r*.62,-r*.66),(r*.60,-r*.36),(r*.55,-r*.33),(r*.50,-r*.40)],s.mt('trim'),32,s.root,smooth=40)
            for o in(B,L,K): o.location=c0; o.rotation_mode='QUATERNION'; o.rotation_quaternion=Vector((0,1,0)).rotation_difference(Vector(ax))
        if not free: s.patch(I,fh,floor,-depth,.03,holes=H)
        if strip is not None: s.tube([s.at(*to(p),fh,.020) for p in strip],.0055,'head',8)
        if amber is not None: fa,A_,_=F_at(s,amber); s.patch(rp(A_,.012),fa,'amber',-.014)
        s.patch(q(.0022),fh,'clear',-.0010,.03,pane=True); return fh,Q,to
    def popup(s,xa,xb,yc,wd,h,r0,r1,wall,sg):   # r0 may be a drawn outline
        """A lamp that hides under its own lid. Everything is modelled with the lamp down, flush with the wing; the game swings it up on its rear hinge."""
        O=lid_of(xa,xb,yc,wd,r0,r1,sg); w2=wd/2; s.pocket(O,F_top,.165,'dark'); s.line(O,F_top,.0030,'dark',True,hole=True); I=dense(inset(O,.0045),.02); top=lambda x,y: s.sk.hit((x,y,3),(0,0,-1))[0][2]
        zh=top(xa+.02,sg*yc)-.020; xh=xa+.02; th=math.asin(h/(xb-xh)); s.hinge=(xh,zh,th); n0=set(o.name for o in s.root.children); g0=len(s.gl)
        up=lambda p,e=1.: np.stack([xh+(p[:,0]-xh)*math.cos(th)-e*(p[:,2]-zh)*math.sin(th),p[:,1],zh+e*(p[:,0]-xh)*math.sin(th)+(p[:,2]-zh)*math.cos(th)],1)
        s.patch(I,F_top,'paint',0,.03); L=np.array([(x,y,top(x,y)) for x,y in I]); E=np.array(inset(I,.0035)); n=len(I); Rz=up(L); skin=np.array([top(min(x,xb),y) for x,y in Rz[:,:2]])
        lip=np.array([(x,y,top(*p)-.012) for (x,y),p in zip(E,I)]); f2=lambda k: [(i,(i+1)%n,k+(i+1)%n,k+i) for i in range(n)]; recalc(mesh('edge',np.concatenate([L,lip]),f2(n),s.mt('paint'),50,s.root))
        a=up(lip); b=a.copy(); b[:,2]=np.minimum(a[:,2]-.002,skin-.022); ys=np.linspace(yc-w2*.42,yc+w2*.42,9); fx=np.array([max(p_[0]+(q_[0]-p_[0])*(y-p_[1])/(q_[1]-p_[1]) for p_,q_ in zip(np.abs(Rz),np.roll(np.abs(Rz),-1,0)) if (p_[1]-y)*(q_[1]-y)<=0 and p_[1]!=q_[1]) for y in ys]); cf=np.polyfit(ys-yc,fx,2)
        xf=float(cf[2])-(.024 if r1> .05 else .016); sh=lambda y: np.polyval([cf[0],cf[1],0.],np.clip(np.abs(y),ys[0],ys[-1])-yc)   # the face follows the front edge of its own lid
        def under(x,y):   # underside of the raised lid
            x0=x
            for _ in range(4): x0=xh+(x-xh+(top(min(x0,xb),y)-zh)*math.sin(th))/math.cos(th)
            return zh+(x0-xh)*math.sin(th)+(top(min(x0,xb),y)-zh)*math.cos(th)-.013
        k_=.085 if r1> .05 else .060; a[:,0]=np.minimum(a[:,0],xf+sh(a[:,1])-k_); b[:,0]=np.minimum(b[:,0],xf+sh(b[:,1])-k_); sd_=up_inv(np.concatenate([a,b]),xh,zh,th); sd_[:,2]=np.minimum(sd_[:,2],[top(min(x,xb-.012),y)-.007 for x,y in sd_[:,:2]]); recalc(mesh('shroud',sd_,f2(n),s.mt(wall),50,s.root))   # closed, it stays under the lid everywhere
        # the lamp itself, upright when raised
        z1=min(under(xf+float(sh(y)),sg*y) for y in ys[1:-1]); z0=min(top(xf+float(sh(y)),sg*y) for y in ys)-.012; hz=(z1-z0)/2; zc=(z0+z1)/2; hy=w2-(.016 if r1> .05 else .010); pw=3.2 if r1> .05 else 9.; A=np.linspace(0,2*math.pi,56,endpoint=False)
        def loop(x,k,kz=None):
            kz=k if kz is None else kz; out=[]
            for t in A: y=sg*yc+math.copysign(abs(math.cos(t))**(2/pw),math.cos(t))*(hy-k); X=x+float(sh(y)); z=zc+math.copysign(abs(math.sin(t))**(2/pw),math.sin(t))*(hz-kz); out.append((X,y,min(z,under(X,y)) if z>zc else z))
            return np.array(out)
        def band(rows,m): V=up_inv(np.concatenate(rows),xh,zh,th); k=len(A); o=mesh('face',V,[(j*k+i,j*k+(i+1)%k,(j+1)*k+(i+1)%k,(j+1)*k+i) for j in range(len(rows)-1) for i in range(k)],s.mt(m),40,s.root); return s.face_out(o,lambda u,v:((0,0,0),(-1,0,0)))
        g=.017 if r1> .05 else .013; band([loop(xf-.09,0),loop(xf-.004,0),loop(xf,.003),loop(xf,g),loop(xf-.010,g+.002)],'trim'); band([loop(xf-.010,g+.002),loop(xf-.014,g+.006)],'bowl'); rows=[loop(xf-.014-.040*(1-(1-u)**2),g+.006+(hy-g-.006)*.55*u,g+.006+(hz-g-.006)*.62*u) for u in np.linspace(0,1,7)]; band(rows,'bowl')
        def cap(V,m,pane=False): o=mesh('cap',up_inv(V,xh,zh,th),[tuple(range(len(V)))],s.mt(m),40,s.root); s.face_out(o,lambda u,v:((0,0,0),(-1,0,0))); (s.gl.append(o) if pane else None); return o
        cap(rows[-1],'bowl'); x_=xf-.046
        for y in((-.052,.052) if r1> .05 else (0,)):
            r=min(.034,hz-g-.008); o=lathe('bulb',[(r*.95,-.02),(r,0),(r*.86,.010),(r*.55,.017),(0,.020)],s.mt('head'),28,None,smooth=70); V=np.array([v.co for v in o.data.vertices]); kx=1. if r1> .05 else 2.; V=np.stack([V[:,1]+x_+float(sh(sg*yc+y)),-V[:,0]*kx+sg*yc+y,V[:,2]+zc],1); o.data.vertices.foreach_set('co',up_inv(V,xh,zh,th).ravel()); o.data.update(); o.parent=s.root
        cap(loop(xf-.006,g-.001),'clear',True); new=[o for o in s.root.children if o.name not in n0]; s.popgl+=s.gl[g0:]; s.gl=s.gl[:g0]; s.pop+=[o for o in new if o not in s.popgl]
    def rim(s,A,B,fr,m,oa=.0012,ob=.0012):
        """Band between two outlines with the same number of points."""
        V=[]; 
        for P,o in((A,oa),(B,ob)):
            for p in P: h,n=s.sk.hit(*fr(*p)); V.append(h+n*o)
        n=len(A); o=mesh('band',V,[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],s.mt(m),50,s.root); return s.face_out(o,fr)
    def face_out(s,o,fr):
        d=Vector(fr(0,0)[1]); me=o.data; tot=sum((p.normal.dot(d)*p.area for p in me.polygons),0.)
        if tot>0: me.flip_normals()
        return o
    def groove(s,Q,N,w,m,off,seg,closed=False,hole=False):
        """A shut line: a dark slot, and on both sides the painted edge rolling down into it, which is what catches the light on a real panel gap."""
        T=np.roll(Q,-1,0)-np.roll(Q,1,0)
        if not closed: T[0]=Q[1]-Q[0]; T[-1]=Q[-1]-Q[-2]
        B=np.cross(T,N); B/=np.linalg.norm(B,axis=1)[:,None]+1e-9; n=len(Q); V=np.stack([Q-B*w/2+N*off,Q+B*w/2+N*off],1).reshape(-1,3); f=[(2*i,2*i+1,(2*i+3)%(2*n),(2*i+2)%(2*n)) for i in seg]; f=[q if np.dot(np.cross(V[q[1]]-V[q[0]],V[q[2]]-V[q[0]]),N[q[0]//2])>0 else q[::-1] for q in f]
        o=mesh('gap',V,f,s.mt(m),60,s.root)
        if m=='dark' and not s.lite and not s.d['two']:
            r=.0042
            out=1 if ((Q-Q.mean(0))*B).sum()>0 else -1
            for e in((out,) if hole else (-1,1)):
                V=np.stack([Q+B*e*w/2+N*(off+.0001),Q+B*e*(w/2+r*.45)+N*(off+.0001),Q+B*e*(w/2+r)+N*(off-.0005)],1).reshape(-1,3); M=np.stack([N*.45-B*e*.9,N*.9-B*e*.42,N],1).reshape(-1,3); M/=np.linalg.norm(M,axis=1)[:,None]
                f=[(3*i+k,3*i+k+1,(3*i+3)%(3*n)+k+1,(3*i+3)%(3*n)+k) for i in seg for k in(0,1)]; f=[q if np.dot(np.cross(V[q[1]]-V[q[0]],V[q[2]]-V[q[0]]),N[q[0]//3])>0 else q[::-1] for q in f]
                u=mesh('roll',V,f,s.mt('paint'),60,s.root); u.data.shade_smooth(); u.data.normals_split_custom_set_from_vertices(M.tolist())
        return o
    def line(s,path,fr,w=.0050,m='dark',closed=False,off=.0014,step=.025,hole=False):
        if not closed and len(path)>2:
            for _ in range(3): Q=[np.array(p,float) for p in path]; path=[Q[0]]+[q for a,b in zip(Q[:-1],Q[1:]) for q in (a*.75+b*.25,a*.25+b*.75)][1:-1]+[Q[-1]]   # corner cutting
        P=dense(path,step,closed); Q=np.array([s.sk.hit(*fr(*p))[0] for p in P]); return s.groove(Q,s.sk.nrms(Q)[0],w,m,off,list(range(len(Q))) if closed else s.clear_of(Q,len(Q)-1),closed,hole)
    def clear_of(s,Q,k):
        """Which stretches of a gap keep out of the lamps."""
        ok=np.ones(len(Q),bool)
        for to,poly,o in s.lamps: q=np.array([to(p) for p in Q]); ok&=~(inside(poly,q)&(np.linalg.norm(Q-o,axis=1)<.6))
        return [j for j in range(k) if ok[j] and ok[(j+1)%len(Q)]]
    def line3(s,P3,w=.0050,m='dark',off=.0014):
        """A gap along points in space, each dropped onto the nearest skin."""
        Q=[np.array(p,float) for p in P3]
        for _ in range(2): Q=[Q[0]]+[q for a,b in zip(Q[:-1],Q[1:]) for q in (a*.75+b*.25,a*.25+b*.75)][1:-1]+[Q[-1]]
        near=lambda L_: np.array([np.array(s.sk.b.find_nearest(Vector(p))[0]) for p in L_]); Q=near(dense(Q,.025,False)); Q=near(spline(Q[None],np.full((1,len(Q)),.45),fix=[0,-1])[0]); return s.strip(Q,w,m,off)
    def strip(s,Q,w,m,off): Q=np.array(Q); return s.groove(Q,s.sk.nrms(Q)[0],w,m,off,s.clear_of(Q,len(Q)-1))
    def seam3(s,side,sg):
        """Bumper joint: along both flanks and round the end of the car in one unbroken line. side: (x,z) from the corner to the wheel arch."""
        xs_,z0=side[0]; ox=xs_-sg*.02; A=np.linspace(math.radians(88),math.radians(-88),70); L=[]
        for a in A:
            d_=np.array([sg*math.cos(a),math.sin(a),0.]); p,_,_,_=s.sk.b.ray_cast(Vector((ox,0,z0))+Vector(d_)*3,Vector(-d_)); L.append(np.array(p))
        fl=lambda e: [s.sk.hit(*F_side(e)(x,z))[0] for x,z in dense([(xs_-sg*.012,z0)]+list(side[1:]),.012,False) if '_F' not in s.d or s.d['_F'].ar[0 if sg>0 else 1].out(x,z)>.016]
        Q=np.array(fl(1)[::-1]+L+fl(-1)); Q=Q[np.concatenate([[True],np.linalg.norm(np.diff(Q,axis=0),axis=1)>.004])]; Q=spline(Q[None],np.full((1,len(Q)),.55),fix=[0,-1])[0]; s.strip(np.array([np.array(s.sk.b.find_nearest(Vector(p))[0]) for p in Q]),.0050,'dark',.0016)
    def pocket(s,poly,fr,depth,m='dark',floor=None):
        """Cut a recess whose floor follows the surface. Returns nothing; optional floor patch material."""
        P=dense(poly,.03); O=[];I=[]
        for u,v in P: o,dd=fr(u,v); p,_=s.sk.hit(o,dd); dd=np.array(dd)/np.linalg.norm(dd); O.append(p-dd*.12); I.append(p+dd*depth)
        n=len(P); vs,_,fs,ov,*_=delaunay_2d_cdt([Vector(a) for a in P],[(i,(i+1)%n) for i in range(n)],[],1,1e-6)
        back=[o[0] if o else int(np.argmin(np.linalg.norm(P-np.array(v),axis=1))) for v,o in zip(vs,ov)]; fs=[t for t in (tuple(back[i] for i in q) for q in fs) if len(set(t))==len(t)]   # crossings and merged points come back renumbered
        f=[tuple(q) for q in fs]+[tuple(i+n for i in q) for q in fs]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        c=recalc(mesh('cut',O+I,f,s.mt(m),parent=s.root)); s.cut(c)
    def far(s,x): return QUICK and ((x>-.9) if QUICK=='rear' else (x<.9))   # quick looks leave out the holes at the other end
    def cut(s,c):
        if QUICK:
            X=[v.co.x for v in c.data.vertices]
            if max(X)-min(X)<.45 and s.far((min(X)+max(X))/2): c.hide_render=True; bpy.data.objects.remove(c); return
        cut(s.body,c); s.body.modifiers[-1].material_mode='TRANSFER'
    def at(s,u,v,fr,depth=0.): o,d=fr(u,v); p,n=s.sk.hit(o,d); return p+np.array(d)/np.linalg.norm(d)*depth
    def solid(s,c,sz,m,bev=.01,rot=None,seg=3): return box('b',c,sz,s.mt(m),bev,rot,s.root,seg)
    def blob(s,c,sz,m,rot=None,lv=2):
        o=box('blob',c,[q*1.25 for q in sz],s.mt(m),0,rot,s.root); q=o.modifiers.new('s','SUBSURF'); q.levels=q.render_levels=lv; o.data.shade_smooth(); return o
    def ring(s,c,r,w,m,axis='x',sg=-1,depth=.016,n=36):
        o=lathe('ring',[(r+w/2,-.004),(r+w/2,depth*.6),(r+w*.25,depth),(r-w*.25,depth),(r-w/2,depth*.6),(r-w/2,-.004)],s.mt(m),n,s.root); o.location=c; o.rotation_euler=(0,0,math.pi/2 if sg<0 else -math.pi/2); return o
    def dome(s,c,r,m,sg=1,h=.5,n=28): o=lathe('dome',[(r,0)]+[(r*math.cos(t),r*h*math.sin(t)) for t in np.linspace(.15,1.57,8)],s.mt(m),n,s.root,smooth=70); o.location=c; o.rotation_euler=(0,0,math.pi/2 if sg<0 else -math.pi/2); return o
    def tube(s,pts,r,m,n=10,closed=False):
        P=np.array(pts,float); k=len(P); T=np.roll(P,-1,0)-np.roll(P,1,0)
        if not closed: T[0]=P[1]-P[0]; T[-1]=P[-1]-P[-2]
        T/=np.linalg.norm(T,axis=1)[:,None]+1e-9; up=np.array([0,0,1.]); A=np.cross(T,up); bad=np.linalg.norm(A,axis=1)<.2; A[bad]=np.cross(T[bad],[1.,0,0]); A/=np.linalg.norm(A,axis=1)[:,None]; B=np.cross(T,A); a=np.linspace(0,2*np.pi,n,endpoint=False); r=np.broadcast_to(r,(k,)); V=np.concatenate([p+r[i]*(np.cos(a)[:,None]*A[i]+np.sin(a)[:,None]*B[i]) for i,p in enumerate(P)])
        f=[tuple(q) for q in grid_faces(k,n,True).tolist()]; f+=[((k-1)*n+j,(k-1)*n+(j+1)%n,(j+1)%n,j) for j in range(n)] if closed else [tuple(range(n)),tuple(range((k-1)*n,k*n))]
        return recalc(mesh('tube',V,f,s.mt(m),50,s.root))

LAST=[None]
KEEP=float(os.environ.get('KEEP',.42))
def finish(c,keep=KEEP):
    """Apply the cuts, thin the mesh out and give every untouched bit of skin the exact normal of the designed surface, so reflections flow."""
    b=c.body; bpy.context.view_layer.update(); take=lambda: bpy.data.meshes.new_from_object(b.evaluated_get(bpy.context.evaluated_depsgraph_get()),preserve_all_data_layers=True,depsgraph=bpy.context.evaluated_depsgraph_get())
    C=[q.object for q in b.modifiers]; b.modifiers.clear(); area_=lambda m: sum(p.area for p in m.polygons)
    def vol_(m): q=bmesh.new(); q.from_mesh(m); v=q.calc_volume(); q.free(); return v
    for k,o in enumerate(C):   # one cut at a time; a cut that would eat the body is retried nudged and with another solver
        a0=area_(b.data); v0=vol_(b.data); done=False; top0=max(v.co.z for v in b.data.vertices)
        # give the cutter the body's own list of materials, so a solver that goes by number still paints the pocket right
        own=o.data.materials[0] if len(o.data.materials) else None; L_=list(b.data.materials)
        if own is not None:
            if own not in L_: b.data.materials.append(own); L_.append(own)
            o.data.materials.clear(); [o.data.materials.append(m_) for m_ in L_]; o.data.polygons.foreach_set('material_index',[L_.index(own)]*len(o.data.polygons))
        for sol,nud in(('EXACT',0),('EXACT',.0011),('MANIFOLD',0),('FLOAT',.0007)):
            o.location=o.location+Vector((nud,nud*.7,nud*1.3)); q=b.modifiers.new('c','BOOLEAN'); q.object=o; q.operation='DIFFERENCE'; q.solver=sol; (setattr(q,'material_mode','INDEX') if sol=='EXACT' else None)
            bpy.context.view_layer.update(); me=take(); b.modifiers.clear(); a1=area_(me)
            if len(me.vertices) and max(v.co.z for v in me.vertices)<top0+1e-3 and .80*a0<a1<2.2*a0 and -(.9 if vol_(o.data)<.2 else 1.01)*vol_(o.data)<vol_(me)-v0<1e-4: b.data=me; done=True; break
            print('RETRY',k,o.name,sol,round(a0,2),round(a1,2))
        if not done: print('SKIPPED CUT',k,o.name)
    n0=len(b.data.polygons)
    q=b.modifiers.new('t','TRIANGULATE'); q=b.modifiers.new('d','DECIMATE'); q.ratio=keep
    f_=c.d.get('form') if isinstance(c.d.get('form'),dict) else {}; z2=f_.get('crease2')
    if f_.get('bump'):   # the rear bumper keeps its full mesh, and the fold low on it runs on to the wheel: thinning would dent the reflections there
        RX_=c.d['ax'][1]; P_=np.empty(len(b.data.vertices)*3,np.float32); b.data.vertices.foreach_get('co',P_); P_=P_.reshape(-1,3); k_=(P_[:,0]<P_[:,0].min()+.30)&(P_[:,2]<f_['tail_step'][0][0]+.04)&(np.abs(P_[:,1])>.01)&(P_[:,2]>f_['line'][3]+.02)
        if z2 is not None: w_=1.5*min(q_[2] for q_ in f_['bump']); k_|=(P_[:,0]<RX_-.30)&(np.abs(P_[:,2]-z2+f_.get('fall',0.)*2*sm(RX_-.76,RX_+.02,P_[:,0]))<w_+.004)
        fm_=c.d.get('_F')
        if fm_ is not None and (fm_.folds or fm_.pads):   # nor may it touch the folds and pockets of the front bumper, or the edge along its underside
            a_=np.nonzero(P_[:,0]>fm_.FX+.16)[0]; Q_=P_[a_].astype(float); f1=np.zeros(len(P_),bool); f1[a_]=(fm_.busy(Q_)>.10)|(np.abs(Q_[:,2]-fm_.low(Q_[:,0],np.abs(Q_[:,1])))<(.014 if fm_.q.get('r_low',1.)<.03 else .022))&(Q_[:,0]>fm_.FX+.40)
            np_=np.empty(len(b.data.loops),int); b.data.loops.foreach_get('vertex_index',np_); t0_=sum(len(p.vertices)-2 for p in b.data.polygons); t1_=sum(len(p.vertices)-2 for p in b.data.polygons if f1[list(p.vertices)].all()); q.ratio=keep+(1-keep)*t1_/t0_; k_|=f1; print('KEPT FRONT',int(f1.sum()),t1_)
        g_=b.vertex_groups.new(name='thin'); g_.add(np.nonzero(~k_)[0].tolist(),1.,'REPLACE'); g_.add(np.nonzero(k_)[0].tolist(),0.,'REPLACE'); q.vertex_group='thin'; print('KEPT FOLD',int(k_.sum()))
    bpy.context.view_layer.update(); me=take(); print('SKIN',n0,'->',len(me.polygons)); assert len(me.polygons)>3000
    if c.d['two']:
        bm=bmesh.new(); bm.from_mesh(me)
        for xa,xb,A_,B_ in c.d['two']:
            if xa>-5: bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(xa,0,0),plane_no=(1,0,0))
        for xa,xb,A_,B_ in c.d['two']:
            for za,zb in zip(A_,B_): f_=[f for f in bm.faces if xa<f.calc_center_median().x<xb]; bmesh.ops.bisect_plane(bm,geom=list({v for f in f_ for v in f.verts})+list({e for f in f_ for e in f.edges})+f_,plane_co=(max(xa,-5),0,za),plane_no=Vector((za-zb,0,min(xb,5)-max(xa,-5))).normalized())
        bm.to_mesh(me); bm.free(); nm=[m.name.split('.')[0] if m else '' for m in me.materials]; a_,b_=nm.index('paint'),nm.index('lower')
        def dark_(x,z):
            for xa,xb,A_,B_ in c.d['two']:
                if xa<=x<xb: t=(x-max(xa,-5))/(min(xb,5)-max(xa,-5)); return sum(z>u+(w-u)*t for u,w in zip(A_,B_))%2==0
            return False
        for q in me.polygons:
            if q.material_index==a_ and dark_(q.center.x,q.center.z): q.material_index=b_
    b.modifiers.clear(); b.data=me; me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(38))
    N,D=c.sk.nrms([v.co for v in me.vertices]); cn=np.empty(len(me.loops)*3,np.float32); me.corner_normals.foreach_get('vector',cn); cn=cn.reshape(-1,3)
    for p in me.polygons:
        vi=list(p.vertices)
        if D[vi].max()<.0025 and (N[vi]@np.array(p.normal)).min()>.48: cn[p.loop_start:p.loop_start+p.loop_total]=N[vi]
    me.normals_split_custom_set(cn.tolist())
def bowat(d,x):
    q=d['cab']; Ax,Bx,Cx,Dx=[q[k][0] for k in 'ABCD']; mid=.5*(Bx+Cx); return float(.105*sm(mid+.05,Bx+.22,x)*(1-sm(Ax-.02,Ax+.42,x))-(.075 if Cx-Dx>.3 else .02)*(1-sm(Cx-.10,mid,x)))
def cabin(c,d):
    """Hollow the car out and furnish it: dashboard, bucket seats, belts, cage and somebody at the wheel."""
    R=c.root; xs,full=d['_rows']; q=d['cab']; Ax,Bx,Cx,Dx=[q[k][0] for k in 'ABCD']; FX,RX=d['ax'][:2]; m=(xs>Dx+.03)&(xs<Ax-.06); H=full[m][::3].copy(); X0=xs[m][::3]
    for r in H:
        up=r[:,2]>.30; r[:,1]*=.925; r[:,2]=np.where(up,np.maximum(.30,r[:,2]-.036*sm(.70,.95,r[:,2])),.30)
        nr=(np.abs(r[:,0]-RX)<.50)|(np.abs(r[:,0]-FX)<.50); lo=nr&(r[:,2]<.76); r[:,1]=np.where(lo,np.clip(r[:,1],-.43,.43),r[:,1])
    n,K,_=H.shape; c.cut(recalc(mesh('cavity',H.reshape(-1,3),[tuple(f) for f in grid_faces(n,K,True).tolist()]+[tuple(range(K)),tuple(range((n-1)*K,n*K))],c.mt('cabin'),parent=R)))
    top=lambda x: float(topline(d,np.array([x]))[0][0]); sx=Bx-.055; belt=float(interp(d['zs'],np.array([0.]))[0]); s=c.solid; b=c.blob; w=float(interp(d['ws'],np.array([.2]))[0])-.10
    # dashboard: a padded top that rises over the instruments, centre console, three gauges on the pillar side
    xd=Ax-.33; s((xd,0,belt-.095),(.34,2*w-.02,.13),'seat',.045); s((xd-.13,0,belt-.23),(.14,2*w-.10,.20),'cabin',.04); s((xd-.17,-.36,belt-.045),(.16,.34,.09),'seat',.035); s((xd-.20,0,.50),(.30,.20,.36),'cabin',.04); s((xd-.42,0,.40),(.60,.17,.16),'cabin',.03)
    for k in range(3): p=lathe('gauge',[(0,.0),(.024,.0),(.027,.006),(.027,-.03),(0,-.03)],c.mt('trim'),16,R); p.location=(xd-.10,-.07+k*.07,belt-.012); p.rotation_euler=(0,0,math.pi/2)
    s((xd-.195,0,belt-.15),(.012,.17,.10),'lower',.006); c.tube([(xd-.42,.02,.47),(xd-.44,.0,.60)],[.010,.008],'steel',8); b((xd-.44,0,.62),(.045,.045,.045),'trim',None,1); c.tube([(xd-.52,.10,.47),(xd-.58,.10,.72)],[.011,.013],'steel',8)
    # wheel
    wx=(sx+.10,-.36,belt-.085); A=np.linspace(0,2*math.pi,25)[:-1]; t=.42; c.tube([(wx[0]+.165*math.sin(a)*math.sin(t),wx[1]+.165*math.cos(a),wx[2]+.165*math.sin(a)*math.cos(t)) for a in A],.0145,'seat',8,True)
    for a in(-.15,math.pi+.15,-math.pi/2): c.tube([(wx[0]+.02,wx[1],wx[2]),(wx[0]+.155*math.sin(a)*math.sin(t),wx[1]+.155*math.cos(a),wx[2]+.155*math.sin(a)*math.cos(t))],[.016,.010],'trim',6)
    b((wx[0]+.01,wx[1],wx[2]),(.05,.07,.07),'trim',None,1); c.tube([(wx[0]+.02,wx[1],wx[2]),(xd-.02,wx[1],belt-.13)],.022,'trim',8)
    sh=top(sx-.50)-.36 # shoulder height follows the roof
    for y in(.36,-.36):
        xb=sx-.42; V=[]; Z=np.linspace(.34,sh+.17,9)
        for j,z in enumerate(Z):   # shell of a fixed-back bucket: hugging sides, shoulder wings, head part
            u=j/8; x=xb-.20*u-.02; hw=np.interp(u,[0,.25,.55,.70,.80,.90,1],[.205,.215,.225,.25,.17,.135,.10]); wg=np.interp(u,[0,.3,.55,.72,.85,1],[.13,.12,.09,.11,.09,.03])
            V+=[(x+wg,y-hw,z),(x+.03,y-hw*.86,z),(x,y-hw*.45,z),(x,y+hw*.45,z),(x+.03,y+hw*.86,z),(x+wg,y+hw,z),(x+wg-.01,y+hw+.018,z),(x-.03,y+hw*.8,z),(x-.045,y,z),(x-.03,y-hw*.8,z),(x+wg-.01,y-hw-.018,z)]
        recalc(mesh('bucket',V,[tuple(f) for f in grid_faces(9,11,True).tolist()]+[tuple(range(11)),tuple(range(88,99))],c.mt('seat'),50,R)); s((xb+.20,y,.40),(.46,.42,.13),'seat',.05); [s((xb+.22,y+e*.215,.45),(.44,.045,.13),'seat',.02) for e in(1,-1)]
        for e in(.075,-.075): c.tube([(sx-.80,y+e*.6,sh-.03),(xb-.135+.0,y+e,sh+.02),(xb-.05,y+e*1.05,sh-.12),(xb+.03,y+e*.5,.50)] if y>0 else [(sx-.80,y+e*.6,sh-.03),(xb-.10,y+e*1.2,sh+.055),(xb+.055,y+e*1.3,sh-.08),(xb+.12,y+e*.4,.55)],[.012]*4,'belt',4)
    # cage
    hx=sx-.80; hz=top(hx)-.075; r=.021; wz=lambda x: float(interp(d['wr'],np.array([x]))[0])-.05; ho=[(hx,-w+.02,.32),(hx,-w+.03,belt),(hx,-wz(hx),hz-.05),(hx,-wz(hx)+.07,hz),(hx,wz(hx)-.07,hz),(hx,wz(hx),hz-.05),(hx,w-.03,belt),(hx,w-.02,.32)]; c.tube(ho,r,'cage',10)
    for sg in(1,-1):
        c.tube([(hx,sg*(wz(hx)-.01),hz-.03),(sx-.35,sg*(wz(sx-.3)-.005),top(sx-.35)-.082),(Bx-.03,sg*(wz(Bx)-.0),top(Bx-.03)-.088),(.5*(Ax+Bx),sg*(wz(.5*(Ax+Bx))-.03),top(.5*(Ax+Bx))-.115),(Ax-.10,sg*(w-.02),belt-.06)],r,'cage',10)
        if hx-.10>Dx+.25: c.tube([(hx,sg*wz(hx)*.9,hz-.05),(max(Dx+.12,hx-.62),sg*.50,belt-.10)],r,'cage',10)
    c.tube([(hx,-w+.03,sh-.02),(hx,w-.03,sh-.02)],r,'cage',10); c.tube([(hx,-wz(hx)+.03,hz-.04),(hx,w-.04,.42)],r,'cage',10)
    # driver
    y=-.36; b((sx-.50,y,sh-.13),(.24,.37,.42),'suit',(0,-.18,0)); b((sx-.49,y,sh+.10),(.13,.13,.10),'suit'); hz_=min(sh+.215,top(sx-.46)-.175); b((sx-.455,y,hz_),(.275,.225,.255),'helm',(0,-.05,0)); b((sx-.395,y,hz_+.012),(.18,.185,.095),'glass',(0,-.05,0))
    for e in(1,-1): c.tube([(sx-.50,y+e*.185,sh+.0),(sx-.30,y+e*.235,sh-.19),(sx-.13,y+e*.20,wx[2]-.03),(wx[0]-.03,y+e*.155,wx[2]+.045)],[.060,.050,.042,.034],'suit',10); b((wx[0]-.005,y+e*.158,wx[2]+.05),(.075,.055,.095),'trim',None,1)
    for e in(1,-1): c.tube([(sx-.42,y+e*.09,.47),(sx-.02,y+e*.10,.60),(sx+.28,y+e*.09,.42)],[.085,.068,.05],'suit',10)
def bowed(F,xc,yc,front,n=13):
    """A line across a screen through the given corner, bowed the way the glass is: (x,y) from one side to the other."""
    A,B,C,D=F.cab; m=.5*(B+C); K=float(F.shift(np.array([xc]))[0])*.9 if F.mono else float(F.bf*form.sm(m,B+.10,xc)) if front else -float(F.bb*form.sm(m,C-.05,xc)); return [(xc+K*((yc/.62)**2.2-(abs(t)*yc/.62)**2.2),t*yc) for t in np.linspace(-1,1,n)]
def glazing(c,d,S,window,side):
    """Side windows, screens and pillars, each to its picked outline."""
    F=d['_F']; op=c.lite; belt=lambda x: float(interp(d['zs'],np.array([x]))[0])
    S['win']=[[(x,max(z,belt(x)+.010)) for x,z in P] for P in S['win']]   # the glass ends where the body folds out into the shoulder
    for fr in side:
        for P in S['win']: O=dense(soft(P,.022),.03); window(O,inset(O,.013),fr,.13)
        for P_ in ([S['pil']] if S['pil'] else [])+S.get('bars',[]): c.patch(rp(P_,.002),fr,'trim',.0052 if op else .0030,.02)
    def corner(q,front):   # lower and upper corner of a screen on the skin
        return q[0][:2],q[1][:2]
    (xa,ya),(xb,yb)=corner(S['ws'],1); O=dense(rp(bowed(F,xa,ya-.004,1)+bowed(F,xb,yb-.004,1)[::-1],[.030]+[.0001]*11+[.030,.040]+[.0001]*11+[.040],3),.05); window(O,inset(O,.024),F_top,.15)
    ap=bowed(F,xa+.004,ya+.012,1); c.patch(np.array(ap+[(x+.055+.02*(1-(y/ya)**2),y*1.01) for x,y in ap[::-1]]),F_top,'trim',.0060,.02)   # cowl
    if S.get('back'): O=dense(soft(S['back'],.04),.04); window(O,inset(O,.024),F_rear(),.15); return
    if S.get('glass'): H=S['glass']; O=dense(soft(H+[(x,-y) for x,y in H[-2:0:-1]],.03),.05)
    else: (xa,ya),(xb,yb)=corner(S['rg'],0); O=dense(rp(bowed(F,xa,ya-.004,0)+bowed(F,xb,yb-.004,0)[::-1],[.035]+[.0001]*11+[.035,.045]+[.0001]*11+[.045],3),.05)
    window(O,inset(O,.024),F_top,.15)
def dense_(P,st=.02):
    P=[np.array(p,float) for p in P]; return [a+(b-a)*k/n for a,b in zip(P[:-1],P[1:]) for n in[max(1,int(np.linalg.norm(b-a)/st))] for k in range(n)]+[P[-1]]
def shutlines(c,d,fc,tc,side):
    """Doors, bonnet, boot, bumper joints, handles and small parts on the flanks."""
    F=d['_F']; S=fc['S']; mir=lambda P,s: [(p[0],s*p[1],p[2]) for p in P]; across=lambda P: P+[(p[0],-p[1],p[2]) for p in P[-2::-1]]; R=c.root
    for k,fr in enumerate(side):
        sg=1 if k==0 else -1
        for P in S['doors']:
            e=float(interp(d['zs'],np.array([P[-1][0]]))[0]); P=list(P)
            while len(P)>3 and P[-1][1]>e-.004: q=P.pop()   # up to the belt, no further
            if P[-1][1]<e-.02 and 'q' in dir(): u=(e-.006-P[-1][1])/(q[1]-P[-1][1]); P.append((P[-1][0]+u*(q[0]-P[-1][0]),e-.006))
            c.line(P,fr,step=.010)
        for P in S['handles']:
            x0,x1=min(p[0] for p in P),max(p[0] for p in P); z0,z1=min(p[1] for p in P),max(p[1] for p in P); xm,zm=(x0+x1)/2,(z0+z1)/2
            if x1-x0<.12: c.patch(rp([(x0,z0),(x1,z0),(x1,z1),(x0,z1)],.018),fr,'dark',.0016); continue
            w=min(.105,(x1-x0)/2); c.patch(rp([(xm-w,zm-.030),(xm+w,zm-.030),(xm+w,zm+.022),(xm-w,zm+.022)],.022),fr,'dark',.0016); q=c.at(xm,zm+.002,fr); c.blob((q[0],q[1]+sg*.010,q[2]),(w*1.78,.020,.030),'paint')
        for key,m,o in(('marker','amber',.0030),('refl','taildim',.0030)):
            P=S.get(key)
            if P: xs_=sorted(p[0] for p in P); zs_=sorted(p[2] for p in P); x0,x1=(xs_[0]+xs_[1])/2,(xs_[2]+xs_[3])/2; z0,z1=(zs_[0]+zs_[1])/2,(zs_[2]+zs_[3])/2; c.patch(rp([(x0,z0),(x1,z0),(x1,z1),(x0,z1)],.022 if i==4 and key=='refl' else .016 if i==2 else .012),fr,m,o)
        if S.get('rail'): c.line(S['rail'],fr,.011,'dark')
        if S.get('duct'): c.pocket(soft(S['duct'],.02),fr,.05,'dark'); c.line(soft(S['duct'],.02),fr,.005,'dark',True,hole=True)
        for P in fc.get('duct',[]): c.pocket(soft(P,.02),fr,.05,'dark'); c.line(soft(P,.02),fr,.005,'dark',True,hole=True)
        if S.get('scoop'):   # a pressed bowl with the dark intake at its front
            o_,h_=S['scoop']; o_=soft(o_,.02); h_=soft(h_,.012); c.line(o_,fr,.0035,closed=True); c.pocket(h_,fr,.055,'dark'); c.line(h_,fr,.007,'paint',True,.0035)
        if S.get('fuel') and k==S.get('fuel_k',1):
            P=[(p[0],p[2]) for p in S['fuel']]
            if len(P)==4: c.line(soft(P,.035),fr,.0045,closed=True)
            else: x,z=P[0]; r=np.mean([math.hypot(a-x,b-z) for a,b in P[1:]]); c.line([(x+r*math.cos(t),z+r*math.sin(t)) for t in np.linspace(0,2*math.pi,40,endpoint=False)],fr,.0045,closed=True)
    # bonnet: rear edge under the screen, two sides, front edge
    H=[(p[0],p[1]) for p in fc['hood']]; c.line(bowed(F,H[0][0],H[0][1],1),F_top,.006)
    for sg in(1,-1): c.line([(x,sg*y) for x,y in H],F_top)
    c.line3(across(fc['hc']))
    if fc.get('round_seam'): c.seam3([(p[0],p[2]) for p in fc['seam']],1)
    if tc.get('round_seam'): c.seam3([(p[0],p[2]) for p in tc['seam']],-1)
    for sg in(1,-1):
        if not fc.get('round_seam'): c.line3(mir([p for p in dense_(fc['seam']) if d['_F'].ar[0].out(p[0],p[2])>.006],sg))
        if i==0: tc=dict(tc,seam=[(-2.030,.727,.716),(-2.050,.738,.640),(-2.056,.742,.533)])   # down the corner to the crease
        if not tc.get('round_seam'): c.line3(mir([p for p in dense_(tc['seam']) if d['_F'].ar[1].out(p[0],p[2])>.018],sg),.0036 if i in(0,4) else .0050)
        c.line3(mir(tc['trunk'],sg))
        if tc.get('panel_gap'): c.line3(mir(tc['panel_gap']+tc['panel_gap'][:2],sg))
    if not tc.get('band'): c.line3(across(tc['tbot']))
def build(i,steer=0.,lite=False,fine=False):   # fine: an ordinary car seen close, closed windows but proper lamps
    d=dict(CARS[i]); FX,RX=d['ax'][:2]; st=d.get('stock',False); c=Car(d); c.lite=lite or st; R=c.root; V,F=shell(d); c.sk=Skin(V,F,d.get('_F')); sk=c.sk; body=recalc(mesh('body',V,F,c.mt('paint'),40,R)); c.body=body; x1=max(k[0] for k in d['zt']); x0=min(k[0] for k in d['zt'])
    ip=lambda k,x: float(interp(d[k],np.array([x]))[0]); side=[F_side(1),F_side(-1)]
    ar=arches.pair(d.get('form',{}).get('arch_k',3),(FX,RX)); tk=[min(sk.hit(*side[0](*o.pt(a,.012)))[0][1] for a in(-.55,0.,.55))-.010 for o in ar]; d['ax']=(FX,RX,*tk); print('TRACK',i,'%.3f %.3f'%tuple(tk))
    nx=lambda z,y=0: float(sk.hit((4.,y,z),(-1,0,0))[0][0]); tx=lambda z,y=0: float(sk.hit((-4.,y,z),(1,0,0))[0][0])
    if d['two']: body.data.materials.append(c.mt('lower'))
    if 1: L,W,H,B=REAL[i]; P_=V; got=(np.ptp(P_[:,0]),np.ptp(P_[:,1]),P_[:,2].max(),FX-RX); print('DIM',i,'length %.2f/%.2f width %.2f/%.2f height %.2f/%.2f wheelbase %.2f/%.2f'%sum(zip(got,(L,W,H,B)),()))
    # ---- wheel arches: the car's own outline, a flat pressed edge folded inwards, dark liner behind
    for o in ar:
        a0,a1=o.span(d['zb0']-.10); fl=d.get('flare'); A=np.linspace(a0,a1,96); ex,ez=o.pt(A); cx=o.cx; lz=d['zb0']-.25; ring=[(ex[0],lz)]+list(zip(ex,ez))+[(ex[-1],lz)]; nr_=len(ring)
        for sg in(1,-1):
            ya,yb_=(.46,1.3) if sg>0 else (-1.3,-.46); V_=[(x,y,z) for y in(ya,yb_) for x,z in ring]; f_=[(k,(k+1)%nr_,(k+1)%nr_+nr_,k+nr_) for k in range(nr_)]+[tuple(range(nr_)),tuple(range(nr_,2*nr_))]
            c.cut(recalc(mesh('arch',V_,f_,c.mt('dark'),40,R))); rows=[]; fr=side[sg<0]
            B_=[a for a in np.linspace(a0,a1,110) if min(o.pt(a,.004)[1],o.pt(a,.040 if fl else .016)[1])>(float(d['_F'].zb(o.pt(a,.03)[0])) if '_F' in d else d['zb0'])+(.028 if fl else .012)]; w_=.040 if fl else .0155; h_=.0085 if fl else .0016
            for a in B_:
                p=sk.hit(*fr(*o.pt(a,w_)))[0]; e_=sk.hit(*fr(*o.pt(a,.003)))[0][1]; mid=sk.hit(*fr(*o.pt(a,w_*.55)))[0][1]
                row=[(p[0],p[1]-sg*.0006,p[2])]
                for e,y in((w_-.0014,p[1]+sg*h_*.55),(w_-.0036,p[1]+sg*h_),(w_*.55,mid+sg*h_*1.05),(.0030,e_+sg*h_),(-.0002,e_+sg*(h_-.0012)),(-.0024,e_+sg*(h_-.0048)),(-.0026,e_-sg*.022)): u,v=o.pt(a,e); row.append((u,y,v))
                rows.append(row)
            recalc(mesh('lip',np.array(rows).reshape(-1,3),grid_faces(len(rows),8),c.mt('lower' if d['two'] else 'paint'),50,R))
    # ---- glass: dark surround first, then the pane on top
    zt=lambda x: float(topline(d,np.array([float(x)]))[0][0]); zs=lambda x: ip('zs',x); lite=lite or st; op=lite; low=lite and not fine; wr=lambda x: ip('wr',x); w=d['win']; (f0,f1),(r0,r1)=w['front'],w['rear']
    hood=[k for k in d['zt'] if .55<k[0]<.90]; cowl=d.get('cowl') or max(k[0] for k in hood)
    def side_poly(g):
        lo=lambda x: zs(x)+.028+g; X=np.linspace(f0-g*2.2,r1+g*2.4,12); top=lambda x: zs(x)+(zt(x)-.034-zs(x))*.86-g*.9
        P=[(x,lo(x)) for x in X]; T=np.linspace(r0+g*1.1,f1-g*1.5,12); return rp(P+[(x,top(x)) for x in T],[.03]+[0.0001]*10+[.03]+[.05]+[0.0001]*10+[.05],3)
    def window(o,inn,fr,dep=.10):
        """A real opening: hole into the cabin, rubber seal around it, printed black edge and the pane itself."""
        if op: c.patch(o,fr,'trim',.0022); c.patch(inn,fr,'glass',.0040); return
        c.pocket(o,fr,dep,'cabin'); c.rim(o,inn,fr,'trim',.0022,-.0010); c.patch(inn,fr,'glass',-.0012,pane=True)
    if '_F' in d: glazing(c,d,(FACE[i] if i<6 else ROADF[i-6])['S'],window,side)
    for fr in ([] if '_F' in d else side):
        window(side_poly(0),side_poly(.014),fr,.13)
        if w['div']:
            a,b=w['div']; c.line([(a,zs(a)+.03),(b,zs(b)+(zt(b)-.034-zs(b))*.86)],fr,.05 if d['doors']==4 else .035,'trim',off=.0052)
        if d['doors']==4: xq=RX+.26; c.line([(xq,zs(xq)+.03),(xq,zs(xq)+(zt(xq)-.034-zs(xq))*.84)],fr,.016,'trim',off=.0052)
    def screen(xa,xb,g,k=0):
        n=9; Y=np.linspace(-1,1,n); wa=wr(xa)-.030-g; wb=wr(xb)-.018-g; s=np.sign(xb-xa); xa+=s*g*1.4; xb-=s*g*1.4; ba,bb=bowat(d,xa),bowat(d,xb); return rp([(xa+ba*(1-t*t),t*wa) for t in Y]+[(xb+bb*(1-t*t),t*wb) for t in Y[::-1]],[.04]+[.0001]*7+[.04,.05]+[.0001]*7+[.05],3)
    qc=d['cab']; Ax,Bx,Cx,Dx=[qc[k][0] for k in 'ABCD']; cowl=Ax-.02; xf=Bx+.02; xr=Cx-.02; None if '_F' in d else window(screen(Ax-.055,xf+.035,0),screen(Ax-.055,xf+.035,.024),F_top,.15)
    rb=Dx+.045 if i<7 else None
    if rb and i!=7 and '_F' not in d: window(screen(rb,xr-.02,0),screen(rb,xr-.02,.024),F_top,.15)
    if not lite: cabin(c,d)
    elif i>=7 and '_F' not in d:
        a,b=(1.10,1.385) if i==7 else (1.12,1.70)
        for g,m,o in((0,'trim',.0022),(.018,'glass',.004)): c.patch(rp([(-.66+g,a+g),(.66-g,a+g),(.58-g,b-g),(-.58+g,b-g)],.05),F_rear(.35 if i==7 else 0),m,o)
    # ---- panel gaps
    for L_ in ((FACE[i] if i<6 else ROADF[i-6]).get('lamp'),(REARS[i] if i<6 else ROADT[i-6]).get('lamp')):
        for sg in(1,-1):
            if L_: _,Q_,to_=F_at(c,[(a,sg*b,z) for a,b,z in L_]); c.lamps.append((to_,np.array(Q_),np.mean([(a,sg*b,z) for a,b,z in L_],0)))
    if i<6 and FACE[i].get('pod'):
        for sg in(1,-1): xa,xb,yc,wd,h,r0,r1,_=FACE[i]['pod']; O_=lid_of(xa,xb,yc,wd,r0,r1,sg); c.lamps.append((lambda p:(p[0],p[1]),O_,np.array([(xa+xb)/2,sg*yc,.75])))
    fc=FACE[i] if i<6 else ROADF[i-6]; tc=REARS[i] if i<6 else ROADT[i-6]; dr=(FX-.49,d['dend'] if d['doors']==2 else w['div'][0]+.02)
    if '_F' in d: shutlines(c,d,fc,tc,side)
    for fr in ([] if '_F' in d else side):
        top=lambda x: zs(x)+.012; bot=.235
        def door(a,b,rk=.03): return [(a-.03,top(a-.03)),(a,.60),(a,.34),(a-.03,bot)]+[(b+.05,bot),(b+.01,.30),(b,.45),(b-rk,.70),(b-rk,top(b-rk))]
        c.line(door(*dr),fr)
        if d['doors']==4: c.line([(dr[1]-.02,bot),(RX+.46,bot),(RX+.42,.30),(RX+.41,.42),(RX+.29,.68),(RX+.22,top(RX+.22))],fr)
        c.line([(x,zs(x)+.012) for x in np.linspace(dr[0]-.03,min(dr[1],RX+.30),10)],fr,.010,'trim')
        fc=FACE[i] if i<6 else ROADF[i-6]; tc=REARS[i] if i<6 else ROADT[i-6]; (None if i in(1,3,5) or st else c.line(fc['seam'],fr))   # bumper joints
        c.line(rp([(RX-.06,.815),(RX-.06,.725),(RX-.18,.725),(RX-.18,.815)],.025),fr,.005,closed=True) if fr is side[1] else None
        for hx in ([dr[1]+.16] if d['doors']==2 else [dr[1]+.15,RX+.45]):
            q=c.at(hx,zs(hx)-.075,fr); sg=np.sign(q[1]); c.patch(rp([(hx-.085,zs(hx)-.10),(hx+.085,zs(hx)-.10),(hx+.085,zs(hx)-.05),(hx-.085,zs(hx)-.05)],.024),fr,'dark',.0016); c.blob((q[0],q[1]+sg*.010,q[2]),(.155,.020,.026),'paint')
        c.patch(rp([(FX-.44,.60),(FX-.38,.60),(FX-.38,.625),(FX-.44,.625)],.012),fr,'amber',.003)
    old='_F' not in d; hw=lambda x: wr(x)+.055; hl=[] if not old else [(cowl+.05,hw(cowl)),(.5*(cowl+.05)+.5*hl0[0],.5*hw(cowl)+.5*hl0[1])] if (hl0:=fc['hl'][0]) else []; hp=hl+fc.get('hl',[])
    if not old: pass
    elif fc.get('hc'):
        for sg in(1,-1): c.line([(x,sg*y) for x,y in hp],F_top)
        c.line3(fc['hc']+[(x,-y,z) for x,y,z in fc['hc'][-2::-1]])
    else: c.line([(x,y) for x,y in hp]+[(x,-y) for x,y in hp[-2::-1]],F_top)
    if old: c.seam3(tc['seam'],-1); c.seam3(fc['seam'],1); c.line([(cowl+.05,-hw(cowl)),(cowl+.075,0),(cowl+.05,hw(cowl))],F_top,.012)
    tl=(rb or 0)-.04; te=x0+.13
    if old and i<7 and tl-te>.2: c.line([(te,-.60),(tl,-.625),(tl-.03,0),(tl,.625),(te,.60)],F_top); c.line([(te,.60),(te-.012,0),(te,-.60)],F_top)
    # hood pressed ridges and vents
    for sg in(1,-1):
        if d['vents']=='pair': c.pocket(rp([(1.12,sg*.20),(1.12,sg*.42),(1.27,sg*.39),(1.27,sg*.20)],.02),F_top,.035); [c.solid(c.at(1.155+.040*k,sg*.298,F_top,.016),(.006,.150,.024),'trim',.002,(0,-.7,0),1) for k in range(3)]
        if d['vents']=='louvre':
            for k in range(5): q=c.at(1.02+.07*k,sg*.32,F_top,-.003); c.blob(q,(.055,.24,.012),'paint',(0,.16,0))
    if d['vents']=='centre': c.pocket(rp([(1.10,-.26),(1.10,.26),(1.34,.18),(1.34,-.18)],.03),F_top,.04); [c.solid(c.at(1.14+.05*k,0,F_top,-.001),(.008,.42-.05*k,.035),'trim',.002,(0,-.7,0),1) for k in range(4)]
    if old or i in(1,3,6):
        for sg in(1,-1): c.line([(x,sg*(wr(x)-.052)) for x in np.linspace(Cx+.02,Bx-.03,8)],F_top,.011,'trim',off=.0016)
    Yq=np.linspace(-1,1,13); None if not old else c.patch(np.array([(Ax-.050+bowat(d,Ax-.050)*(1-t*t),t*(wr(Ax)-.04)) for t in Yq]+[(Ax+.030+bowat(d,Ax+.03)*(1-t*t),t*(wr(Ax)-.02)) for t in Yq[::-1]]),F_top,'trim',.0105,.012)
    # wipers, mirrors, antenna, fuel cap
    for y,l in((.16,.46),(-.34,.46)): p=c.at(cowl-.045,y-.24,F_top,-.012); q=c.at(cowl-.085,y+l-.24,F_top,-.010); c.tube([p,(p+q)/2+np.array([0,0,.012]),q],.006,'trim',6)
    for sg in(1,-1):
        f0=w['front'][0] if old else max(p_[0] for p_ in (FACE[i] if i<6 else ROADF[i-6])['S']['win'][0])-.165; z=zs(f0)+(.085 if old else .050); y=ip('ws',f0)-.045 if i<7 else abs(sk.hit(*side[0](f0,z-.045))[0][1])-.030; yc=sg*(y+.150); SE=lambda a: np.sign(a)*np.abs(a)**.62; Vv=[]; A=np.linspace(0,2*math.pi,24,endpoint=False)
        for xo,hy,hz,dy in((.118,.018,.012,-.012),(.110,.050,.030,-.010),(.088,.078,.044,-.006),(.050,.094,.053,-.002),(.0,.101,.058,0),(-.034,.102,.058,0),(-.044,.098,.055,0),(-.040,.090,.048,0)): Vv+=[(f0+.01+xo-.022*float(SE(math.cos(a))),yc+sg*dy+hy*float(SE(math.cos(a))),z+.012+hz*float(SE(math.sin(a)))-.006*xo/.1) for a in A]
        recalc(mesh('mirror',Vv,[tuple(f) for f in grid_faces(8,24,True).tolist()]+[tuple(range(24)),tuple(range(168,192))],c.mt('trim' if i==1 else 'paint'),50,R))
        o=lathe('mirrorglass',[(0,0),(.9,0),(1.,.02)],c.mt('steel'),24,R); o.scale=(.084,.004,.044); o.location=(f0-.026,yc,z+.012); o.rotation_euler=(0,0,math.pi/2-sg*.10)
        c.tube([(f0+.055,sg*(y-.045),z-.052),(f0+.045,sg*(y+.012),z-.036),(f0+.035,sg*(y+.070),z-.020)],[.026,.021,.018],'trim',10)
    c.tube([(xr+.10,.18,zt(xr+.1)-.005),(xr-.05,.18,zt(xr)+.20)],[.004,.0018],'trim',6)
    # ---- nose
    fr=F_front(); M=fc['mouth']; op=lite
    sh_=(lambda I,k: soft(I,.026 if k==0 else .010)) if not old else (lambda I,k: rp(I,.03 if k==0 else .012)); lows=d['form']['ends_low'] if not old else None
    for k_,I in enumerate(M): c.pocket(sh_(I,k_),fr,.16 if k_==0 else .06); c.line(sh_(I,k_),fr,.006,'trim',True,.0012)
    for q_ in(fc,tc):
        if q_.get('frame'): c.line(soft(q_['frame'],.018),F_front() if q_ is fc else F_rear(),.004,'dark',True)
    if fc.get('mesh'):
        z0,z1,gw=fc['mesh']
        for z in np.linspace(z0,z1,8)[1:-1]: c.tube([c.at(y,z,fr,.020) for y in np.linspace(-gw,gw,17)],.0020,'trim',4)
        for y in np.linspace(-gw+.02,gw-.02,25): c.tube([c.at(y,z,fr,.021) for z in(z0+.004,z1-.004)],.0018,'trim',4)
    for P3 in fc.get('strips',[]):   # dark panels under the lids
        for sg in(1,-1): fh,Q,_=F_at(c,[(a,sg*b,z) for a,b,z in P3]); c.patch(rp(Q,.004),fh,'trim',.0020,.012)
    I=M[0]; iw=max(abs(p[0]) for p in I)-.05; zlo,zhi=min(p[1] for p in I)+.02,max(p[1] for p in I)-.02; Yc=np.linspace(-iw,iw,17); cx_=lambda y,o: min(nx((zlo+zhi)/2,y),nx(zlo,y),nx(zhi,y))-.075+o
    recalc(mesh('cooler',[(cx_(y,o),y,z) for y in Yc for o,z in((-.05,zlo),(0,zlo),(0,zhi),(-.05,zhi))],[tuple(f) for f in grid_faces(17,4,True).tolist()]+[(0,1,2,3),(67,66,65,64)],c.mt('trim' if st else 'steel'),30,R))
    for z in np.linspace(zlo+.012,zhi-.012,9): recalc(mesh('core',[(cx_(y,o),y,z+q) for y in Yc for o,q in((-.004,-.0025),(.006,-.0025),(.006,.0025),(-.004,.0025))],[tuple(f) for f in grid_faces(17,4,True).tolist()],c.mt('trim'),30,R))
    for z0,z1,gw,nb in ([fc['slats']] if isinstance(fc.get('slats'),tuple) else fc.get('slats') or []):
        for z in np.linspace(z0,z1,nb+2)[1:-1]: c.tube([c.at(y,z,fr,.012) for y in np.linspace(-gw+.004,gw-.004,13)],fc.get('slat_r',.0055),'trim' if i==1 else 'paint',8)
    for sg in(1,-1):
        S=lambda P: [(sg*a,b) for a,b in P]
        for q_ in (fc.get('side') or []) if not old else ([fc['side']] if fc.get('side') else []): q_=soft(S(q_),.014) if not old else rp(S(q_),.022); c.pocket(q_,fr,.07); c.line(q_,fr,.006,'trim',True,.0012)
        for q_,m_ in [b_[:2] for b_ in fc.get('blinks',[]) if len(b_)>2]:
            q_=dense(soft(S(q_),.012),.010); B_=np.array([sk.hit(*fr(*p))[0] for p in q_])
            o_=c.patch(q_,fr,m_,.0,.012); V_,N_=d['_F'].plain([v.co for v in o_.data.vertices]); o_.data.vertices.foreach_set('co',(V_+N_*.0010).ravel()); o_.data.update(); o_.data.normals_split_custom_set_from_vertices(N_.tolist()); A_,AN=d['_F'].plain(B_); B_=np.minimum(B_,A_)-np.array([.010,0,0]); A_=A_+AN*.0010; n=len(q_)
            recalc(mesh('lampside',np.concatenate([A_,B_]),[(k,(k+1)%n,n+(k+1)%n,n+k) for k in range(n)],c.mt('steel'),50,R)); c.tube(A_+AN*.0006,.0020,'trim',6,True)
        for q_,m_ in [b_ for b_ in fc.get('blinks',[]) if len(b_)==2]: q_=soft(S(q_),.012); c.pocket(q_,fr,.016); c.line(q_,fr,.004,'dark',True); c.patch(inset(q_,.002),fr,m_,-.004)
        if fc.get('fog') and i>=7:
            y_,z_,r_=fc['fog']; q=c.at(sg*y_,z_,fr,.012); n_=sk.nrms([q])[0][0]; ya_=math.atan2(n_[1],n_[0]); ya_=max(-.45,min(.45,ya_)); fh=lambda u,v,s_=ya_,o_=q: ((o_[0]+2*math.cos(s_)-u*math.sin(s_),o_[1]+2*math.sin(s_)+u*math.cos(s_),v),(-math.cos(s_),-math.sin(s_),0)); C_=[((r_+.012)*math.cos(a_),z_+(r_+.012)*math.sin(a_)) for a_ in np.linspace(0,2*math.pi,32,endpoint=False)]; c.pocket(C_,fh,.040,'dark')
            for o_ in(lathe('fogr',[(r_,-.02),(r_+.001,.006),(r_+.007,.008),(r_+.010,-.004)],c.mt('steel'),32,R),lathe('fogl',[(r_,.003),(r_*.6,.008),(0,.010)],c.mt('lens'),32,R,smooth=60)): o_.location=q; o_.rotation_euler=(0,0,ya_+math.pi/2)
        elif fc.get('fog'): y_,z_,r_=fc['fog']; c.pocket([(sg*y_+(r_+.003)*math.cos(a_),z_+(r_+.003)*math.sin(a_)) for a_ in np.linspace(0,2*math.pi,28,endpoint=False)],fr,.075,'paint') if i==3 else None; q=c.at(sg*y_,z_,fr,.028 if i!=3 else .046); r_=r_ if i!=3 else r_-.006; c.ring(q,r_,.010 if i!=3 else .006,'steel',sg=1); c.dome(q,r_*.88,'lens',1)
        if fc.get('blink'): c.pocket(rp(S(fc['blink']),.008),fr,.014); c.patch(rp(S(fc['blink']),.008),fr,'amber',-.006)
    # splitter follows the nose in plan
    Y=np.linspace(-.735,.735,25); e=np.array([nx(.24 if old else lows[0]+.055,y)+(.012 if st else fc['lip'] if i else -.030)-.03*abs(y/.8)**6 for y in Y]); zs_=.150; low_=(lambda x,y: float(d['_F'].low(np.array([x]),np.array([abs(y)]))[0])) if not old else None; Zs=[zs_ if old else low_(x,y)+.004 for x,y in zip(e,Y)]; top=[(x,y,z) for x,y,z in zip(e,Y,Zs)]; n=len(Y); Vv=top+[(FX+.27,y,z) for y,z in zip(Y,Zs)]+[(x-.004,y,z-.016) for x,y,z in zip(e,Y,Zs)]+[(FX+.27,y,z-.016) for y,z in zip(Y,Zs)]; f=[]
    for j in range(n-1): f+=[(j,j+1,n+j+1,n+j),(2*n+j,3*n+j,3*n+j+1,2*n+j+1),(j,2*n+j,2*n+j+1,j+1)]
    if not st and i!=3: recalc(mesh('split',Vv,f,c.mt('trim'),30,R))
    def sweep(prof,m,rear=False,y0=0.,taper=.10,kick=0.,line=False):
        """A strip laid round the end of the car from one wheel opening to the other (or from y0 outwards), given as distances off the skin and heights."""
        s_=-1 if rear else 1; o=ar[1 if rear else 0]; xm=o.cx+s_*(o.reach(s_,.12,.30)+.008); x0_=o.cx+s_*.10; lo=(lows[1 if rear else 0] if not line else max(k[1] for k in d['form'].get('lip',[(0,lows[0])])))+.036; parts=[(1,)] if not y0 else [(1,),(-1,)]
        def at_(a,z): v=(s_*math.cos(a),math.sin(a),0); return sk.hit((x0_+4*v[0],4*v[1],max(z,lo)),(-v[0],-v[1],0))[0]
        A=np.linspace(-1.75,1.75,240); P=np.array([at_(a,lo+.02) for a in A]); ok=s_*P[:,0]>s_*xm
        for sd in ((1,-1) if y0 else (0,)):
            q=ok if not sd else ok&(sd*P[:,1]>y0); a_=A[q]; L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P[q],axis=0),axis=1))]); n_=33 if sd else 65; a_=np.interp(np.linspace(0,L[-1],n_),L,a_); rows=[]
            for j,a in enumerate(a_):
                u=min(j,n_-1-j)/(n_-1)*L[-1]; e=float(sm(0,taper,u)) if taper else 1.; k_=1+kick*float(sm(.34,0,u)); row=[]
                if line:   # heights counted from the lower line of the car; the shape may change on its way round
                    p0=at_(a,lo); zl_=low_(p0[0],p0[1]); u_=abs(p0[1])+d['_F'].xn-p0[0]; prof_=[(o_,zl_+z_) for o_,z_ in (prof(u_) if callable(prof) else prof)]
                else: prof_=prof
                ps_=[at_(a,z) for off,z in prof_]; Ns_=sk.nrms(ps_)[0]
                for (off,z),p,N_ in zip(prof_,ps_,Ns_): w=np.array([N_[0],N_[1],0]); w/=np.linalg.norm(w)+1e-9; row.append((p[0]+w[0]*off*(e if off>0 else 1)*k_,p[1]+w[1]*off*(e if off>0 else 1)*k_,z if not callable(prof) else zl_+(z-zl_)*(.85+.15*float(sm(-.01,.05,u)))))
                rows.append(row)
            k_=len(rows[0]); recalc(mesh('lipsweep',np.array(rows).reshape(-1,3),[tuple(f) for f in grid_faces(n_,k_,True).tolist()]+[tuple(range(k_)),tuple(range((n_-1)*k_,n_*k_))],c.mt(m),45,R))
    if not old and i<6 and not lite:
        o_,h_,m_=((.014,.050,'paint'),(.022,.040,'trim'),(.012,.050,'trim'),(.004,.030,'paint'),(.034,.040,'paint'),(.026,.040,'carbon'))[i]
        if i==4:   # the RX-7-type's lip is a part of its own: thin in the middle, rising into upright ends that stand away from the bumper
            def wing(u): k=float(sm(.50,1.15,u)); h=(.040+.072*k)*(1-.50*float(sm(1.14,1.40,u))); o=.030+.016*k; g=lambda p,q: (o*(p[0]+(q[0]-p[0])*k),h*(p[1]+(q[1]-p[1])*k)); return [(-.012,h*(.80+.08*k)),g((.35,.84),(.22,.95)),g((.80,.90),(.48,1.)),g((.96,1.),(.74,.965)),g((1.04,.97),(.94,.86)),g((1.02,.70),(1.03,.66)),(o*.98,h*.35),(o*.92,.006),(o*.80,-.004),(-.05,-.006),(-.05,h*.4)]   # a thin blade in the middle, a rounded roll at the wheels
            sweep(wing,m_,taper=.045,line=True)
        elif i==2: sweep([(-.004,.056),(.004,.054),(.009,.048),(.010,.030),(.010,.004),(.004,-.003),(-.05,-.004),(-.05,.03)],m_,taper=.02,line=True)
        elif i==3: sweep([(-.006,.040),(.002,.034),(.007,.026),(.009,.015),(.007,.003),(.001,-.002),(-.05,-.003),(-.05,.030)],m_,taper=.04,line=True)   # a clean edge along the bottom
        else: sweep([(-.004,h_+.004),(o_*.30,h_),(o_*.80,h_*.72),(o_,h_*.30),(o_*.98,.006),(o_*.85,-.006),(-.05,-.008),(-.05,h_*.5)],m_,taper=.10,line=True)
        if i==5: zl=lows[1]; sweep([(-.004,.420),(.004,.416),(.013,.404),(.014,.30),(.013,zl+.004),(.004,zl-.006),(-.04,zl-.006),(-.04,.36)],'paint',True,.545,.02)
    # ---- headlamps: housings let into the corner of the wing, bowls and bulbs inside, a clear cover that carries the body's own curve
    for sg in(1,-1):
        T3=lambda P: [(a[0],sg*a[1])+tuple(a[2:]) for a in P]
        def housing(P3,rad,depth,floor):
            fh,Q,to=F_at(c,T3(P3)); Q=rp(Q,rad); c.pocket(Q,fh,depth,floor); c.line(Q,fh,.007,'dark',True,.0010); return fh,Q,to
        if fc.get('lamp') and not low: c.unit(T3(fc['lamp']),fc.get('round',.018),fc['bulbs'],{'steel':'bowl'}.get(fc['floor'],fc['floor']),sg,amber=T3(fc['amber']) if fc.get('amber') else None,strip=T3(fc['strip']) if fc.get('strip') else None)
        elif fc.get('lamp'):
            fh,Q,to=housing(fc['lamp'],fc.get('round',.018),.075,{'free':'lower'}.get(fc['floor'],fc['floor']))
            for p in fc['bulbs']:
                q=p[3]; u,v=to((p[0],sg*p[1],p[2])); o=c.at(u,v,fh,.048); w=lathe('bowl',[(q*.30,-.030),(q*.62,-.020),(q*.95,-.002),(q*1.10,.016),(q*1.16,.018),(q*1.20,.014),(q*1.20,-.006)],c.mt('bowl'),28,R,smooth=60); w.location=o; w.rotation_euler=(0,0,-math.pi/2+sg*.10); c.dome(o-np.array([.014,0,0]),q*.62,'head',1,.75,20)
            if fc.get('strip'): c.tube([c.at(*to(p),fh,.012) for p in dense(T3(fc['strip']),.03,False)],.0055,'head',6)
            if fc.get('amber'): fa,A_,_=F_at(c,T3(fc['amber'])); c.patch(rp(A_,.012),fa,'amber',-.010)
            c.patch(Q,fh,'clear' if not low else 'lens',-.0004 if not low else -.004,pane=not low)
            if low:
                for p in fc['bulbs']: q=p[3]*1.05; u,v=to((p[0],sg*p[1],p[2])); c.ring(c.at(u,v,fh,-.004),q,.007,'steel',sg=1,depth=.008,n=20); c.dome(c.at(u,v,fh,.002),q*.86,'head',1,.35,16)
                if fc.get('amber'): fa,A_,_=F_at(c,T3(fc['amber'])); c.patch(rp(A_,.012),fa,'amber',.0065)
        if fc.get('marker') and fc.get('mbulbs') and not low: c.unit(T3(fc['marker']),.026 if i==4 else .016,fc['mbulbs'],'lower' if i==4 else 'bowl',sg,.030,amber=T3(fc['mamber']) if fc.get('mamber') else None)
        elif fc.get('marker'): fh,Q,to=housing(fc['marker'],.012,.022,'dark'); c.patch(Q,fh,'glass' if i==1 else 'amber',-.004)   # the AE86-type's corner lens is smoked
        if fc.get('pod'):
            xa,xb,yc,wd,h,r0,r1,wall=fc['pod']
            if op: O_=lid_of(xa,xb,yc,wd,r0,r1,sg); c.line(O_,F_top,.007,'dark',True)
            else: c.popup(xa,xb,yc,wd,h,r0,r1,wall,sg)
    # ---- tail
    fr=F_rear(); zb_=tc['seam'][0][1]
    zp=tc['plate']
    if tc.get('panel'): c.patch(rp(tc['panel'],.010),fr,'trim',.0022,.016,holes=[dense(rp([(-.186,zp-.095),(.186,zp-.095),(.186,zp+.095),(-.186,zp+.095)],.012),.02)])
    for P in tc.get('blacks',[]):
        for sg in(1,-1): c.patch(rp([(sg*a,b) for a,b in P],.004),fr,'trim',.0020,.014)
    if tc.get('band'): z0,z1,yb=tc['band']; B_=[(-yb,z0),(yb,z0),(yb,z1),(-yb,z1)]; c.pocket(rp(B_,.002),fr,.02,'dark'); c.patch(rp(B_,.002),fr,'lower',-.002); c.tube([c.at(y,z1-.022,fr,.003) for y in np.linspace(-yb,yb,15)],.0035,'tail',6)
    TC=tc
    for sg in(1,-1):
        T3=lambda P: [(a[0],sg*a[1])+tuple(a[2:]) for a in P]
        for tc in ([TC]+TC.get('more',[]) if TC.get('lamp') else []):
            fh,Q,to=F_at(c,T3(tc['lamp'])); Q=dense(rp(Q,tc.get('round',.016)),.012); c.pocket(Q,fh,.055,'dark'); c.line(Q,fh,.0040,'trim' if tc.get('band') else 'dark',True,hole=True); c.rim(inset(Q,.0025),inset(Q,.0085),fh,'trim',-.0015,-.0085)
            for k_,o_ in(('red','tail'),('amber','amber'),('clear','lens')):
                for P3 in tc.get(k_,[]):
                    fp,A_,_=F_at(c,T3(P3)); m_=np.mean(A_,0); A_=m_+(np.array(A_)-m_)*(1.05 if i>6 else 1.); A_=rp(A_,.010); c.patch(A_,fp,'taildim' if k_=='red' else o_,-.0120)
                    if k_=='red':   # lit core inside the lens, a little smaller than it
                        A2=np.array(A_); m_=A2.mean(0); c.patch(m_+(A2-m_)*np.array([.86,.62]),fp,'tail',-.0100)
            for p in tc.get('rounds',[]):
                u,v=to((p[0],sg*p[1],p[2])); q=c.at(u,v,fh,.018); n_=np.array(fh(0,0)[1]); yaw=math.atan2(n_[1],n_[0]); m_={'tail':'tail','amber':'amber','lens':'lens'}[p[4]]
                a_=lathe('rl',[(p[3],-.012),(p[3],.004),(p[3]*.93,.008),(p[3]*.86,.003)],c.mt('bowl'),36,R); b_=lathe('rd',[(p[3]*.86,.003),(p[3]*.6,.008),(p[3]*.3,.010),(0,.0105)],c.mt(m_ if m_!='tail' else 'taildim'),36,R,smooth=70)
                for o_ in(a_,b_): o_.location=q; o_.rotation_euler=(0,0,yaw+math.pi/2)
                if m_=='tail': q2=c.ring(q-n_*.003,p[3]*.62,.014,'tail',depth=.006); q2.rotation_euler=(0,0,yaw+math.pi/2)
            if not low: c.patch(inset(Q,.0022),fh,'clear',-.0010,.03,pane=True)
        tc=TC
        for x_,y_,z_,r_ in tc.get('circ',[]):
            C_=[(sg*y_+r_*math.cos(a),z_+r_*math.sin(a)) for a in np.linspace(0,2*math.pi,48,endpoint=False)]; c.pocket(C_,fr,.050,'dark'); q=c.at(sg*y_,z_,fr,.030)
            for prof,m_ in(([(r_*.99,-.02),(r_*.99,.022),(r_*.95,.026),(r_*.91,.020),(r_*.90,.010)],'trim'),([(r_*.90,.010),(r_*.80,.016),(r_*.66,.019)],'taildim'),([(r_*.66,.019),(r_*.60,.0225),(r_*.50,.0235),(r_*.44,.021)],'tail'),([(r_*.44,.021),(r_*.40,.016),(r_*.20,.020),(0,.021)],'taildim')): o_=lathe('rnd',prof,c.mt(m_),48,R,smooth=60); o_.location=q; o_.rotation_euler=(0,0,math.pi/2)
    # plate, bumper seam, reflectors, diffuser with fins, exhausts
    tc=REARS[i] if i<6 else ROADT[i-6]; zp=tc['plate'] if i!=4 or old else .431; old_=old   # middle of the RX-type's bay
    th=0.
    if old_: c.pocket(rp([(-.205,zp-.066),(.205,zp-.066),(.205,zp+.066),(-.205,zp+.066)],.014),fr,.03,'lower'); q=c.at(0,zp,fr,.022); c.solid(q,(.008,.36,.105),'plate',.006)
    else:   # the bay the plate sits in, pressed into the bumper or the boot
        bay={0:([(-.180,.405),(.180,.405),(.205,.590),(-.205,.590)],.026,'paint'),2:([(-.352,.478),(.352,.478),(.385,.535),(.385,.688),(-.385,.688),(-.385,.535)],.024,'paint'),4:([(-.200,.338),(.200,.338),(.190,.524),(-.190,.524)],.026,'lower')}.get(i,([(-.186,zp-.095),(.186,zp-.095),(.186,zp+.095),(-.186,zp+.095)],.026,'lower' if i!=3 else 'paint'))
        if i==2: c.pocket(rp([(-.352,.478),(.352,.478),(.385,.535),(.385,.688),(-.385,.688),(-.385,.535)],.016),fr,.010,'paint'); bay=([(-.345,.506),(.345,.506),(.368,.545),(.368,.684),(-.368,.684),(-.368,.545)],.036,'paint')
        if i!=5: c.pocket(rp(bay[0],.016),fr,bay[1],bay[2])
        dp_=bay[1] if i!=5 else -.004; Y3=(-.150,0,.150); X3=np.array([[c.at(y,zp+s_*.078,fr)[0] for y in Y3] for s_ in(-1,1)]); sl_=float(np.clip((X3[1]-X3[0]).mean()/.156,-.36,.36)); th=math.atan(sl_)   # the plate leans with the bumper and clears it everywhere
        q=np.array([min((X3[k]-s_*.078*sl_).min() for k,s_ in enumerate((-1,1)))+dp_-.007,0,zp]); c.solid(q,(.008,.330,.165),'plate',.006,(0,th,0))
    if not old:   # invented registration
        if i>=6:   # road cars carry one in front too
            zf_=fc.get('plate',.37); xf_=max(c.at(y_,z_,F_front(),-.006)[0] for y_ in(0,.15) for z_ in(zf_-.08,zf_+.08)); c.solid((xf_,0,zf_),(.008,.330,.165),'plate',.006)
        def ink(tx_,sz,dy,dz,fw=False): t=bpy.data.curves.new('ink','FONT'); t.body=tx_; t.size=sz; t.align_x='CENTER'; t.align_y='CENTER'; t.extrude=.0008; t.offset=.0010; t.resolution_u=3; o=bpy.data.objects.new('ink',t); me=bpy.data.meshes.new_from_object(o); o=mesh('ink',[((.0045,v.co.x*1.15,v.co.y) if fw else (-.0045,-v.co.x*1.15,v.co.y)) for v in me.vertices],[tuple(p.vertices) for p in me.polygons],c.mt('plateink'),None,R); o.rotation_euler=(0,0 if fw else th,0); o.location=np.array([xf_,dy,zf_+dz]) if fw else q+np.array([math.sin(th)*dz,dy,math.cos(th)*dz])
        for fw_ in((False,True) if i>=6 else (False,)): ink(['25-15','30-86','40-93','47-10','42-91','46-34','58-02','71-46','12-69'][i],.092,0,-.020,fw_); ink(['A','C','T','V','K','N','M','S','H'][i]+[' 330',' 500'][i>6],.034,0,.054,fw_)
    E_=d.get('exh',(.44,)); dw=.345; dt=.318; ze_=.262
    if not old: dw,dt=({0:(.480,.318),3:(.690,.302),5:(.500,.445)}.get(i) or (.62,0)); ze_={0:.285,1:.285,2:.305,3:.272,4:.285,5:.330}.get(i,.262); dw_=dw
    None if not dt else c.cut(prism('dcut',rp([(-dw+.03,.02),(dw-.03,.02),(dw,dt),(-dw,dt)][:2]+[(dw-({3:.24,0:.05}.get(i,.07) if not old else 0),dt),(-dw+({3:.24,0:.05}.get(i,.07) if not old else 0),dt)],[.001,.001,.03,.03]).tolist(),'x',(tx(.3)-.30,tx(.3)+.62),c.mt('dark'),0,R))
    zq=.27 if old else max(ze_,lows[1]+.06,dt+.02); dw=.345 if old or i==5 else .60
    for y in E_:
        rr=.052 if st else .084; q=lathe('ecut',[(0,-.4),(rr,-.4),(rr,.4),(0,.4)],c.mt('dark'),40,R); q.rotation_euler=(0,0,math.pi/2); q.location=(tx(zq,y)-.06,y,ze_); c.cut(q)
    if not st and (old or i==5):
        T_=np.linspace(0,1,9); X_=[tx(.3)+.60-.565*t for t in T_]; Z_=[.132+(.168 if old or i==5 else max(lows[1],dt)-.150)*t**1.5 for t in T_]; Vv=[]
        for x,z in zip(X_,Z_): Vv+=[(x,-dw+.012,z),(x,dw-.012,z),(x,dw-.012,z+.008),(x,-dw+.012,z+.008)]
        recalc(mesh('diff',Vv,[tuple(f) for f in grid_faces(9,4,True).tolist()]+[(0,1,2,3),(32,33,34,35)],c.mt('carbon'),40,R))
        if i==5 and not old:   # body-colour bar under the opening, held by two posts
            xb_=lambda y: tx(.46,y)-.004
            Y_=np.linspace(-.478,.478,21); rows=[[(xb_(y)+a,y,z) for a,z in((0,.262),(.004,.252),(.05,.250),(.05,.285),(.010,.287),(0,.280))] for y in Y_]; recalc(mesh('bar',np.array(rows).reshape(-1,3),[tuple(f) for f in grid_faces(21,6,True).tolist()]+[tuple(range(6)),tuple(range(120,126))],c.mt('paint'),40,R))
            for y in(-.15,.15): c.solid((xb_(y)+.045,y,.350),(.050,.022,.150),'paint',.006)
            # the flat middle under the boot lid, standing out to the bumper's edge, with crisp flanks
            N=25; rows=[]
            for z,p_ in((.735,-.9),(.728,-.2),(.724,.7),(.718,1.),(.69,1.),(.66,1.),(.63,1.),(.606,1.),(.590,.9),(.575,-.3)):
                t_=np.clip((.722-z)/(.722-.612),0,1); ya=.300+.042*t_; Y=np.concatenate([[-ya-.022,-ya-.014,-ya-.006,-ya],np.linspace(-ya+.008,ya-.008,N-8),[ya,ya+.006,ya+.014,ya+.022]]); K_=np.concatenate([[-.5,0,.6,.94],np.ones(N-8),[.94,.6,0,-.5]])
                for y,k_ in zip(Y,K_): xb=c.at(y,z,fr)[0]; xf=min(c.at(y,.600,fr)[0]+.016*(1-t_)**1.2,xb)-.0015; a_=min(k_,p_); rows.append((xb+(xf-xb)*a_ if a_>=0 else xb-.02*a_,y,z))
            recalc(mesh('mid',rows,grid_faces(10,N),c.mt('paint'),45,R))
        for y in(-.325,-.11,.11,.325) if old else ():
            k0=0 if abs(y)<.3 else 2; prism('fin',[(x,z+.004) for x,z in zip(X_[k0:],Z_[k0:])]+[(X_[-1]+.012,min(.196,Z_[-1]-.02)),(X_[-1]+.05,.150),(X_[-2]+.04,.136),(X_[k0]-.02,.128)],'y',(y-.004,y+.004),c.mt('carbon'),.0012,R)
    for sg in(1,-1):
        if old: c.patch(rp([(sg*.52,.40),(sg*.68,.405),(sg*.68,.43),(sg*.52,.425)],.01),fr,'taildim',.003)
        if tc.get('low'): q_=soft([(sg*a,b) for a,b in tc['low']],.010); c.pocket(q_,fr,.016); c.patch(inset(q_,.002),fr,'taildim',-.003); w_=soft([(sg*.436,.466),(sg*.500,.466),(sg*.500,.490),(sg*.436,.490)],.010); c.patch(w_,fr,'lens',-.0012)
        if tc.get('plate_lamps'): q_=soft([(sg*a,b) for a,b in tc['plate_lamps']],.006); c.pocket(q_,fr,.016); c.patch(inset(q_,.002),fr,'taildim' if sg<0 else 'lens',-.003)
        if tc.get('dot'): y_,z_,r_=tc['dot']; q=c.at(sg*y_,z_,fr,.004); n_=sk.nrms([q])[0][0]; ya_=math.atan2(n_[1],n_[0])+math.pi/2; o_=lathe('dot',[(r_,-.02),(r_,.004),(r_*.90,.007),(r_*.88,.004)],c.mt('steel'),28,R); p_=lathe('dotl',[(r_*.88,.004),(r_*.5,.008),(0,.009)],c.mt('taildim'),28,R,smooth=60)
        if tc.get('dot'):
            for a_ in(o_,p_): a_.location=q; a_.rotation_euler=(0,0,ya_)
        if tc.get('strip') and sg>0: z_,w_=tc['strip']; c.tube([c.at(y,z_,fr,-.004) for y in np.linspace(-w_,w_,25)],.011,'steel',10)
        if tc.get('wiper') and sg>0: W_=[c.at(y,z,fr,-.012) for x,y,z in tc['wiper']]; c.tube(W_,[.009,.007,.004],'trim',8); q=c.blob(W_[0],(.030,.045,.034),'trim')
        if tc.get('rub'): c.tube([c.at(sg*y,z,fr,-.0005) for x,y,z in tc['rub']],.0055,'paint',8)
        for y in d.get('exh',(.44,)):
            if y*sg<0 and len(d.get('exh',(.44,)))==1 or (len(d.get('exh',(.44,)))==2 and y*sg<0): continue
            r=.034 if st else .060; ex=tx(zq,y)-.05; print('EXH',i,round(ex,3),y,ze_); o=lathe('exh',[(r-.004,-.22),(r-.003,.0),(r,.012),(r+.004,.010),(r+.006,-.002),(r+.004,-.22)],c.mt('steel'),32,R); o.location=(ex,y,ze_); o.rotation_euler=(0,0,math.pi/2); o=lathe('exi',[(0,-.10),(r-.006,-.10),(r-.006,-.02)],c.mt('dark'),24,R); o.location=(ex,y,ze_); o.rotation_euler=(0,0,math.pi/2)
        # skirts with a kicked-up trailing edge
        X=np.linspace(FX-ar[0].reach(-1)-.010,RX+ar[1].reach(1)+.010,24); Vv=[]; Bv=[]
        for j,x in enumerate(X):
            u=j/23; e=float(sm(0,.05,u)*sm(1,.93,u)); q=lambda z: abs(sk.hit(*side[sg<0](x,z))[0][1]); zs_=d['form']['line'][1] if not old else .15; zt_={0:.258,1:.345,2:.292,3:.247,5:.276}.get(i,.300); h_=zt_-zs_; a,b_=(q(.340),q(.270)) if old else (q(zt_),q(zt_-.35*h_)); pr_={0:.55,1:.35,2:.45,3:.75,4:.12,5:.85}.get(i,1.) if not old else 1.; o=b_+(.022*e+.012*e*u**2)*pr_
            if old:
                Vv+=[(x,sg*(a-.002),.340),(x,sg*(q(.315)+.012*e),.315),(x,sg*o,.270),(x,sg*(o+.004*e),.205),(x,sg*(o-.010),.178),(x,sg*(b_-.09),.170)]
                h=.026*e+.016*e*u**3; Bv+=[(x,sg*(o-.03),.176),(x,sg*(o+h),.166),(x,sg*(o+h+.003),.160),(x,sg*(o+h),.153),(x,sg*(o-.10),.150)]
            else:   # the sill of the real car: a rounded shoulder under the door, an upright face, rolled under along the measured line
                Vv+=[(x,sg*(a-.002),zt_),(x,sg*(q(zt_-.10*h_)+.008*e*pr_**.5),zt_-.10*h_),(x,sg*(o-.003*e),zt_-.30*h_),(x,sg*(o+.002*e),zt_-.62*h_),(x,sg*(o+.001*e),zs_+.018),(x,sg*(o-.006),zs_+.006),(x,sg*(o-.020),zs_),(x,sg*(b_-.12),zs_+.004)]
        if i!=4 or old: recalc(mesh('skirt',Vv,grid_faces(24,6 if old else 8),c.mt('lower' if d['two'] else 'paint'),45,R))
        if old and not st: recalc(mesh('blade',Bv,grid_faces(24,5),c.mt('carbon'),30,R))
    # ---- wings
    if tc.get('brk'): a_,z_,h_=tc['brk']; q_=rp([(-a_,z_-h_),(a_,z_-h_),(a_,z_+h_),(-a_,z_+h_)],.006); c.line(q_,fr,.004,'dark',True); c.patch(q_,fr,'tail',.0022,.012)
    if fc.get('badge'): z_,r_=fc['badge']; q=c.at(0,z_,F_front(),-.004); o_=lathe('badge',[(0,.010),(r_*.80,.009),(r_*.94,.005),(r_,-.006),(r_,-.05)],c.mt('paint'),40,R,smooth=50); o_.scale=(1.,1.,.62); o_.location=q; o_.rotation_euler=(0,0,-math.pi/2)
    wg=d['wing']; dz=zt(x0+.34)
    def airfoil(xc,zc,ch,hw_,m='carbon',ang=.10,th=.10,n=21,droop=.0):
        T=np.linspace(0,1,14); up=[(-(t-.5),.6*th*math.sqrt(max(t,0))*(1-t)*2.0+.045*math.sin(math.pi*t)*-1+.012) for t in T]; lw=[(-(t-.5),-.5*th*math.sqrt(max(t,0))*(1-t)*1.6-.045*math.sin(math.pi*t)) for t in T[::-1][1:-1]]; pr=np.array(up+lw)*ch; ca,sa=math.cos(ang),math.sin(ang); pr=np.stack([pr[:,0]*ca+pr[:,1]*sa,-pr[:,0]*sa+pr[:,1]*ca],1); Y=np.linspace(-hw_,hw_,n); K=len(pr)
        Vv=[(xc+p[0],y,zc+p[1]-droop*(y/hw_)**2) for y in Y for p in pr]; return recalc(mesh('foil',Vv,[tuple(f) for f in grid_faces(n,K,True).tolist()]+[tuple(range(K)),tuple(range((n-1)*K,n*K))],c.mt(m),40,R))
    def hoop(xc,h,hw_,ch,m,rk=.10,cht=None):
        # one blade that grows out of the deck, bends over and spans the tail
        pts=[(-hw_,0.),(-hw_+.01,h*.55),(-hw_+.10,h*.95),(-hw_*.5,h*1.03),(0,h*1.06),(hw_*.5,h*1.03),(hw_-.10,h*.95),(hw_-.01,h*.55),(hw_,0.)] if cht is None else [(-hw_,0.),(-hw_+.004,h*.45),(-hw_+.016,h*.80),(-hw_+.05,h*1.0),(-hw_*.5,h*1.03),(0,h*1.045),(hw_*.5,h*1.03),(hw_-.05,h*1.0),(hw_-.016,h*.80),(hw_-.004,h*.45),(hw_,0.)]
        for _ in range(3): Q=[np.array(q,float) for q in pts]; pts=[Q[0]]+[q for a,b in zip(Q[:-1],Q[1:]) for q in(a*.75+b*.25,a*.25+b*.75)][1:-1]+[Q[-1]]
        P=np.array(pts); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; N=np.stack([-T[:,1],T[:,0]],1); u=np.linspace(0,2*np.pi,16,endpoint=False); Vv=[]
        for q,n_ in zip(P,N):
            b=sk.hit((xc,q[0],3),(0,0,-1))[0][2]-.03 if True else 0; w_=1.12-.12*min(q[1]/h,1)
            ch_=ch if cht is None else ch+(cht-ch)*min(q[1]/h,1)
            for a in u: X_=math.cos(a)*ch_/2*w_; t_=math.sin(a)*.016*(1.25-.75*(math.cos(a)*-.5+.5)); Vv.append((xc+X_-rk*q[1]/h,q[0]+n_[0]*t_,dz_(q[0])-.03+q[1]+n_[1]*t_+.045*(X_/ch_)*-1))
        k=len(P); recalc(mesh('hoop',Vv,[tuple(f) for f in grid_faces(k,16,True).tolist()]+[tuple(range(16)),tuple(range((k-1)*16,k*16))],c.mt(m),45,R)); c.tube([(xc-rk*1.05-(ch if cht is None else cht)*.52+(0 if cht is None else .010),y,dz_(0)-.03+h*1.06+(.018 if cht is None else -.012)) for y in np.linspace(-.22,.22,9)],.005,'brake',6)
    dz_=lambda y: sk.hit((x0+.30,max(-.6,min(.6,y)),3),(0,0,-1))[0][2]
    def blade(St,m='paint',K=20):
        """A wing through given stations: y, leading edge (x,z), trailing edge (x,z), thickness."""
        t=np.linspace(0,2*math.pi,K,endpoint=False); u=.5-.5*np.cos(t); th=np.sin(t); Vv=[]
        for y,(xa,za),(xb_,zb_),w_ in St: Vv+=[(xa+(xb_-xa)*a,y,za+(zb_-za)*a+b*w_*.5*(1.55*math.sqrt(max(a,0))*(1-a)+.42*(1-a)*a+.10*min(1,a*8)*(b!=0)) -w_*.35*math.sin(math.pi*a)*(b<0)*0) for a,b in zip(u,th)]
        n=len(St); return recalc(mesh('foil',Vv,[tuple(f) for f in grid_faces(n,K,True).tolist()]+[tuple(range(K)),tuple(range((n-1)*K,n*K))],c.mt(m),50,R))
    deck=lambda x,y: sk.hit((x,y,3),(0,0,-1))[0][2]
    if i in(7,8):   # the lip that carries the roof on over the rear screen
        rows=[]; F_=d['_F']; w_=(.535,.590)[i-7]; xt=(-1.405,-1.935)[i-7]; ln_=(.150,.140)[i-7]; dn=(.052,.030)[i-7]
        for y in np.linspace(-w_,w_,31):
            u=abs(y)/w_; e=(1-u**6)**.5 if u<1 else 0.; xa=xt+.05; xe=xt-ln_*(1-.18*u**2)*(.35+.65*e); za=deck(xa,y); sl=(deck(xa+.10,y)-za)/.10; ze=za-dn-.35*sl*0; rows+=[(xa+.012,y,za-.004),(xa-.01,y,za+.0025),(xa+(xe-xa)*.5,y,za+(ze-za)*.36+.003),(xe+.012,y,ze+.003),(xe,y,ze-.003),(xe+.004,y,ze-.015),(xe+.05,y,ze-.012-.010*e),(xa-.045,y,deck(xa-.045,y)-.012)]
        recalc(mesh('duck',rows,[tuple(f) for f in grid_faces(31,8,True).tolist()]+[tuple(range(8)),tuple(range(30*8,31*8))],c.mt('paint'),45,R)); c.tube([(xt-ln_*(1-.18*(y/w_)**2)-.001,y,deck(xt+.05,y)-dn-.006) for y in np.linspace(-.17,.17,9)],.006,'brake',6)
    if not old and i==5:   # one blade on two pillars, ends rounded off
        L_=[]
        for y in np.concatenate([[-.725,-.718,-.70],np.linspace(-.66,.66,15),[.70,.718,.725]]): e=max(0.,(abs(y)-.66)/.065); q=math.sqrt(max(0.,1-e*e)); mx=-2.07-.012*(1-(y/.7)**2); a=.135*(.45+.55*q); L_.append((y,(mx+a,1.143-.010*(1-q)),(mx-a,1.180-.012*(1-q)),(.040+.026*max(0.,1-abs(abs(y)-.68)/.07))*(.25+.75*q)))
        blade(L_); c.tube([(-2.212,y,1.171) for y in np.linspace(-.24,.24,9)],.005,'brake',6)
        for sg in(1,-1):
            rows=[]
            for t_ in np.linspace(0,1,7):
                k_=(1-t_)**2.2; xa=-1.945+.105*k_; xb_=-2.075-.030*k_; z=(1-t_)*(deck(-1.95,sg*.53)-.012)+t_*1.158; w_=.018+.022*k_; ang=np.linspace(0,2*math.pi,20,endpoint=False); rows.append([((xa+xb_)/2+(xa-xb_)/2*math.copysign(abs(math.cos(a))**.7,math.cos(a)),sg*.53+w_*math.copysign(abs(math.sin(a))**.8,math.sin(a)),z+(0 if t_ else (deck((xa+xb_)/2,sg*.53)-deck(-1.95,sg*.53)))) for a in ang])
            recalc(mesh('stand',np.array(rows).reshape(-1,3),[tuple(f) for f in grid_faces(7,20,True).tolist()],c.mt('paint'),50,R))
    elif not old and i==4:   # low blade between two swept pods
        blade([(y,(-1.775+.03*(1-(y/.6)**2),.968),(-1.990+.02*(1-(y/.6)**2),1.016),.034) for y in np.linspace(-.62,.62,15)]); c.tube([(-1.974,y,1.003) for y in np.linspace(-.22,.22,9)],.005,'brake',6)
        for sg in(1,-1):
            rows=[]; ang=np.linspace(0,2*math.pi,24,endpoint=False); T_=np.concatenate([[0,.015],np.linspace(.05,.93,14),[.97,.99,1.]]); y0=sg*.660
            for t_ in T_:   # rises out of the wing, flat on top, cut off square at the back
                x=-1.615-.425*t_; dk=deck(max(x,-1.99),y0); top=dk+.004+(1.034-dk)*(1-(1-t_)**2.1); bot=dk-.03 if t_<.42 else dk-.03+(.990-dk+.03)*float(sm(.42,1.03,t_)); w_=.070*min(1.,(t_*6)**.55)*(1-.12*t_); q=1-.16*max(0.,(t_-.93)/.07)**2; zc,hz=(top+bot)/2,(top-bot)/2*q
                rows.append([(x,y0+w_*q*math.copysign(abs(math.cos(a_))**.45,math.cos(a_)),zc+hz*math.copysign(abs(math.sin(a_))**.45,math.sin(a_))) for a_ in ang])
            n_=len(T_); recalc(mesh('pod',np.array(rows).reshape(-1,3),[tuple(f) for f in grid_faces(n_,24,True).tolist()]+[tuple(range(24)),tuple(range((n_-1)*24,n_*24))],c.mt('paint'),40,R))
    elif not old and i==2: hoop(-1.855,.262,.590,.300,'paint',.27,.150)
    elif not old and i==3:   # flat blade between two raked end plates
        blade([(y,(-2.095,1.168),(-2.270,1.180),.030) for y in np.linspace(-.655,.655,9)]); c.tube([(-2.268,y,1.172) for y in np.linspace(-.24,.24,9)],.005,'brake',6)
        for sg in(1,-1):
            rows=[]; ang=np.linspace(0,2*math.pi,16,endpoint=False)
            for t_ in np.linspace(0,1,8): xa=-2.03-.060*t_; xb_=-2.300+.022*t_-.05*math.sin(math.pi*t_); y=sg*(.632+.030*math.sin(math.pi*t_*.9)); z0_=deck((xa+xb_)/2,sg*.632)-.012; w_=.026-.008*t_; rows.append([((xa+xb_)/2+(xa-xb_)/2*math.copysign(abs(math.cos(a))**.5,math.cos(a)),y+w_*math.copysign(abs(math.sin(a))**.6,math.sin(a)),z0_+(1.192-z0_)*t_) for a in ang])
            recalc(mesh('stand',np.array(rows).reshape(-1,3),[tuple(f) for f in grid_faces(8,16,True).tolist()]+[tuple(range(16)),tuple(range(7*16,8*16))],c.mt('paint'),45,R))
    elif not old and i==1:   # rubber lip on the hatch
        rows=[]
        for y in np.linspace(-.655,.655,21): b0,b1=deck(-1.86,y),deck(-2.0,y); xe=-2.030+.03*(y/.65)**2; rows+=[(-1.87,y,b0+.001),(-1.93,y,(b0+b1)/2+.018),(xe+.01,y,b1+.036),(xe,y,b1+.030),(xe+.006,y,b1-.012),(xe+.05,y,b1-.010)]
        recalc(mesh('duck',rows,grid_faces(21,6),c.mt('trim'),45,R))
    elif wg=='hoop': hoop(x0+.27,.235,.665,.235,'paint',.13)
    elif wg=='arch': hoop(x0+.24,.165,.600,.170,'paint',.09)
    elif wg=='gtr':
        zc=dz+.215; xc=x0+.13; airfoil(xc,zc,.235,.735,'paint',.06,.12); airfoil(xc+.04,zc-.115,.14,.50,'carbon',.10,.09); c.tube([(xc-.118,y,zc+.004) for y in np.linspace(-.24,.24,9)],.005,'brake',6)
        for sg in(1,-1):
            prism('ep',fillet([(xc+.13,zc+.035),(xc-.13,zc+.045),(xc-.135,zc-.045),(xc+.12,zc-.045),(xc+.13,zc+.035)],[0,.02,.02,.02,0],3).tolist()[:-1],'y',(sg*.735,sg*.747),c.mt('paint'),.002,R)
            b=sk.hit((xc+.10,sg*.55,3),(0,0,-1))[0][2]-.03; prism('stand',[(xc+.085,zc-.010),(xc-.055,zc-.012),(xc-.010,b),(xc+.205,b)],'y',(sg*.535,sg*.565),c.mt('paint'),.004,R)
    elif wg=='post':
        zc=dz+.150; xc=x0+.15; airfoil(xc,zc,.215,.690,'paint',.08,.11,droop=-.0); c.tube([(xc-.108,y,zc+.004) for y in np.linspace(-.22,.22,9)],.005,'brake',6)
        for sg in(1,-1): b=sk.hit((xc+.10,sg*.655,3),(0,0,-1))[0][2]-.03; prism('stand',[(xc+.105,zc+.006),(xc-.095,zc+.010),(xc-.030,b),(xc+.185,b)],'y',(sg*.655,sg*.692),c.mt('paint'),.010,R)
    elif wg in('gt','swan'):
        zc=dz+.27; xc=x0+.12; airfoil(xc,zc,.29,.80)
        for sg in(1,-1):
            prism('ep',fillet([(xc+.17,zc+.075),(xc-.175,zc+.095),(xc-.185,zc-.11),(xc+.06,zc-.10),(xc+.17,zc-.02),(xc+.17,zc+.075)],[0,.03,.04,.04,.03,0],3).tolist()[:-1],'y',(sg*.800,sg*.809),c.mt('carbon'),.0015,R)
            if wg=='gt': P=[(xc+.05,zc-.02),(xc-.05,zc-.02),(xc+.02,zc-.13),(xc+.09,dz-.03),(xc+.26,dz-.03),(xc+.16,zc-.13)]
            else: P=[(xc+.06,zc+.03),(xc-.03,zc+.035),(xc-.02,zc+.075),(xc+.12,zc+.085),(xc+.24,zc-.04),(xc+.32,dz-.03),(xc+.20,dz-.03),(xc+.15,zc-.05),(xc+.09,zc+.045)]
            prism('stand',P,'y',(sg*.40,sg*.409),c.mt('trim'),.0015,R)
        c.tube([(xc-.142,y,zc+.008) for y in np.linspace(-.30,.30,9)],.0055,'brake',6)
    elif wg:
        kx={'duck':(.12,.115),'lip':(.06,.045)}[wg]; hw=.565 if i==0 else .66; Y=np.linspace(-hw,hw,25); Vv=[]
        for y in Y:
            f=1-abs(y/hw)**5; b0,_=sk.hit((x0+.36,y,3),(0,0,-1)); b1,_=sk.hit((x0+.135+d['tbow']*abs(y/.8)**2.6,y,3),(0,0,-1)); h=kx[1]*f; Vv+=[(b0[0],y,b0[2]-.004),(b0[0]*.45+b1[0]*.55,y,b1[2]*.6+b0[2]*.4+h*.42),(b1[0]-kx[0]*.35,y,b1[2]+h),(b1[0]-kx[0]*.42,y,b1[2]+h-.010),(b1[0]+.02,y,b1[2]-.01)]
        recalc(mesh('duck',Vv,grid_faces(25,5),c.mt('paint' if wg=='lip' else 'carbon'),40,R)); c.tube([(Vv[j*5+3][0]+.002,Vv[j*5+3][1],Vv[j*5+3][2]-.010) for j in range(7,18)],.005,'brake',6)
    finish(c,.34 if not st else .24 if fine else .11); c.root['panes']=len(c.gl); R_=c
    # ---- wheels for previews and for export
    for cx,o,front in((FX,d['ax'][2],1),(RX,d['ax'][3],0)):
        for sg in(1,-1): wh=link(bpy.data.objects.new('wheel',None),R); wh.location=(cx,sg*o,WR); wh.rotation_euler=(0,.35*(1.3 if front else -1.24),(0 if sg>0 else math.pi)+(steer if front else 0)); wheel(c,wh,d['wheel']); (caliper(c,wh) if not st else None)
    LAST[0]=c; return R

def wheel(c,wh,kind):
    """Forged rim, tyre with rounded shoulders and tread blocks, vented disc. Outer face at y=0, tyre towards -y."""
    hw=.25; m=c.mt; R0=WR
    tr=[(.224,-hw+.014),(.236,-hw+.004),(.262,-hw-.006),(.284,-hw-.004),(.300,-hw+.006),(R0-.006,-hw+.022),(R0-.0015,-hw+.036)]
    for g in(-.190,-.125,-.060): tr+=[(R0,g-.008),(R0-.001,g-.0055),(R0-.0075,g-.0045),(R0-.0075,g+.0045),(R0-.001,g+.0055),(R0,g+.008)]
    tr+=[(R0-.0015,-.036),(R0-.006,-.022),(.300,-.006),(.291,.0015),(.2895,.0035),(.284,.0040),(.2825,.0025),(.262,.0060),(.2605,.0078),(.2570,.0078),(.2555,.0058),(.240,.0015),(.234,-.002),(.224,-.012)]; lathe('tire',tr,m('rubber'),72,wh,smooth=40)
    V=[];F=[] # cross grooves on both shoulders
    for k in range(36):
        for y0,y1,sh in((-.034,-.006,.02),(-hw+.034,-hw+.006,-.02)):
            a=k*2*math.pi/36; q=[]
            for y,r in((y0,R0+.0004),(.5*(y0+y1),R0-.0045*.5+.0006),(y1,.3000+.0012)):
                for e in(-.0085,.0085): an=a+e+(y-y0)*sh/.028; q.append((r*math.cos(an),y,r*math.sin(an)))
            b=len(V); V+=q; f=[(b,b+1,b+3,b+2),(b+2,b+3,b+5,b+4)]; F+=f if y1>y0 else [x[::-1] for x in f]
    mesh('sipe',V,F,m('dark'),None,wh)
    lip=m('steel'); lathe('rimo',[(.226,-.240),(.232,-.226),(.206,-.192),(.200,-.080),(.202,-.055),(.213,-.036),(.216,-.012),(.226,-.004),(.2335,-.0015),(.2345,.0025),(.231,.0050),(.2255,.0040),(.2200,-.0020),(.2120,-.0100),(.2060,-.0340),(.1990,-.0440),(.1940,-.0500),(.1900,-.0640),(.1880,-.1200),(.150,-.135)],lip,72,wh,smooth=34)
    for k in range(20): a=k*2*math.pi/20; o=lathe('riv',[(0,.004),(.0026,.0032),(.0040,.0),(.0040,-.002)],lip,6,wh); o.location=(.2025*math.cos(a),-.0385,.2025*math.sin(a)); o.rotation_euler=(0,0,0)
    lathe('disc',[(.070,-.150),(.074,-.146),(.172,-.146),(.1745,-.149),(.1745,-.154),(.168,-.155),(.168,-.163),(.1745,-.164),(.1745,-.169),(.172,-.172),(.074,-.172)],m('steel'),56,wh); lathe('hat',[(.045,-.126),(.068,-.126),(.072,-.130),(.072,-.150)],m('lower'),32,wh); lathe('back',[(0,-.190),(.206,-.190)],m('dark'),32,wh)
    V=[];F=[]
    for k in range(12):
        a=k*2*math.pi/12
        for t0,t1 in((0,1),): b=len(V); P=[(.088+.074*t,a+.26*t) for t in(0,.5,1)]; V+=[(r*math.cos(q+e/r),-.1455,r*math.sin(q+e/r)) for r,q in P for e in(-.0022,.0022)]; F+=[(b,b+2,b+3,b+1),(b+2,b+4,b+5,b+3)]
    mesh('slot',V,F,m('dark'),None,wh)
    lathe('hub',[(0,-.028),(.020,-.028),(.0245,-.031),(.0262,-.037),(.0268,-.052),(.060,-.056),(.0665,-.060),(.068,-.068),(.068,-.150)],m('rim'),40,wh)
    lathe('cap',[(0,-.0262),(.0165,-.0262),(.0185,-.0282)],m('lower'),24,wh)
    def spoke(a,W,D,th=.030,skew=0.,n=9):
        """W: half width along the spoke, D: height of its face; both as (position, value) keys."""
        V=[]
        for t in np.linspace(0,1,n):
            r=.050+t*.1470; an=a+skew*t; w=float(np.interp(t,[k[0] for k in W],[k[1] for k in W])); y=float(interp(D,np.array([t]))[0]); q=np.array([math.cos(an),0,math.sin(an)])*r; s_=np.array([-math.sin(an),0,math.cos(an)]); e=th*(1-.25*t)
            V+=[q+s_*w*1.10+[0,y-e,0],q+s_*w+[0,y-.0045,0],q+s_*(w-.0035)+[0,y,0],q+s_*w*.30+[0,y-.0012,0],q-s_*w*.30+[0,y-.0012,0],q-s_*(w-.0035)+[0,y,0],q-s_*w+[0,y-.0045,0],q-s_*w*1.10+[0,y-e,0]]
        recalc(mesh('spk',V,[tuple(f) for f in grid_faces(n,8).tolist()]+[tuple(range(8)),tuple(range(8*n-1,8*n-9,-1))],m('rim'),30,wh))
    T=2*math.pi
    if kind==0: # six broad forged spokes
        for k in range(6): spoke(k*T/6,[(0,.0235),(.25,.0175),(.7,.0165),(.88,.0185),(1,.0250)],[(0,-.056),(.35,-.050),(.75,-.040),(1,-.036)],.034)
    elif kind==1: # eight spokes, dished centre
        for k in range(8): spoke(k*T/8,[(0,.0165),(.3,.0125),(.8,.0140),(1,.0215)],[(0,-.054),(.3,-.044),(.65,-.038),(1,-.048)],.028)
    else: # five split spokes
        for k in range(5):
            for sg in(1,-1): spoke(k*T/5+sg*.215,[(0,.0135),(.4,.0105),(.8,.0110),(1,.0180)],[(0,-.056),(.4,-.050),(1,-.040)],.028,-sg*.085)
            spoke(k*T/5,[(0,.030),(.18,.022),(.30,.004),(1,.001)],[(0,-.058),(.3,-.064),(1,-.12)],.02)
    lathe('seat',[(.1965,-.052),(.1965,-.040),(.1915,-.0385),(.1870,-.0415),(.1860,-.056)],m('rim'),72,wh,smooth=40)
    for i in range(5): b=lathe('nut',[(0,-.040),(.0050,-.040),(.0070,-.042),(.0078,-.062)],m('steel'),6,wh); b.location=(.044*math.cos(i*T/5+.3),0,.044*math.sin(i*T/5+.3)); b=lathe('nuth',[(.0082,-.0552),(.0120,-.0548)],m('dark'),14,wh); b.location=(.044*math.cos(i*T/5+.3),0,.044*math.sin(i*T/5+.3))
    b=lathe('valve',[(0,-.018),(.003,-.018),(.003,-.045)],m('trim'),8,wh); b.location=(.206,0,.0)
def caliper(c,wh):
    """Four-piston caliper; stays put while the wheel turns."""
    A=np.linspace(math.radians(148),math.radians(212),12); V=[]
    for a in A:
        e=1-.18*abs(a-math.pi)/math.radians(32)
        for r,y in((.112,-.128),(.150,-.1235),(.176*.5+.09*e+.004,-.1245),(.190*e+.000,-.132),(.192*e,-.186),(.176*e,-.194),(.112,-.192)): V.append((r*math.cos(a),y,r*math.sin(a)))
    recalc(mesh('cal',V,[tuple(f) for f in grid_faces(12,7,True).tolist()]+[tuple(range(7)),tuple(range(77,84))],c.mt('caliper'),40,wh))
    for a in(-.30,.30): o=lathe('pis',[(0,.003),(.013,.003),(.015,.0),(.015,-.004)],c.mt('caliper'),18,wh); o.location=(.142*math.cos(math.pi+a),-.1235,.142*math.sin(math.pi+a))
    for a in(-.46,0,.46): o=lathe('bolt',[(0,.005),(.0045,.005),(.0045,-.004)],c.mt('steel'),6,wh); o.location=(.168*math.cos(math.pi+a),-.127,.168*math.sin(math.pi+a))
NAMES=['car0','car1','car2','car3','car4','car5','saloon','hatch','van']
if __name__=='__main__':
    av=sys.argv[sys.argv.index('--')+1:]
    if av[0]=='export':   # export <dir> <n..>: .part files per model, joined by pack.py. carN is the full car, carN_g its glass, and x_carN (closed windows, no cabin) feeds the distance version.
        import os,pickle; src=open(__file__.replace('cars.py','assets.py')).read(); exec(src[:src.index('# ---------------- models')])
        COL.update(paint='#ffffff',rim='#ffffff'); dump=lambda f: pickle.dump([(n,v,t,[float(x) for x in lo],[float(x) for x in hi]) for n,v,t,lo,hi in PACK],open(f'{av[1]}/{f}.part','wb'))
        def parts(r): ws=[o for o in r.children if o.name.startswith('wheel')]; allw=set(sum([kids(w) for w in ws],[])); return ws,[o for o in kids(r) if o not in allw and o not in ws]
        for i in map(int,av[2:]):
            if i>=6:   # traffic: near, without its wheels (the game turns those), and whole in a simple form as the source of the distance version
                for near in(True,False):
                    reset(); PACK.clear(); r=build(i,lite=True,fine=near); ws,body=parts(r); gl=LAST[0].gl if near else []; body=[o for o in body if o not in gl]
                    for o in body+[] if near else body+sum([kids(w) for w in ws],[]):
                        if o.type!='MESH' or len(o.data.polygons)<=60 or o is LAST[0].body or o.name.startswith('ink'): continue
                        m_=o.data.materials[0].name.split('.')[0] if len(o.data.materials) else ''
                        if near and m_ in('glass','bowl','head','clear','tail','taildim','amber','lens'): continue   # mirrors and lamps keep their even surfaces
                        q=o.modifiers.new('d','DECIMATE'); q.ratio=(.5 if near else .30) if o.parent==r else .13
                    if near: put(NAMES[i],body,r,ao=14,dist=.6); put(NAMES[i]+'_g',gl,r); dump(NAMES[i])
                    else: put(NAMES[i],body+[o for w in ws for o in kids(w)],r,ao=8,dist=.6); dump('x_'+NAMES[i])
                continue
            for lite in(False,True):
                reset(); PACK.clear(); r=build(i,lite=lite); ws,body=parts(r)
                if lite:   # the source for distance versions
                    for o in body:
                        if o.type=='MESH' and len(o.data.polygons)>60 and o is not LAST[0].body and not o.name.startswith('ink'): q=o.modifiers.new('d','DECIMATE'); q.ratio=.30
                    put(NAMES[i],body,r,ao=14,dist=.6); dump('x_'+NAMES[i]); continue
                C_=LAST[0]; gl=C_.gl; body=[o for o in body if o not in gl and o not in C_.pop and o not in C_.popgl]
                for o in gl:
                    if o.data.materials[0].name.startswith('glass'): o.data.materials[0]=bpy.data.materials.get('pane') or bpy.data.materials.new('pane')
                put(NAMES[i],body,r,ao=14,dist=.6); put(NAMES[i]+'_g',gl,r)
                if C_.pop: put(NAMES[i]+'_p',C_.pop,r); put(NAMES[i]+'_q',C_.popgl,r); print('HINGE',i,*['%.4f'%v for v in C_.hinge])
                if i in(0,1,2):
                    w=[o for o in ws if o.location.x<0 and o.location.y>0][0]; w.rotation_euler=(0,0,0); K=kids(w); cal=[o for o in K if o.name.startswith(('cal','pis','bolt'))]; put('wheel%d'%CARS[i]['wheel'],[o for o in K if o not in cal],w,ao=10,dist=.15,ground=False)
                    if i==0: put('caliper',cal,w,ao=10,dist=.15,ground=False)
                dump(NAMES[i])
    if av[0]=='preview':
        exec(open(__file__.replace('cars.py','setup.py')).read()); P=['#e9e6de','#c8321e','#1f7488','#5a2f86','#e8b01a','#17171b','#b9bcc0','#7a2a22','#d9d6cc']; RM=['#c9a35a','#d0d2d6','#e0d8c4','#c8ccd6','#2a2a2e','#c2323c']+['#c0c2c6']*3
        for i in [int(a) for a in av[2:]] or range(9):
            reset(); COL['paint']=P[i]; COL['rim']=RM[i]; build(i,.3); mesh('fl',[(-60,-60,0),(60,-60,0),(60,60,0),(-60,60,0)],[(0,1,2,3)],mat('f','#54565c',.55)); world_flat((.50,.58,.75),.55)
            for loc,e,cc,sz in(((-3,6,5),850,(1,.86,.70),5),((4,-5,4.5),600,(.65,.78,1),5),((-6,-1.5,2.2),220,(1,1,1),3),((6,2,2.5),260,(1,1,1),3)): area(loc,(0,0,.6),e,cc,sz)
            for j,(l,tt,f) in enumerate([((-5.0,2.9,1.55),(-.15,0,.58),50),((5.0,2.9,1.35),(.15,0,.52),50)]): camera(l,tt,f); render(f'{av[1]}/c{i}{j}.png',960,540,24)
