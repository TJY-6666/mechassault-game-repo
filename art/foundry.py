"""Original Basalt Works chassis. Run: blender -b -t 4 -P art/foundry.py
Builds the editable Blender scenes and game-ready GLBs. All design measurements
and animation pivots below use the game's Y-up coordinate system.
"""
import bpy, math, os, sys, time, mathutils
from mathutils import Vector as V, Matrix as M, bvhtree
from math import pi, sin, cos, sqrt
from pathlib import Path
from collections import defaultdict
from contextlib import contextmanager

ART=Path(__file__).resolve().parent
DEST=ART.parent/'src'/'models'
DEST.mkdir(exist_ok=True,parents=True)
T=pi/180
I=M.Identity(4)
toBl=M.Rotation(pi/2,4,'X')
# Vertex tint index. Most markings share a draw call with their underlying paint.
face=0; lip=1; pale=2; mid=3; white=4
coal=5; black=6; iron=7; steel=8; alloy=9; rubber=10; glass=11; amber=12
paint=13; deep=14; flash=15
glow=16; core=17; dim=18
def srgb(c):
    return tuple((v/255/12.92 if v<11 else ((v/255+.055)/1.055)**2.4) for v in bytes.fromhex(c))
def assign_palette(kind):
    global mats,colors,slots
    palette={
        'rook': ('DFDCD0 B5B5AE F0ECD9 898F90', 'F56122 BD370C FF9633', '57F5FF'),
        'kite': ('53BBAF 307C78 AAF2E6 314E55', 'D6F733 87A828 F5FD86', '76FFE0'),
        'anvil':('C48839 8F592B EAA849 694936', 'F4E2C5 BDAF99 FFF3DA', 'FF6925'),
        'vesper': ('6C68B9 49487D B2ACF2 323552', 'FB4676 B91854 FFA3C7', '5AF4FF')
    }[kind]
    colors=list(map(srgb,(palette[0]+' FBF6E9 263042 0C131D 3F5062 708395 AFBFC7 151E2A 0C3846 F8861F '+palette[1]+' FFFFFF FFFFFF A0B6D0').split()))
    slots=[0]*4+[1]*9+[2]*3+[3]*3
    mats=[]
    for name,m,r in [('Shell',.26,.38),('Metal',.61,.39),('Trim',.22,.31),('Glow',.15,.2)]:
        mat=bpy.data.materials.new(name)
        mats.append(mat)
        mat.use_nodes=True
        mat.use_backface_culling=True
        tree=mat.node_tree
        bs=tree.nodes.get('Principled BSDF')
        bs.inputs['Metallic'].default_value=m
        bs.inputs['Roughness'].default_value=r
        if name=='Glow':
            bs.inputs['Base Color'].default_value=(*srgb(palette[2]),1)
            bs.inputs['Emission Color' if 'Emission Color' in bs.inputs else 'Emission'].default_value=(*srgb(palette[2]),1)
            bs.inputs['Emission Strength'].default_value=2.7
        else:
            vert=tree.nodes.new('ShaderNodeVertexColor')
            vert.layer_name='Paint'
            vert.location=(-350,250)
            tree.links.new(vert.outputs['Color'],bs.inputs['Base Color'])

@contextmanager
def pose(p=(0,0,0),r=(0,0,0),s=(1,1,1)):
    global tr
    old=tr
    tr=tr@M.Translation(p)@mathutils.Euler([a*T for a in r],'XYZ').to_matrix().to_4x4()@M.Diagonal((*s,1))
    try: yield
    finally: tr=old

def joint(name,p,parent=None):
    global part
    pos[name]=V(p)
    obj=bpy.data.objects.new(name,None)
    bpy.context.collection.objects.link(obj)
    obj.empty_display_type='PLAIN_AXES'
    obj.empty_display_size=.13
    if parent: obj.parent=rig[parent]
    obj.location=toBl@(pos[name]-pos.get(parent,V()))
    rig[name]=obj
    part=name

def socket(name,p,parent):
    global part
    old=part
    joint(name,tr@V(p),parent)
    part=old

def emit(pts,fs,c):
    vs,polys,cs=parts[part]
    n=len(vs)
    pts=[tr@V(p) for p in pts]
    ctr=sum(pts,V())/len(pts)
    for f in fs:
        a,b,d=(pts[i] for i in f[:3])
        if (b-a).cross(d-b).dot(a-ctr)<0: f=f[::-1]
        polys.append(tuple(n+i for i in f))
    vs.extend(pts)
    cs.extend([c]*len(pts))

def hull(rings,c):
    k=len(rings[0])
    n=(len(rings)-1)*k
    fs=[tuple(range(k)),tuple(range(n,n+k))]
    for i in range(0,n,k):
        for j in range(k):
            a=i+j; b=i+((j+1)%k)
            fs.append((a,b,b+k,a+k))
    emit(sum(rings,[]),fs,c)

# Bevelled hexahedra with optional tapered crown, sloped faces or chamfered corners.
def box(c,x,y,z,w,h,d,b=0,top=(1,1),off=(0,0),ch=None):
    a=w/2; e=d/2
    b=min(b,h*.46,a*.48*min(top[0],1),e*.48*min(top[1],1))
    rings=[]
    for i,t in enumerate([0,b/h,1-b/h,1] if b else [0,1]):
        bevel=b if (i==0 or i==3) else 0
        r=a*(1+t*(top[0]-1))-bevel
        l=e*(1+t*(top[1]-1))-bevel
        p=x+off[0]*t; q=y+(t-.5)*h; u=z+off[1]*t
        k=min((ch if ch is not None else b*1.38)-.59*bevel,r*.82,l*.82)
        if k>0:
            rings.append([(p+xx,q,u+zz) for xx,zz in [(-r,-l+k),(-r+k,-l),(r-k,-l),(r,-l+k),(r,l-k),(r-k,l),(-r+k,l),(-r,l-k)]])
        else:
            rings.append([(p+xx,q,u+zz) for xx,zz in [(-r,-l),(r,-l),(r,l),(-r,l)]])
    hull(rings,c)

def tube(c,start,end,r,r2=None,n=10):
    a=V(start); b=V(end)
    t=(b-a).normalized()
    u=t.orthogonal().normalized()
    v=t.cross(u)
    circle=[u*cos((i+.5)*2*pi/n)+v*sin((i+.5)*2*pi/n) for i in range(n)]
    hull([[p+d*radius for d in circle] for p,radius in [(a,r),(b,r if r2==None else r2)]], c)

def cyl(c,x,y,z,r,l,axis='z',n=10,r2=None):
    v=V((x,y,z)); d=V({'x':(l*.5,0,0),'y':(0,l*.5,0),'z':(0,0,l*.5)}[axis])
    tube(c,v-d,v+d,r,r2,n)

def bearing(x,y,z,r,d):
    cyl(rubber,x,y,z,r,d,'x',16)
    for edge,t,rr in [(1,steel,.84),(-1,iron,.88)]:
        a=x+edge*d*.49
        cyl(t,a,y,z,r*rr,.063,'x',12)
        cyl(black,a+.028*edge,y,z,r*.66,.05,'x',12)
        cyl(iron,a+.059*edge,y,z,r*.42,.03,'x',8)
    for i in range(6):
        a=pi*i/3
        cyl(alloy,x+.5*d+.035,y+r*.735*cos(a),z+r*.735*sin(a),r*.05,.03,'x',6)

def grille(x,y,z,w,h,n=4,sgn=-1,vertical=False,luminous=False):
    box(black,x,y,z,w,h,.04,.009)
    for i in range(n):
        f=(i+.5)/n-.5
        a=x+(w*f if vertical else 0); b=y+(0 if vertical else h*f)
        box((glow if luminous else iron),a,b,z+sgn*.025,w*.53/n if vertical else w*.8,h*.8 if vertical else h*.5/n,.03)
        if not luminous:
            box(steel,a,b+(0 if vertical else h*.205/n),z+sgn*.043,w*.46/n if vertical else w*.8,h*.78 if vertical else h*.12/n,.009)

def number(x,y,z,text,s=.13,col=white,rear=False):
    with pose((x,y,z),(0,180 if rear else 0,0),(-s,s,s)):
        for i,k in enumerate(text):
            px=(i-(len(text)-1)*.5)*.82
            for seg in ['abcdef','bc','abged','abgcd','fgbc','afgcd','afgecd','abc','abcdefg','abcdfg'][int(k)]:
                dx,dy,hor={'a':(0,.44,1),'b':(.246,.236,0),'c':(.246,-.236,0),'d':(0,-.44,1),'e':(-.246,-.236,0),'f':(-.246,.236,0),'g':(0,0,1)}[seg]
                box(col,px+dx,dy,0,.49 if hor else .123,.115 if hor else .413,.027)

def hatches(x,y,z,w,h,count=4,mat=paint):
    for i in range(count):
        with pose((x+w*((i+.5)/count-.5),y,z),(0,0,-25)):
            box(mat,0,0,0,w*.51/count,h,.01)

def boltface(x,y,z,w,h):
    for i in [-1,1]:
        for j in [-1,1]:
            cyl(iron,x+i*w/2,y+j*h/2,z,.023,.022,'z',6)

def leg(side,sg):
    # Independent pivots, bent rest stance, reinforced instep, segmented heel.
    x=spread
    k=-.16 if A else -.29 if K else -.21
    a=.14 if K else .06
    r=.82 if K else .91 if Vp else 1.17 if A else 1
    joint('Hip'+side,(sg*x,2.31,.01),'Rig')
    with pose((sg*x,0,0),s=(sg*r,1,r)):
        bearing(0,2.27,0,.29,.56)
        tube(iron,(0,2.22,0),(0,1.4,k/r),.239,.182,8)
        for i in [-1,1]:
            tube(coal,(i*.165,2.16,.2),(i*.165,1.71,.09),.102,.097)
            tube(alloy,(i*.165,1.79,.099),(i*.165,1.42,k/r+.16),.058)
        with pose((0,1.899,-.1),(12,0,0)):
            box(mid,0,0,-.105,.54,.58,.45,.066,(1.17,1.1))
            box(lip,.235,.005,-.153,.19,.53,.435,.036,(1.1,1.05),(.07,0))
            box(coal,.33,0,-.15,.071,.31,.21,.025)
            for j in range(3):
                box(steel,.367,j*.076-.07,-.16,.025,.022,.164)
            box(face,0,0,-.339,.42,.5,.157,.034,(1.2,1.05))
            box(iron,0,-.135,-.426,.31,.05,.018)
            box(paint,-.106,.067,-.426,.114,.256,.015)
            box(black,0,.0,.249,.255,.52,.075,.02)
            box(iron,0,.025,.293,.14,.435,.046,.01)
            for j in range(3):
                box(steel,0,j*.133-.145,.316,.222,.038,.045)
        # Circumferential joint
        bearing(0,1.39,k/r,.234,.638)
    joint('Knee'+side,(sg*x,1.39,k),'Hip'+side)
    with pose((sg*x,0,0),s=(sg*r,1,r)):
        tube(rubber,(0,1.39,k/r),(0,.357,a/r),.228,.19,8)
        # Reverse strut and exposed piston
        for i in [-1,1]:
            tube(steel,(i*.205,1.324,k/r+.112),(i*.21,.44,a/r+.09),.081,.067)
            tube(iron,(i*.19,1.268,k/r+.13),(i*.21,.93,a/r+.138),.099)
        with pose((0,.91,(a+k)/r/2),(-16 if not K else -24,0,0)):
            box(lip,0,-.125,.125,.61,.78,.67,.06,(1.13,.97))
            box(face,.218,-.125,.102,.244,.72,.76,.055,(1.22,1.04),(.04,0))
            box(paint,.255,.096,.128,.276,.129,.736,.025,(1.035,1.044))
            box(coal,.349,-.179,.128,.084,.29,.48,.031)
            with pose((.4,-.164,.138),(0,-90,0)):
                grille(0,0,0,.36,.19,3)
            box(mid,0,-.106,-.209,.523,.864,.419,.049,(1.25,.77))
            box(face,0,-.066,-.292,.434,.745,.327,.065,(1.31,1.18))
            box(pale,.132,-.19,-.452,.076,.391,.047,.008)
            box(black,-.094,.105,-.464,.267,.085,.047,.012)
            hatches(-.094,.105,-.49,.219,.047,3,white)
            box(iron,0,-.156,.442,.46,.504,.157,.049)
            grille(0,-.118,.529,.377,.341,4,1)
            box(paint,0,-.396,.46,.375,.096,.143,.017)
            if A or Vp:
                box(face,.24,.033,.475,.25,.52,.315,.036,(.69,.95),(.065,.275 if Vp else .07))
            if A:
                # Shell wraps the outer shin and flares over the instep.
                box(lip,.215,-.052,-.375,.425,.701,.265,.036,(.987,1.055),(-.04,0))
                box(face,.01,-.019,-.476,.707,.556,.223,.04,(.923,.784),(.01,.033))
                box(iron,.03,-.142,-.593,.525,.08,.044,.012)
                hatches(.03,-.142,-.621,.483,.047,5,white)
                box(paint,.125,.101,-.553,.115,.214,.047,.013)
                box(steel,.113,-.372,.431,.586,.156,.223,.029)
            elif K:
                # Fins extend behind the calf.
                box(lip,.221,-.129,.328,.218,.517,.354,.042,(.867,.816),(.089,.25))
                box(paint,.223,-.146,.432,.147,.668,.201,.023,(.56,.31),(.22,.435))
            elif Vp:
                with pose((0,-.121,-.457),(0,0,0)):
                    box(iron,-.147,.012,0,.062,.411,.046,.011)
                    box(paint,-.147,.004,-.028,.03,.302,.022,.007)
        box(black,0,1.347,k/r-.182,.523,.39,.446,.069)
        box((face if A else paint),0,1.346,k/r-.256,.41,.426,.482,.054,(1.41,1.03),(0,-.043))
        box((paint if A else pale),0,1.41,k/r-.527,.343,.052,.039,.01)
        if K:
            box(face,.02,1.53,k/r-.285,.428,.297,.257,.045,(.25,.25),(.087,-.125))
        if Vp:
            box(paint,.224,1.388,k/r-.156,.159,.625,.208,.033,(.22,.35),(.17,-.093))
        bearing(0,.367,a/r,.183,.552)
    joint('Foot'+side,(sg*x,.367,a),'Knee'+side)
    with pose((sg*x,0,a),s=(sg*r,1,r)):
        box(rubber,0,.071,-.144,.779,.142,1.214,.031,ch=.121)
        box(iron,0,.145,-.127,.826,.11,1.227,.036,ch=.117)
        for i in range(5):
            box(coal,.367,.067,.297-.224*i,.088,.101,.126,.013)
        box(lip,0,.222,-.082,.773,.253,1.064,.045,(.85,.73),(0,.015))
        box(coal,0,.297,-.302,.654,.239,.725,.057,(.89,.75),(0,.08))
        box(face,0,.242,-.573,.802,.255,.523,.041,(.845,.848),(0,.123),ch=.115)
        box(mid,0,.211,-.783,.473,.132,.142,.021,(1.08,.76),(0,.074))
        box(paint,-.094,.364,-.505,.146,.027,.199,.005)
        box(coal,0,.252,.36,.64,.276,.299,.041,(.94,.84))
        box(face,0,.297,.421,.498,.155,.183,.033)
        hatches(0,.295,.514,.36,.065,4,iron)
        for i in [-1,1]:
            box(iron,i*.273,.208,-.06,.126,.277,.55,.026)

def waist():
    joint('Rig',(0,0,0))
    box(coal,0,2.345,0,1.106,.502,.81,.091)
    cyl(black,0,2.605,0,.513,.251,'y',12)
    cyl(steel,0,2.677,0,.529,.071,'y',12)
    box(iron,0,2.367,-.343,.604,.508,.287,.068,(1.14,.915))
    box(lip,0,2.403,-.431,.419,.33,.263,.04,(1.35,.9))
    grille(0,2.463,-.562,.291,.112,2)
    grille(0,2.346,.421,.541,.272,4,1)
    for i in [-1,1]:
        with pose(s=(i,1,1)):
            sc=1.125 if A else .91 if K else 1
            with pose((spread,2.35,0),(0,0,9),(sc,1,sc)):
                box(lip,.097,0,0,.69,.449,.87,.056,(.895,.92))
                box(face,.247,-.044,0,.323,.507,.947,.066,(1.075,.828))
                box(paint,.25,.061,0,.339,.111,.905,.018)
                box(iron,.062,.008,-.478,.489,.337,.112,.029)
                box(face,.083,.02,-.51,.461,.301,.138,.031)
                box(black,.093,-.017,-.59,.31,.077,.029)
                box(steel,.268,-.115,.421,.313,.141,.105,.025)

def torso():
    joint('Hull',(0,2.627,0),'Rig')
    # Spin bearing below individual armour sections
    cyl(coal,0,2.744,0,.564,.159,'y',12,.615)
    cyl(iron,0,2.819,0,.583,.076,'y',12)
    box(black,0,3.37,0,1.102,1.107,.962,.141,(1.582,1.318))
    for i in [-1,1]:
        with pose(s=(i,1,1)):
            tube(alloy,(.578,2.715,.203),(.848,3.326,.315),.071)
            tube(coal,(.679,2.921,.236),(.84,3.334,.315),.113)
            tube(iron,(.404,2.721,-.401),(.691,3.581,-.439),.095)
    # Canted prow
    with pose((0,3.602,-.022),s=(g,1,g)):
        box(lip,0,-.054,0,1.416,1.314,1.22,.112,(1.513,1.25),(0,-.028),.28)
        box(coal,0,-.221,-.481,1.264,.846,.833,.103,(1.224,1.24),(0,-.076))
        box(iron,0,-.299,-.719,.66,.616,.528,.071,(1.415,.911),(0,-.185))
        box(face,0,-.354,-.772,.505,.493,.491,.065,(1.42,.96),(0,-.22))
        with pose((0,-.332,-1.133),(-24,0,0)):
            grille(0,0,0,.384,.241,3)
        # Load-bearing collars
        for sg in [-1,1]:
            with pose(s=(sg,1,1)):
                box(mid,.581,.277,-.249,.628,.989,1.281,.113,(1.065,.849),(.037,.148),.164)
                if A:
                    box(iron,.62,-.034,-.751,.754,.852,.754,.073,(1.11,1.04),(.055,-.049))
                    box(face,.588,-.007,-.842,.731,.724,.658,.069,(1.093,.998),(.08,-.103))
                    with pose((.627,-.012,-1.222),(-8,0,0)):
                        box(paint,.014,.061,-.023,.619,.128,.043,.016)
                        grille(0,-.126,-.022,.472,.166,2)
                        boltface(0,.036,-.025,.493,.417)
                elif Vp:
                    box(mid,.491,-.177,-.717,.39,.876,.661,.049,(1.766,.916),(.218,-.027))
                    with pose((.622,.047,-1.044),(0,0,-17)):
                        box(face,0,-.064,.022,.367,.684,.246,.041,(1.472,.985))
                        box(coal,.013,.024,-.105,.254,.364,.05,.012)
                        for j in range(3):
                            box(glow,.014,.119-j*.089,-.135,.126,.033,.024)
                else:
                    box(face,.631,-.086,-.749,.605,.752,.597,.076,(1.164,.956),(.029,-.039))
                    with pose((.621,.025,-1.077),(0,0,0)):
                        grille(0,0,-.01,.424,.311,5,-1,not K)
                        box(paint,0,-.228,-.015,.414,.074,.05,.012)
                        boltface(0,.015,.003,.478,.377)
                box(paint,.676,.336,-.577,.635,.164,.935,.046,(1.062,.951),(.006,.055))
                box(face,.694,.522,-.477,.599,.27,.865,.053,(.981,.86),(-.011,.088))
                box(iron,.721,.663,-.317,.401,.082,.506,.038)
                for j in range(3):
                    box(black,.745,.707,-.437+j*.117,.261,.027,.062)
                # Side cowl
                box(coal,.878,-.05,.096,.432,.845,1.196,.096,(1.138,.937),(.051,0))
                box(iron,.859,.159,.301,.389,.943,.617,.074,(1.014,.811),(.091,-.044))
                # Exposed top frame
                tube(steel,(.558,.457,-.685),(.62,.787,-.306),.05)
                tube(iron,(.62,.787,-.306),(.62,.787,.401),.05)
                if K:
                    # Large sloped air inlet lips for the light frame.
                    box(pale,.697,.254,-.954,.678,.156,.376,.029,(.913,.842),(.018,.107))
                    box(paint,.887,-.003,-1.061,.068,.536,.108,.017,(1.31,1.097),(.037,.023))
        # Narrow carapace for Vesper and low pilot cell for Anvil
        dh=-.166 if A else .128 if Vp else .016 if K else .064
        with pose((0,.431+dh,-.736),s=(.95 if Vp else 1.09 if A else 1, .891 if A else 1,1)):
            box(coal,0,.086,.154,.958,.782,.929,.095,(1.08,.96),(0,.179))
            box(glass,0,.159,-.184,.842,.521,.68,.058,(1.13,.796),(0,.139),.15)
            box(iron,0,-.091,-.375,.707,.389,.573,.05,(1.261,1.037),(0,-.066))
            box(lip,0,-.121,-.483,.592,.307,.433,.041,(1.23,.95),(0,-.048))
            box(black,0,-.114,-.69,.447,.154,.103,.017)
            grille(0,-.121,-.744,.382,.118,5,-1,True)
            box(coal,0,.146,-.437,.953,.266,.584,.037,(1.096,.841),(0,.05),.106)
            with pose((0,.163,-.688),(22,0,0)):
                box(black,0,0,0,.802,.199,.089,.02)
                box(glass,0,.004,-.045,.691,.156,.026,.01)
                # optics
                if A:
                    for j in [-1,1]:
                        cyl(steel,j*.171,.009,-.065,.091,.081,'z',12)
                        cyl(black,j*.171,.009,-.011-.099,.074,.032,'z',12)
                        cyl(glow,j*.171,.009,-.127,.051,.016,'z',12)
                elif Vp:
                    box(glow,0,0,-.071,.546,.033,.037)
                    box(glow,0,0,-.078,.064,.154,.046)
                else:
                    box(glow,0,0,-.069,.596,.073,.031,.01,(1.077,1))
                    box(black,.194,.004,-.089,.033,.101,.022)
                    if K: box(black,-.194,.004,-.089,.033,.101,.022)
            # Brow, cheek armour, sensor arrays
            box((paint if not K else face),0,.316,-.195,1.013,.274,1.105,.049,(.781,.846),(0,.193),.196)
            box((face if not K else paint),0,.441,.011,.791,.164,.895,.042,(.771,.81),(0,.137))
            box(lip,0,.521,.158,.461,.063,.518,.023)
            for i in range(3):
                box(black,0,.552,.026+i*.115,.323,.027,.047)
            for i in [-1,1]:
                with pose(s=(i,1,1)):
                    box(face,.428,-.021,-.157,.184,.338,.729,.035,(1.024,1.088),(.047,-.139))
                    cyl(iron,.511,.108,-.071,.199,.113,'x',12)
                    cyl(black,.582,.108,-.071,.133,.054,'x',12)
                    cyl(steel,.612,.108,-.071,.091,.048,'x',10)
                    if Vp or K:
                        box(paint,.457,.376,-.072,.157,.751 if Vp else .472,.314,.039,(.23,.341),(.218 if Vp else .087,.288))
                    elif i==1 and not A:
                        box(iron,.516,.253,-.103,.114,.241,.116,.02)
                        cyl(black,.525,.517,-.093,.021,.493,'y',7)
                        cyl(paint,.525,.756,-.093,.022,.062,'y',7)
    rear()

def rear():
    with pose((0,3.597,.556),s=(g,1,g)):
        box(coal,0,-.001,.145,1.431,1.131,.637,.08,(1.12,1))
        box(lip,0,.216,.188,.81,1.081,.512,.048)
        box(black,0,.185,.449,.719,.898,.173,.061)
        # Vertical radiator blades and rear recognition panel
        box(face,0,.422,.517,.638,.422,.16,.049)
        number(0,.439,.601,serial,.224,coal,True)
        box(paint,0,.275,.606,.423,.044,.029)
        grille(0,-.027,.546,.573,.432,5,1)
        box(iron,0,-.34,.39,.615,.181,.275,.047)
        box(glow,0,-.321,.537,.345,.041,.051,.01)
        box(lip,0,.771,.039,.775,.149,.765,.047,(.911,.86))
        for j in range(5):
            box(iron,0,.852,.251-j*.105,.493,.027,.059)
        for sg,side in [(-1,'L'),(1,'R')]:
            with pose(s=(sg,1,1)):
                # Circular induction turbine, shutters and downward exhaust
                box(iron,.674,.034,.205,.609,1.246,.624,.082,(1.04,1.1))
                box((paint if K else face),.681,.344,.284,.652,.859,.653,.071,(.946,.915),(0,-.143))
                box(paint,.676,.655,.131,.668,.143,.643,.033)
                box(black,.685,.355,.544,.454,.336,.132,.032)
                grille(.689,.355,.615,.363,.235,3,1)
                box(steel,.687,.792,.167,.369,.102,.335,.026)
                for j in range(3): box(black,.686,.847,.077+.093*j,.251,.022,.051)
                with pose((.681,-.176,.489),(12,0,0)):
                    cyl(rubber,0,0,0,.324,.29,'z',14)
                    cyl(lip,0,0,.124,.303,.16,'z',14,.274)
                    cyl(iron,0,0,.207,.239,.065,'z',14)
                    cyl(black,0,0,.241,.216,.04,'z',14)
                    cyl(glow,0,0,.26,.189,.021,'z',14)
                    cyl(coal,0,0,.289,.141,.049,'z',14)
                    cyl(iron,0,0,.319,.086,.036,'z',10)
                    cyl(glow,0,0,.335,.051,.018,'z',10)
                    for n in range(5):
                        with pose(r=(0,0,72*n)):
                            box(iron,.162,0,.285,.113,.021,.036)
                cyl(coal,.688,-.469,.362,.279,.319,'y',10)
                cyl(steel,.688,-.591,.363,.247,.185,'y',10,.23)
                cyl(black,.688,-.678,.36,.227,.057,'y',10)
                cyl(glow,.688,-.71,.36,.164,.037,'y',12)
                socket('Jet'+side,(.688,-.734,.367),'Hull')
                tube(iron,(.381,-.306,.174),(.529,-.615,.287),.08)
                tube(iron,(.869,.254,.209),(1.111,.514,.067),.064)
                # Landing strobes
                box(black,.953,.103,.474,.077,.237,.098,.02)
                box(glow,.957,.112,.533,.044,.119,.018)
                if A:
                    # Heavy extended coolant stacks interrupt the low roofline.
                    cyl(iron,.703,.763,.121,.213,.51,'y',10)
                    cyl(coal,.703,.974,.121,.183,.297,'y',10)
                    cyl(steel,.703,1.07,.121,.201,.12,'y',10)
                    cyl(black,.703,1.136,.121,.159,.025,'y',10)
                    for j in range(3):
                        box(iron,.703,1.15,.122+(j-1)*.065,.274,.025,.027)
                    box(lip,.681,.389,.572,.646,.598,.166,.043)
                    box(paint,.694,.527,.658,.532,.117,.041,.011)
                    grille(.694,.282,.655,.496,.301,5,1,True)
                    box(steel,.959,-.156,.497,.144,.547,.311,.042,(1.046,.881))
                    box(face,.972,-.164,.522,.19,.446,.322,.04)
                elif Vp:
                    # Shrouded upper rear panels with cold-indicator strips.
                    box(lip,.676,.31,.586,.49,.62,.208,.057,(1.27,.684),(0,-.012))
                    box(black,.674,.344,.672,.36,.277,.076,.028)
                    for j in range(3):
                        box(glow,.67,.417-j*.073,.719,.214-.052*j,.028,.031)
                    box(paint,.667,.675,.466,.453,.173,.272,.027,(.868,.946),(0,-.056))
                elif K:
                    box(mid,.689,.709,.23,.464,.493,.423,.066,(.83,.801))
                    grille(.695,.793,.429,.284,.23,4,1,True)
                    box(paint,.692,.949,.211,.254,.056,.238,.014)
                else:
                    tube(steel,(.799,.614,.37),(.799,.77,.556),.032)
                    tube(steel,(.799,.77,.556),(.531,.77,.556),.032)
                    tube(steel,(.531,.77,.556),(.531,.614,.37),.032)

def mantle(sg,side):
    with pose((sg*1.367*g,4.122,.009),s=(sg*g,1,g)):
        box(coal,-.23,-.225,.059,.693,.616,.73,.078)
        cyl(iron,-.075,-.222,.0,.339,.638,'x',12)
        box(mid,.068,-.074,0,.886,.695,1.074,.065,(1.086,1.11))
        if A:
            # Broad bridge with countersunk six iris array.
            box(lip,.098,.16,-.001,.997,1.028,1.583,.077,(1.118,.947),(-.051,.057),.137)
            box(face,.101,.32,.122,1.116,.863,1.385,.087,(.964,.96),(0,.104))
            box(coal,.11,.164,-.483,.959,.647,.724,.068)
            box(iron,.111,.168,-.796,.851,.578,.17,.034)
            for i in range(3):
                for j in range(2):
                    x=i*.27-.16; y=j*.272+.032
                    cyl(black,x,y,-.887,.126,.041,'z',10)
                    cyl(steel,x,y,-.911,.091,.028,'z',10)
                    cyl(coal,x,y,-.924,.069,.021,'z',10)
                    cyl(glow,x,y,-.939,.026,.013,'z',8)
            box(paint,.116,.554,-.414,1.041,.125,.738,.023)
            box(coal,.393,.771,.257,.249,.081,.678,.021)
            for j in range(5):
                box(iron,.39,.814,.062+.105*j,.193,.027,.038)
            box(iron,.414,.492,.895,.186,.364,.081,.026)
            for j in range(3):
                box(glow,.415,.573-j*.099,.933,.092,.029,.029)
            box(coal,.603,.076,.049,.157,.584,1.228,.059)
            box(face,.631,.175,.045,.199,.591,1.082,.044)
            box(paint,.675,.058,.041,.129,.121,1.095,.022)
            with pose((.732,.292,.012),(0,-90,0)):
                with pose(s=(sg,1,1)):
                    number(0,0,-.005,serial,.17,iron)
            box(paint,.11,.773,.163,.213,.032,1.083,.012)
            with pose((.106,.197,.881),(0,180,0)):
                grille(0,-.044,0,.759,.463,5)
            box(iron,.104,.701,.824,.756,.126,.216,.021)
            hatches(.092,.696,.939,.636,.071,6,white)
            socket('Pod'+side,(.104,.157,-.958),'Hull')
        elif K:
            # Swept winglets and slim signal pod
            with pose((.04,.057,0),(0,8,-14)):
                box(face,.01,-.012,0,.97,.827,1.178,.066,(.674,.851),(-.124,.221))
                box(paint,.028,.194,.018,.901,.13,1.21,.034,(.94,.986),(-.035,.038))
                box(lip,.352,-.027,.021,.401,.564,.921,.065,(.87,.799),(.192,.325))
                box(paint,.413,.181,.341,.346,.621,.692,.036,(.267,.431),(.481,.645))
                box(coal,.265,.051,.615,.289,.271,.434,.033)
                grille(.226,.024,.792,.264,.21,3,1)
                box(iron,.022,-.099,-.452,.664,.293,.432,.037)
                grille(.027,-.091,-.675,.466,.179,4,-1,True,True)
                socket('Pod'+side,(0,-.101,-.73),'Hull')
                box(iron,-.054,.419,.177,.303,.065,.521,.018)
                for j in range(3):
                    box(black,-.041,.455,.024+.131*j,.236,.017,.062)
                cyl(iron,-.087,.046,.683,.247,.246,'z',12)
                cyl(black,-.087,.046,.81,.197,.053,'z',12)
                cyl(glow,-.087,.046,.842,.149,.026,'z',12)
                cyl(coal,-.087,.046,.86,.09,.045,'z',10)
                box(paint,-.092,-.227,.661,.398,.086,.099,.014)
        elif Vp:
            # Paired sensor vanes, saturated edge paint and offset nacelle
            box(lip,.043,.178,.038,.676,.83,1.218,.086,(1.035,.71),(-.152,.115))
            box(face,.001,.109,-.096,.881,.764,1.198,.071,(.812,.78),(-.143,.16))
            box(paint,.001,-.031,-.051,.914,.126,1.265,.033)
            box(coal,.057,.051,-.616,.51,.418,.222,.044)
            cyl(steel,.061,.054,-.72,.19,.128,'z',12)
            cyl(black,.06,.055,-.788,.157,.088,'z',12)
            cyl(glow,.062,.056,-.835,.09,.037,'z',12)
            socket('Pod'+side,(.06,.06,-.873),'Hull')
            for ix in range(2):
                with pose((.351-.511*ix,.13,.161+.242*ix),(-4,0,-23+ix*19)):
                    box(iron,0,.436,.048,.387,.98,.816,.049,(.671,.677),(0,.14))
                    box(face,.018,.512,.067,.355,1.106,.779,.045,(.526,.331),(.065,.355))
                    box(paint,.045,.94,.34,.246,.304,.423,.038,(.65,.68),(.051,.106))
                    box(black,.132,.495,.472,.149,.551,.158,.023,(.81,.791),(.024,.075))
                    box(glow,.135,.519,.557,.075,.36,.041,.012,(.81,.781),(.018,.063))
            grille(.037,.084,.632,.444,.165,3,1)
            for j in range(2):
                with pose((.327-.469*j,.415,.379),(-4,0,-23+j*19)):
                    box(iron,.033,.088,-.434,.203,.623,.109,.027,(.74,.972),(.016,.145))
                    box(paint,.038,.095,-.479,.102,.506,.064,.02,(.74,.972),(.016,.121))
        else:
            # Rook: orange cap, curved skirt, front identification block and
            # secondary emitter cluster offset to the top of one shoulder.
            box(lip,.05,.066,-.006,.957,.817,1.421,.066,(.978,.946),(0,.036),.154)
            box(face,.147,-.048,-.022,.849,.716,1.455,.065,(1.043,.955),(-.081,.012),.121)
            box(paint,.025,.312,-.022,1.04,.514,1.416,.069,(.926,.856),(-.066,.121),.171)
            box(face,.016,.518,.059,.909,.221,1.242,.051,(.906,.9),(-.061,.061))
            box(iron,.014,.619,.18,.548,.122,.584,.04)
            for j in range(4):
                box(black,.022,.684,-.031+.122*j,.398,.019,.055)
            box(coal,.513,.074,-.004,.151,.654,1.211,.047)
            box(lip,.567,.096,-.016,.133,.621,1.063,.029)
            box(face,.586,.114,-.018,.136,.512,.989,.039)
            with pose((.651,.14,.015),(0,-90,0)):
                grille(0,.045,-.009,.667,.231,7,-1,True)
                hatches(.026,-.151,-.011,.581,.08,5,coal)
            box(iron,.107,-.086,-.711,.581,.36,.155,.027)
            if sg==1:
                number(.108,-.091,-.797,serial,.223)
            else:
                with pose((.117,-.087,-.776),s=(-1,1,1)):
                    number(0,0,-.02,serial,.222)
            boltface(.107,-.09,-.796,.488,.265)
            # Three top auxiliary projector cells
            box(iron,.018,.235,-.641,.606,.237,.187,.036)
            for i in range(3):
                x=-.164+i*.181
                cyl(black,x,.232,-.742,.079,.053,'z',10)
                cyl(steel,x,.232,-.774,.054,.031,'z',10)
                cyl(coal,x,.232,-.802,.041,.029,'z',8)
            socket('Pod'+side,(.022,.233,-.836),'Hull')
            grille(.102,-.087,.714,.581,.322,3,1)
            box(iron,-.007,.274,.688,.609,.14,.185,.031)
            hatches(-.01,.268,.787,.449,.077,4,white)
        # Reinforced corner light at the back of each pauldron
        if not K:
            z=.586 if Vp else .821 if A else .684
            box(black,.31,-.254,z,.239,.099,.126,.015)
            box(glow,.322,-.254,z+.067,.178,.039,.032)

def arm(sg,side):
    x=1.417*g
    joint('Arm'+side,(sg*x,3.756,.09),'Hull')
    with pose((sg*x,3.756,.09),s=(sg*g,g,g)):
        # Split drives at the shoulders
        bearing(0,-.163,.044,.304,.673)
        box(iron,.008,-.487,.132,.417,.638,.467,.057,(1.125,1.062),(0,-.129))
        box(lip,.112,-.458,.139,.397,.391,.43,.051,(.966,1.047),(0,-.062))
        for i in [-1,1]:
            tube(steel,(i*.187,-.251,-.183),(i*.188,-.807,-.162),.059)
            tube(black,(i*.181,-.169,-.189),(i*.184,-.447,-.173),.086)
        bearing(0,-.814,.072,.281,.598)
        box(coal,0,-.883,-.311,.647,.594,.921,.064,(1.05,1.122))
        box(iron,0,-.865,-.371,.73,.639,.617,.085)
        box((paint if Vp else face),.064,-.827,-.526,.736,.691,.874,.07,(1.09,.894),(.003,-.065))
        box(paint,.088,-.847,-.766,.764,.699,.166,.035,(1.043,.942))
        box(iron,.373,-.837,-.371,.201,.417,.443,.039)
        with pose((.471,-.822,-.377),(0,-90,0)):
            grille(0,0,0,.389,.246,3)
        box(steel,.013,-.488,-.643,.409,.117,.513,.033)
        for j in range(3):
            box(black,0,-.421,-.809+j*.13,.272,.023,.062)
        # Interchangeable emissive arc assemblies
        with pose((0,-.833,-.903)):
            if Vp:
                box(black,0,.005,-.851,.404,.402,1.824,.037)
                for i in [-1,1]:
                    box(face,i*.141,0,-.834,.146,.346,1.76,.029)
                    box(paint,i*.144,.0,-1.196,.165,.351,.157,.017)
                    box(glow,i*.215,.037,-.934,.026,.077,1.31)
                box(iron,0,.0,-1.696,.511,.426,.264,.048)
                box(coal,0,.018,-1.843,.389,.281,.173,.031)
                box(glow,0,.023,-1.94,.249,.072,.041)
                z=-1.985
            elif A:
                cyl(black,0,0,-.225,.414,.631,'z',12)
                cyl(iron,0,0,-.549,.393,.188,'z',12)
                cyl(lip,0,0,-.719,.36,.351,'z',12)
                cyl(paint,0,0,-.716,.375,.132,'z',12)
                cyl(steel,0,0,-.899,.327,.167,'z',12)
                cyl(coal,0,0,-.985,.276,.073,'z',12)
                cyl(glow,0,0,-1.028,.197,.055,'z',12)
                cyl(black,0,0,-1.052,.141,.057,'z',12)
                cyl(glow,0,0,-1.082,.092,.028,'z',12)
                z=-1.111
            elif K:
                box(iron,0,.012,-.296,.638,.412,.84,.044)
                for i in [-1,1]:
                    cyl(black,i*.154,0,-.692,.152,.549,'z',10)
                    cyl(steel,i*.154,0,-.984,.146,.194,'z',10)
                    cyl(coal,i*.154,0,-1.08,.105,.106,'z',10)
                    cyl(glow,i*.154,0,-1.134,.063,.026,'z',10)
                box(paint,0,.187,-.434,.517,.088,.352,.028)
                z=-1.158
            else:
                cyl(black,0,0,-.202,.303,.682,'z',12)
                for i in range(3):
                    cyl(iron,0,0,-.282-.129*i,.31,.064,'z',12)
                cyl(steel,0,0,-.72,.24,.436,'z',12)
                cyl(iron,0,0,-.826,.251,.148,'z',12)
                cyl(paint,0,0,-.96,.279,.173,'z',12)
                cyl(black,0,0,-1.09,.286,.161,'z',12)
                cyl(steel,0,0,-1.17,.215,.061,'z',12)
                cyl(coal,0,0,-1.202,.173,.054,'z',12)
                cyl(glow,0,0,-1.231,.117,.034,'z',12)
                for i in [-1,1]:
                    box(iron,i*.246,.048,-.473,.127,.187,.761,.027)
                z=-1.256
            socket('Muzzle'+side,(0,0,z),'Arm'+side)

def assemble():
    # Bake soft local occlusion into the paint. The mesh remains untextured and
    # can be recoloured without including a single bitmap.
    vertices=[]; faces=[]
    for vs,fs,cs in parts.values():
        n=len(vertices); vertices.extend(vs)
        faces.extend(tuple(i+n for i in f) for f in fs)
    tri=sum(len(f)-2 for f in faces)
    tree=bvhtree.BVHTree.FromPolygons(vertices,faces)
    print('Build',kind, len(vertices),'vertices',tri,'triangles',flush=True)
    print('Dimensions', [tuple(round(op(p[i] for p in vertices),3) for op in (min,max)) for i in range(3)])
    for name,(vs,fs,cs) in parts.items():
        geo=bpy.data.meshes.new(name+'_geo')
        geo.from_pydata([toBl@(v-pos[name]) for v in vs],[],fs)
        geo.update()
        used=sorted(set(slots[c] for c in cs))
        for idx in used:
            geo.materials.append(mats[idx])
        for f,poly in zip(fs,geo.polygons):
            poly.material_index=used.index(slots[cs[f[0]]])
        tint=geo.color_attributes.new(name='Paint',type='BYTE_COLOR',domain='POINT')
        for pt,v,out,c in zip(geo.vertices,vs,tint.data,cs):
            damp=1
            if slots[c]!=3 and '--fast' not in sys.argv:
                norm=toBl.transposed().to_3x3()@pt.normal
                ux=norm.orthogonal().normalized(); uy=norm.cross(ux)
                src=v+norm*.019
                for j in range(10):
                    a=j*2.39996
                    h=sqrt(1-(j+.5)*.1)
                    d=norm*h+(ux*cos(a)+uy*sin(a))*sqrt(1-h*h)
                    distance=tree.ray_cast(src,d,.51)[3]
                    if distance!=None: damp-=.079*(1-distance/.51)
                damp*=1+.069*norm.y
            out.color=(*[v*damp for v in colors[c]],1.)
        obj=bpy.data.objects.new(name+'_Mesh',geo)
        bpy.context.collection.objects.link(obj)
        obj.parent=rig[name]
    bpy.context.view_layer.update()

def studio(k):
    # A neutral cyclorama and three area lights are kept for editing and
    # presentation in Blender. They are absent from the GLB.
    sc=bpy.context.scene
    if not sc.world:
        sc.world=bpy.data.worlds.new('White room')
    w=sc.world
    w.use_nodes=True
    w.node_tree.nodes['Background'].inputs['Color'].default_value=(.46,.61,.86,1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value=.73
    for p,e,color in [((3,4,8),700,(1,.87,.72)),((-4,2,6),320,(.49,.76,1)),((-2,-4,7),920,(.86,.94,1)),((3,-4,5),300,(1,.73,.61))]:
        bpy.ops.object.light_add(type='AREA',location=p)
        lamp=bpy.context.object
        lamp.rotation_euler=(V((0,0,2.5))-V(p)).to_track_quat('-Z','Y').to_euler()
        lamp.data.energy=e
        lamp.data.color=color
        lamp.data.size=4
    bpy.ops.object.camera_add(location=(-4.8,9.5,4.9))
    camera=bpy.context.object
    sc.camera=camera
    camera.data.lens=54
    camera.rotation_euler=(V((0,0,2.47))-camera.location).to_track_quat('-Z','Y').to_euler()
    sc.render.engine='CYCLES'
    sc.cycles.samples=5
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=2
    sc.render.resolution_percentage=100
    sc.render.resolution_x=800;sc.render.resolution_y=800
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    bpy.ops.object.select_all(action='DESELECT')
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.overlay.show_overlays=False
            sp.shading.color_type='VERTEX'
            sp.region_3d.view_perspective='CAMERA'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ART/(k+'.blend')),compress=True)
    if '--preview' in sys.argv:
        for view,p in [('front',(-4.8,9.5,4.9)), ('rear',(4.8,-9.5,5.68))]:
            camera.location=p
            camera.rotation_euler=(V((0,0,2.51))-camera.location).to_track_quat('-Z','Y').to_euler()
            sc.render.filepath=str(ART/(k+'-'+view+'.png'))
            bpy.ops.render.render(write_still=True)

def build(k):
    global tr,kind,parts,pos,rig,K,A,Vp,spread,g,serial
    kind=k
    tr=I.copy()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts=defaultdict(lambda: ([],[],[]))
    pos={};rig={}
    assign_palette(k)
    K=k=='kite'; A=k=='anvil'; Vp=k=='vesper'
    spread,g,serial={'rook':(.586,1,'02'),'kite':(.51,.84,'01'),'anvil':(.664,1.149,'03'),'vesper':(.549,.93,'04')}[k]
    waist()
    for sg,side in [(-1,'L'),(1,'R')]:
        leg(side,sg)
    torso()
    for sg,side in [(-1,'L'),(1,'R')]:
        mantle(sg,side)
    for sg,side in [(-1,'L'),(1,'R')]:
        arm(sg,side)
    assemble()
    bpy.ops.export_scene.gltf(filepath=str(DEST/(kind+'.glb')),export_format='GLB',export_yup=True,export_animations=False,export_vertex_color='MATERIAL',export_cameras=False,export_lights=False)
    studio(k)
    print('Built', k, flush=True)

if __name__=='__main__':
    chassis=['rook','kite','anvil','vesper']
    for k in [name for name in chassis if name in sys.argv] or chassis:
        build(k)
