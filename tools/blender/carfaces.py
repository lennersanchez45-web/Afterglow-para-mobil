"""Where everything sits on the six cars: lamps, windows, doors, shut lines and openings, each outline picked in photographs of the real car and
laid onto the fitted body (forms/<n>m.json, metres, left half). This turns them into the tables the modeller works from."""
import json,os
HERE=os.path.dirname(os.path.abspath(__file__))
def load(i): return {k:[tuple(p) for p in v] for k,v in json.load(open(f'{HERE}/forms/{i}m.json')).items()}
yz=lambda P: [(p[1],p[2]) for p in P]
xz=lambda P: [(p[0],p[2]) for p in P]
xy=lambda P: [(p[0],p[1]) for p in P]
def both(P):
    """A half outline that starts and ends on the centre line, completed on the other side."""
    P=[(max(0.,a) if a>.06 else 0.,b) for a,b in P]; return P+[(-a,b) for a,b in P[::-1] if a>0]
def rad(M,k): c=M[k][0]; return sum(((p[1]-c[1])**2+(p[2]-c[2])**2+.6*(p[0]-c[0])**2)**.5 for p in M[k][1:])/(len(M[k])-1)
def mid(P): P=P[:-1]+[(P[-1][0],0.,P[-1][2])] if P[-1][1]<.07 else P; return P
def tables(i):
    M=load(i); B=lambda k,r,*c: (*M[k][0],r,*c); S={}
    # windows (outline and pillar in side view), screens (lower and upper corner), doors, handles, small side parts
    S=dict(win=[xz(M['win'])]+([xz(M['win2'])] if 'win2' in M else []),pil=xz(M['pil']) if 'pil' in M else None,ws=M['ws'],rg=M.get('rg'),doors=[xz(M.get('door',[]))]+([xz(M['door2'])] if 'door2' in M else []),handles=[xz(M[k]) for k in('handle','handle2') if k in M],marker=M.get('marker'),fuel=M.get('fuel'),refl=M.get('refl'))
    if i==0:
        lo=M['cowl'][0]; f=dict(lamp=M['lamp'],bulbs=[B('b1',.040),B('b2',.032,'lens'),B('b3',.028,'lens')],floor='lower',round=.030,hood=[lo]+M['hl']+[M['lamp'][2]],hc=mid(M['hc']),seam=[(1.822,.738,.600),(1.812,.744,.589),(1.797,.754,.577),(1.780,.763,.576),(1.70,.791,.580),(1.54,.813,.578)],mouth=[both(yz(M['mouth'])[1:-1] and [(0,.446)]+yz(M['mouth'])[1:-1]+[(0,.284)])],side=[[(.700,.381),(.692,.412),(.668,.428),(.52,.430),(.497,.412),(.491,.381),(.500,.350),(.522,.337),(.672,.339),(.692,.355)]],fog=(.538,.383,.036),lip=.006)
        r=dict(lamp=M['tail'],red=[M['red']],amber=[M['amber']],clear=[M['clear']],plate=M['plate'][0][2],round=.022,trunk=M['trunk']+[(-2.150,.470,.870)],tbot=mid(M['tbot'][::-1]),seam=[(-2.018,.735,.725),(-1.93,.775,.700),(-1.80,.80,.640),(-1.655,.81,.600)],leds=M['clear'])
    elif i==1:
        f=dict(marker=[(1.770,.753,.606),(1.797,.749,.655),(1.920,.655,.628),(1.946,.650,.558),(1.928,.706,.566)],mbulbs=[],floor='bowl',hood=M['hl'],hc=[(1.972,.385,.632),(1.976,.20,.632),(1.977,0.,.632)],seam=M['seam'],pod=dict(poly=[(1.966,.384),(1.938,.655),(1.782,.649),(1.804,.372)],h=.112,face='trim'),strips=[[(1.942,.655,.625),(1.971,.384,.630),(1.976,.378,.560),(1.955,.655,.562)]],
          mouth=[[(-.44,.235),(.44,.235),(.42,.350),(-.42,.350)],both([(0,.630),(.374,.629),(.370,.585),(0,.587)]),both([(0,.494),(.392,.491),(.390,.426),(0,.430)])],slats=[(.430,.494,.385,3)],blinks=[([(.747,.497),(.603,.489),(.601,.424),(.690,.430),(.742,.462)],'lens'),([(.595,.490),(.410,.491),(.406,.422),(.592,.422)],'amber')],lip=.008,round_seam=True)
        S['rg']=[(-1.655,.602,.966),M['rg'][1]]; L=lambda *P: [(-2.03-.11*min(1,(.76-y)/.39)-.05*(.82-z)/.13,y,z) for y,z in P]
        r=dict(lamp=L((.726,.822),(.358,.826),(.366,.688),(.760,.651)),red=[L((.636,.812),(.372,.815),(.374,.726),(.640,.722)),L((.748,.698),(.373,.716),(.374,.695),(.742,.667))],amber=[L((.716,.810),(.648,.813),(.650,.722),(.744,.708))],clear=[],plate=.690,panel=both([(0,.850),(.345,.848),(.343,.762),(.270,.760),(.270,.604),(0,.604)]),blacks=[[(.275,.738),(.356,.736),(.362,.692),(.275,.692)]],seam=[(-2.05,.75,.600),(-1.85,.78,.592),(-1.60,.79,.592)],round_seam=True,trunk=M['hatch'],tbot=[(-2.066,.649,.846),(-2.095,.345,.858),(-2.100,0.,.862)])
    elif i==2:
        f=dict(lamp=M['lamp'],bulbs=[B('b1',.034),B('b2',.024),B('b3',.022)],floor='lower',round=.030,hood=M['hl'],hc=[M['hc'][0],(2.050,.256,.668),(2.052,.156,.667),(2.054,0.,.667)],seam=M['seam'],mouth=[both([(0,.462)]+yz(M['mouth'])[1:7]+[(.177,.330),(0,.330)])],blinks=[([(.684,.460),(.660,.467),(.560,.467),(.540,.457),(.538,.436),(.549,.424),(.672,.418),(.683,.430)],'lens',1)],side=[[(.688,.414),(.650,.411),(.646,.396),(.656,.350),(.668,.352),(.682,.380)]],lip=.008)
        r=dict(lamp=M['tail'],rounds=[B('c1',.043,'lens'),B('c2',.045,'tail'),B('c3',.045,'tail'),B('c4',.040,'amber')],plate=.594,round=.030,trunk=M['hatch'],tbot=[(-2.073,.636,.848),(-2.213,.260,.845),(-2.222,0.,.845)],seam=M['seam_r'])
    elif i==3:
        sl=lambda a,b: both([(0,a),(.262,a-.002),(.258,b),(0,b+.002)]); g=yz(M['grille'])
        f=dict(lamp=M['lamp'],bulbs=[B('b1',.046),B('b2',.046)],floor='lower',round=.018,amber=M['amber'],hood=[M['cowl'][0]]+M['hl'],hc=[M['lamp'][0]]+[M['hc'][1],(2.236,.08,.563),(2.236,0.,.562)],seam=M['seam']+[(1.545,.815,.573)],mouth=[both([(0,.427)]+yz(M['mouth'])[1:3]+[(0,.297)]),sl(.688,.660),sl(.634,.606)],frame=both([(0,g[0][1])]+[g[1],g[2]]+[(0,g[3][1])]),side=[[(.553,.440),(.553,.462),(.688,.459),(.688,.438)],[(.567,.394),(.567,.415),(.688,.411),(.688,.390)],[(.600,.310),(.605,.369),(.690,.364),(.686,.306)]],duct=[xz(M['s3'])],fog=(.527,.345,.031),lip=.006)
        r=dict(lamp=M['tail'],red=[M['red'],M['red2']],clear=[M['clear']],plate=M['plate'][0][2],round=.022,trunk=M['trunk'],tbot=mid(M['tbot'][::-1]),seam=M['seam_r'][:-1]+[(-2.261,.768,.412)],frame=both([(0,.873),(.264,.873),(.272,.672),(0,.672)]))
    elif i==4:
        f=dict(marker=M['lamp'],mbulbs=[B('b1',.027,'amber'),B('b2',.026)],floor='lower',hood=M['hl'],hc=[M['hc'][0],(1.850,.300,.624),(1.872,.150,.619),(1.876,0.,.618)],seam=M['seam'],pod=dict(poly=[(1.536,.700),(1.660,.692),(1.755,.628),(1.822,.520),(1.812,.468),(1.715,.460),(1.592,.480),(1.545,.560)],h=.128,face='lower'),
          mouth=[both([(0,.406),(.200,.403),(.316,.399),(.318,.368),(.300,.325),(.272,.307),(.167,.296),(0,.288)])],side=[[(.690,.372),(.668,.390),(.615,.400),(.532,.401),(.455,.396),(.432,.366),(.419,.312),(.456,.309),(.596,.303),(.645,.308),(.672,.335)]],lip=-.02)
        r=dict(lamp=M['tail'],rounds=[B('c1',.034,'amber'),B('c2',.034,'tail'),B('c3',.034,'tail')],plate=.470,round=.030,band=(.752,.798,.350),trunk=[(-1.10,.655,.888),(-1.45,.665,.850),(-1.78,.655,.810),(-1.90,.600,.800)],tbot=[(-2.050,.400,.735),(-2.046,.133,.745),(-2.044,0.,.745)],seam=[(-1.918,.740,.662),(-1.935,.790,.600),(-1.935,.800,.480),(-1.875,.780,.322)],low=yz(M['bl'])); S['scoop']=([(.751,.464),(.739,.482),(.708,.490),(.654,.491),(.632,.478),(.621,.447),(.609,.408),(.586,.371),(.562,.342),(.552,.312),(.566,.278),(.663,.280),(.698,.318),(.727,.369),(.746,.422)],[(.725,.447),(.711,.463),(.672,.466),(.664,.430),(.655,.385),(.668,.345),(.693,.360),(.713,.401)]); S['fuel']=[(-1.612,.83,.653),(-1.612,.83,.716)]; S['fuel_k']=0; S['pil']=None
        g=M['glass']; S['glass']=[(-1.548,0.),(-1.535,.28)]+[(g[k][0],g[k][1]) for k in(4,5,6,7,0,1,2)]+[(-.902,0.)]; S['ws']=[(.430,.662,.835),M['ws'][-1]]
    elif i==7:
        m,g=yz(M['mouth']),yz(M['grille']); zt,zb=(m[1][1]+m[2][1])/2+.03,m[3][1]
        f=dict(lamp=M['lamp'],bulbs=[B('b1',.042),B('b2',.036)],floor='bowl',round=.020,hood=M['hl'],hc=[M['lamp'][4]]+mid(M['hc']),seam=M['seam'],mouth=[both(m),both([(0,.768),(.12,.766),(.30,.772),(.445,.790),(.405,.722),(.33,.697),(.12,.676),(0,.674)])],slats=[(.690,.730,.372,1),(.724,.764,.410,1)],slat_r=.010,plate=.539,badge=(.722,.070),mesh=(zb+.004,zt-.004,.455),fog=(M['fog'][0][1]-.015,.400,.034),lip=0.)
        r=dict(lamp=M['tail'],red=[M['red']],clear=[M['clear']],plate=.800,round=.026,trunk=M['trunk'],tbot=mid(M['tbot']),seam=M['seam_r'],dot=(.700,.447,.034),strip=(.928,.42),wiper=[(-1.79,.03,1.10),(-1.76,.18,1.12),(-1.74,.34,1.125)],panel_gap=None)
        S.update(rg=[(-1.640,.600,1.108),(-1.400,.512,1.388)],bars=[xz(M['bar1']),xz(M['bar2'])],fuel_k=0)
    elif i==8:
        f=dict(lamp=M['lamp'],bulbs=[B('b1',.054),B('b2',.040)],floor='bowl',round=.020,amber=M['amber'],hood=M['hl']+[(1.90,.640,.965)],hc=[(1.985,.500,.930)]+mid(M['hc'])[1:],seam=M['seam'],mouth=[both(yz(M['m1'])),both(yz(M['grille'])),both(yz(M['m2']))],slats=[(z-.02,z+.02,.369+(z-.720)*.40-.004,1) for z in(.748,.783,.818,.853,.886)],slat_r=.0115,plate=.462,mesh=(.505,.562,.44),fog=(.683,.506,.036),lip=0.)
        r=dict(lamp=M['tail'],red=[M['red'],M['red2']],clear=[M['clear']],more=[dict(lamp=M['tail2'],red=[M['red3']],round=.016)],plate=.700,round=.014,trunk=M['trunk'],tbot=mid(M['tbot']),seam=M['seam_r'],dot=(.700,.460,.030),strip=(.842,.335),wiper=[(-2.24,-.10,1.225),(-2.23,.10,1.255),(-2.22,.36,1.250)])
        g=yz(M['back']); S.update(rg=None,back=both([(0,g[0][1]),(.30,g[0][1]-.006),g[1],g[2],(.30,g[2][1]),(0,g[2][1]+.002)]),bars=[xz(M['bar1']),xz(M['bar2'])],rail=xz(M['rail']),fuel_k=0)
    else:
        f=dict(lamp=M['lamp'],bulbs=[B('b1',.055),B('b2',.062)],floor='free',round=.016,hood=M['hl']+[(2.150,.415,.672)],hc=[(2.176,.392,.668),(2.186,.229,.681),(2.190,.054,.684),(2.190,0.,.684)],seam=M['seam'],mouth=[both([(0,.430)]+yz(M['mouth'])[1:5]+[(0,.226)]),both([(0,.648)]+[(.340,.645),(.326,.546)]+[(0,.540)])],mesh=(.540,.648,.335),side=[[(.728,.350),(.450,.355),(.428,.342),(.430,.296),(.446,.290),(.700,.281),(.722,.312)],[(.694,.238),(.428,.225),(.420,.207),(.430,.188),(.672,.178),(.688,.200)]],blinks=[(yz(M['blink']),'lens')],lip=.030)
        r=dict(circ=[B('c1',.093),B('c2',.072)],panel_gap=M['panel'],plate=M['plate'][0][2],seam=M['seam_r']+[(-1.80,.845,.655)],trunk=[(-1.62,.560,.985),(-1.95,.555,.985),(-2.167,.489,.982)],tbot=[(-2.296,.309,.721),(-2.300,.10,.722),(-2.300,0.,.722)],brk=(.105,.962,.017),plate_lamps=[(.176,.572),(.300,.588),(.297,.511),(.174,.492)])
    if i==5: S['fuel']=[(-1.800,.80,.893),(-1.630,.80,.888),(-1.655,.85,.742),(-1.815,.85,.746)]
    q=f.get('pod')
    if q: X=[a for a,_ in q['poly']]; Y=[b for _,b in q['poly']]; f['pod']=(min(X),max(X),(min(Y)+max(Y))/2,max(Y)-min(Y),q['h'],[tuple(a) for a in q['poly']],.075 if i==4 else .016,q['face'])
    if i==2: S['doors']=[[(.505,.862),(.479,.713),(.430,.490),(.395,.310),(.345,.262),(0,.258),(-.42,.262),(-.55,.300),(-.639,.400),(-.689,.557),(-.709,.756),(-.671,.929)]]
    f['S']=S; return f,r
