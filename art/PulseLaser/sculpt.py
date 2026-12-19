"""PL-01. Original, inert hard-surface prop for Blender 4.5.
Build from this directory or from the project root. No external assets required.
"""
import bpy, bmesh, math, sys
from pathlib import Path
from math import pi, sin, cos, radians
from mathutils import Vector, Matrix
from collections import defaultdict

HERE=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.name="PL-01  |  Pulse Laser"
sc.unit_settings.system='NONE'
bpy.context.preferences.filepaths.save_version=0
def collection(name,parent=None):
    col=bpy.data.collections.new(name)
    (parent or sc.collection).children.link(col)
    return col
shell=collection('PL-01   /   Model')
studio=collection('Studio   /   Lights and cameras')
parts=[]
matlib=[]
def linear(h):
    rgb=bytes.fromhex(h)
    return tuple((v/255/12.92 if v<=10 else ((v/255+.055)/1.055)**2.4) for v in rgb)+(1,)
def material(name,h,metal,rough,power=0):
    m=bpy.data.materials.new(name)
    matlib.append(m)
    m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF")
    m.diffuse_color=linear(h)
    bs.inputs['Base Color'].default_value=m.diffuse_color
    bs.inputs['Metallic'].default_value=metal
    bs.inputs['Roughness'].default_value=rough
    if power:
        bs.inputs['Emission Color'].default_value=linear(h)
        bs.inputs['Emission Strength'].default_value=power
    else:
        bs.inputs['Coat Weight'].default_value=.18 if metal<.6 else .08
        bs.inputs['Coat Roughness'].default_value=.23
    return m
ice=material('01  Ceramic  /  glacier','d9e6ec',.28,.28)
porcelain=material('02  Ceramic  /  milk','f3f8f7',.18,.32)
blue=material('03  Cobalt lacquer','214c92',.41,.24)
navy=material('04  Deep ocean lacquer','132b50',.49,.33)
graphite=material('05  Carbon','182433',.66,.37)
pit=material('06  Cavities','09111b',.23,.56)
alloy=material('07  Titanium','778b9b',.86,.26)
steel=material('08  Polished edge','c2d7de',.91,.21)
gasket=material('09  Elastomer','121a24',.06,.59)
ochre=material('10  Amber enamel','ff8b29',.33,.26)
bronze=material('11  Warm metal','bf6934',.8,.29)
light=material('12  Signal  /  glacial cyan','49dfff',.15,.2,3.5)
hot=material('13  Prism  /  core','e7faff',.22,.23,6)
violet=material('14  Iris  /  violet','7054fe',.28,.24,1.75)
ink=material('15  Stencil','112a49',.25,.46)
def section(label):
    global col
    col=collection(label,shell)
    parts.append(col)
def mesh(name,verts,faces,m,bevel=0,segments=2,smooth=False):
    me=bpy.data.meshes.new(name)
    me.from_pydata(verts,[],faces)
    me.update()
    bm=bmesh.new();bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(me);bm.free()
    obj=bpy.data.objects.new(name,me)
    col.objects.link(obj)
    me.materials.append(m)
    if smooth:
        for p in me.polygons:p.use_smooth=True
        me.set_sharp_from_angle(angle=radians(36))
    if bevel:
        mod=obj.modifiers.new("Edge highlights",'BEVEL')
        mod.width=bevel
        mod.segments=segments
        mod.limit_method='ANGLE'
        mod.angle_limit=radians(32)
        mod.harden_normals=True
        mod.use_clamp_overlap=True
        wn=obj.modifiers.new('Face weighting','WEIGHTED_NORMAL')
        wn.keep_sharp=True
    return obj
def extrusion(name,outline,center,depth,m,ax='Y',b=0,seg=2):
    n=len(outline)
    def remap(u,v,d):
        return (u,d,v) if ax=='Y' else (d,u,v) if ax=='X' else (u,v,d)
    pts=[remap(u,v,sign*depth/2) for sign in [-1,1] for u,v in outline]
    fs=[tuple(range(n)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    o=mesh(name,pts,fs,m,b,seg);o.location=center;return o
def panel(name,outline,y,depth,m,b=.02):
    cx=(min(p[0] for p in outline)+max(p[0] for p in outline))/2
    cz=(min(p[1] for p in outline)+max(p[1] for p in outline))/2
    return extrusion(name,[(x-cx,z-cz) for x,z in outline],(cx,y,cz),depth,m,'Y',b,3)
def chamfer(w,h,cut):
    a=w*.5;b=h*.5;c=min(cut,a*.95,b*.95)
    if c<1e-6:return [(-a,-b),(a,-b),(a,b),(-a,b)]
    return [(-a+c,-b),(a-c,-b),(a,-b+c),(a,b-c),(a-c,b),(-a+c,b),(-a,b-c),(-a,-b+c)]
def box(name,p,size,m,b=.012,cut=0,ax='X',rot=None):
    x,y,z=size
    q=(y,z,x) if ax=='X' else (x,z,y) if ax=='Y' else (x,y,z)
    o=extrusion(name,chamfer(q[0],q[1],cut),p,q[2],m,ax,b,3 if b>=.025 else 2)
    if rot:o.rotation_euler=rot
    return o
def revolve(name,steps,m,y=0,z=0,n=48,loop=False,phase=0,b=0):
    # Cross section of a decorative surface of revolution, along local X.
    cx=(min(p[0] for p in steps)+max(p[0] for p in steps))*.5
    vs=[(x-cx,r*cos(phase+i*2*pi/n),r*sin(phase+i*2*pi/n)) for x,r in steps for i in range(n)]
    faces=[]
    for j in range(len(steps) if loop else len(steps)-1):
        k=(j+1)%len(steps)
        for i in range(n):
            h=(i+1)%n
            faces.append((j*n+i,j*n+h,k*n+h,k*n+i))
    if not loop:
        faces.extend([tuple(range(n)),tuple(range(len(vs)-n,len(vs)))])
    o=mesh(name,vs,faces,m,b,2,n>=20)
    o.location=(cx,y,z)
    return o
def disc(name,x0,x1,r,m,b=.008,n=48,y=0,z=0):
    return revolve(name,[(x0,r),(x1,r)],m,y,z,n,b=b)
def washer(name,x0,x1,outer,inner,m,b=.01,n=64):
    return revolve(name,[(x0,inner),(x0,outer),(x1,outer),(x1,inner)],m,n=n,loop=True,b=b)
def dial(name,x,y,z,r,m,axis='Y',n=12,depth=.026):
    o=disc(name,-depth*.5,depth*.5,r,m,min(depth*.23,.006),n)
    o.location=(x,y,z)
    if axis=='Y':o.rotation_euler.z=pi*.5
    if axis=='Z':o.rotation_euler.y=pi*.5
    return o
def inset(x,y,z,r=.038,ax='Y'):
    d=1 if y>=0 else -1
    if ax=='Z':d=1 if z>0 else -1
    if ax=='X':d=1 if x>0 else -1
    v=Vector((1,0,0) if ax=='X' else (0,1,0) if ax=='Y' else (0,0,1))*d
    pos=Vector((x,y,z))
    dial('Inset • seat',*pos,r,pit,ax,16,.012)
    dial('Inset • stud',*(pos+v*.007),r*.72,alloy,ax,12,.013)
    dial('Inset • hex',*(pos+v*.014),r*.36,graphite,ax,6,.005)
def radial(name,x,rad,angle,sizes,m,b=.006):
    o=box(name,(x,rad*cos(angle),rad*sin(angle)),sizes,m,b)
    o.rotation_euler.x=angle
    return o
def lead(name,points,r,m):
    cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D'
    cu.resolution_u=10;cu.bevel_depth=r;cu.bevel_resolution=2;cu.use_fill_caps=True
    s=cu.splines.new('BEZIER');s.bezier_points.add(len(points)-1)
    for p,q in zip(s.bezier_points,points):
        p.co=q;p.handle_left_type='AUTO';p.handle_right_type='AUTO'
    cu.materials.append(m);o=bpy.data.objects.new(name,cu);col.objects.link(o);return o
def decal_bar(p,dim,m,angle=0):
    return box('Ink • register',p,dim,m,.001,rot=(0,angle,0))
def stencil(x,y,z,sz):
    # A small custom PL / 01 work mark drawn as raised strokes.
    lines={'P':[(0,0,0,1),(0,1,.6,1),(.6,1,.6,.52),(.6,.52,0,.52)],
     'L':[(0,1,0,0),(0,0,.6,0)],'0':[(0,0,0,1),(0,1,.6,1),(.6,1,.6,0),(.6,0,0,0)],
     '1':[(.38,0,.38,1),(.38,1,.1,.78)],'-':[(.06,.53,.47,.53)]}
    for char in 'PL-01':
        for u,v,a,b in lines[char]:
            length=math.hypot(a-u,b-v)*sz
            decal_bar((x+sz*(a+u)/2,y,z+sz*(b+v)/2),(length+sz*.107,.005,sz*.128),ink,-math.atan2(b-v,a-u))
        x+=.73*sz if char=='-' else .93*sz

section('01   /   Prism')
# The front is a deliberately solid luminous jewel.
disc('Tip • sapphire',-4.46,-4.34,.105,navy,.012)
disc('Tip • trim',-4.477,-4.443,.089,steel,.005)
disc('Tip • iris',-4.481,-4.476,.072,violet,.001)
disc('Tip • core',-4.485,-4.480,.048,hot,.001)
revolve('Tapered prism',[(-4.39,.1),(-4.31,.119),(-3.39,.127),(-3.28,.161),(-3.22,.161)],graphite,b=.008)
for x,r,m in [(-4.285,.122,alloy),(-4.21,.123,blue),(-3.42,.139,steel),(-3.36,.148,blue)]:
    disc('Prism seal',x,x+.042,r,m,.006)
for j in range(4):
    a=pi/4+j*pi/2
    radial('Prism • inlay',-3.835,.123,a,(.658,.012,.024),alloy,.004)
disc('Nose • blue step',-3.287,-3.099,.181,blue,.018)
disc('Nose • index',-3.217,-3.184,.186,light,.004)
disc('Nose • polished step',-3.123,-2.957,.217,steel,.014)
revolve('Nose • porcelain',[(-3.037,.213),(-2.958,.239),(-1.89,.258),(-1.754,.28),(-1.603,.28)],ice,n=64,b=.009)
for x,r in [(-2.925,.243),(-1.87,.264)]:
    disc('Nose • lacquer ring',x,x+.023,r,navy,.003)
for i in range(4):
    a=pi/4+pi/2*i
    radial('Nose • tracer',-2.375,.247,a,(.87,.017,.026),blue,.005)
disc('Stem • dark seat',-1.694,-1.325,.309,navy,.021)
disc('Stem • light band',-1.638,-1.56,.318,light,.007)
disc('Stem • guard',-1.552,-1.39,.36,alloy,.014)

section('02   /   Crown')
disc('Crown • foundation',-1.4,-.434,.613,graphite,.036,64)
washer('Crown • central inset',-1.454,-1.39,.518,.354,gasket,.013)
washer('Crown • signal',-1.469,-1.449,.453,.404,light,.007)
washer('Crown • steel lip',-1.48,-1.389,.571,.504,steel,.014)
washer('Crown • porcelain shoulder',-1.427,-1.258,.677,.562,ice,.026)
disc('Crown • cobalt',-1.31,-.896,.731,blue,.041,64)
disc('Crown • front edge',-1.297,-1.248,.732,alloy,.008,64)
disc('Crown • landing',-1.231,-.931,.727,navy,.011,64)
for j in range(44):
    a=(j+.5)*2*pi/44
    radial('Crown • reeding',-1.078,.744,a,(.266,.058,.061),alloy if j%11 else steel,.008)
disc('Crown • aft edge',-.934,-.865,.758,steel,.011,64)
disc('Crown • mooring',-.864,-.741,.746,graphite,.009,64)
disc('Crown • inset',-.781,-.661,.718,bronze,.011,64)
disc('Crown • rear plate',-.701,-.46,.79,ice,.028,16)
for j in range(8):
    a=(j+.5)*pi/4
    inset(-1.432,.622*cos(a),.622*sin(a),.029,'X')
for j in range(4):
    a=pi*j*.5+pi*.25
    radial('Crown • clamp',-.622,.8,a,(.34,.125,.235),navy,.022)
    radial('Crown • clamp index',-.646,.866,a,(.105,.008,.143),ochre,.003)
disc('Crown • break',-.484,-.362,.714,gasket,.016,32)

section('03   /   Backbone')
box('Backbone', (1.28,0,.031),(3.52,1.28,1.37),graphite,.053,.24)
box('Forward bulkhead',(-.16,0,.055),(.48,1.44,1.48),navy,.045,.3)
box('Box • isolator',(.119,0,.06),(.08,1.5,1.49),alloy,.014,.283)
box('Upper channel', (1.44,0,.66),(3.18,1.04,.375),gasket,.031,.126)
box('Ventral keel',(1.28,0,-.682),(3.1,.85,.27),navy,.042,.074)
for i in range(12):
    x=.011+i*.235
    box('Belly • vane',(x,0,-.828),(.126,.68,.056),alloy,.011,.02,'Z')
for s in [-1,1]:
    box('Lateral frame',(1.48,s*.693,.03),(2.875,.236,1.29),navy,.046,.17,'Y')
    for z in [-.49,.495]:
        box('Lateral edging',(1.43,s*.792,z),(2.61,.115,.117),alloy,.016)
        box('Lateral shadow',(1.43,s*.849,z),(2.42,.024,.048),pit,.006)
    for i in range(7):
        box('Leaf',(i*.082-.422,s*.685,-.12),(.049,.105,.615),alloy,.007,.022,'Y')
    dial('Temple ring',-.314,s*.735,.154,.227,graphite,'Y',32,.093)
    dial('Temple boss',-.314,s*.801,.154,.185,steel,'Y',32,.068)
    dial('Temple • inset',-.314,s*.84,.154,.15,blue,'Y',24,.036)
    dial('Temple • light',-.314,s*.864,.154,.085,light,'Y',12,.016)
    box('Temple • tick',(-.315,s*.874,.154),(.097,.01,.037),hot,.003)

section('04   /   Shoulder panels')
for s in [-1,1]:
    panel('Cheek • isolator',[(.055,-.41),(.055,.383),(.28,.635),(1.923,.635),(1.923,-.22),(1.596,-.56),(.26,-.56)],s*.828,.177,graphite,.043)
    panel('Cheek • shell',[(.105,-.353),(.105,.368),(.31,.59),(1.851,.59),(1.851,-.187),(1.533,-.496),(.254,-.496)],s*.938,.112,ice,.032)
    panel('Cheek • cobalt lip',[(.113,-.34),(.113,.322),(.274,.515),(.346,.515),(.346,-.479),(.251,-.479)],s*.997,.023,blue,.008)
    panel('Cheek • recessed seam',[(.48,.336),(.53,.389),(1.723,.389),(1.681,.336)],s*.995,.011,navy,.002)
    panel('Cheek • status strip',[(.555,.348),(.581,.378),(1.168,.378),(1.14,.348)],s*1.002,.008,light,.001)
    for x,z in [(.432,.486),(1.733,.484),(.435,-.38),(1.557,-.29)]:
        inset(x,s*.996,z,.034)
    for i in range(3):
        decal_bar((.54+i*.098,s*.996,-.334),(.051,.007,.104),ochre,-.35)
    decal_bar((1.201,s*.996,-.354),(.38,.006,.016),alloy)
    for j in range(6):
        decal_bar((1.075+j*.049,s*.997,-.315),(.019,.007,.048),ink)
    if s<0:stencil(.561,-.995,-.129,.226)
    else:
        for j in range(6):
            box('Reverse side • shield detail',(.628+j*.161,.999,.007),(.075,.017,.342),navy,.005,.021,'Y',(0,.28,0))
    panel('Aft • base',[(1.87,-.471),(1.87,.508),(2.029,.665),(2.752,.665),(3.052,.37),(3.052,-.297),(2.836,-.537),(1.996,-.537)],s*.784,.287,graphite,.036)
    panel('Aft • armor',[(1.93,-.416),(1.93,.488),(2.043,.608),(2.71,.608),(2.975,.348),(2.975,-.267),(2.784,-.479),(2.032,-.479)],s*.923,.16,porcelain,.044)
    panel('Aft • reveal',[(2.07,-.249),(2.07,.276),(2.176,.382),(2.72,.382),(2.815,.27),(2.815,-.175),(2.707,-.29),(2.12,-.29)],s*1.005,.036,pit,.016)
    for j in range(5):
        x=2.182+j*.128
        box('Aft • louvers',(x,s*1.032,.043),(.06,.061,.481),blue,.008,.022,'Y',(0,.128,0))
        box('Aft • slit',(x+.043,s*1.026,.069),(.014,.016,.389),light if j in (1,2,3) else alloy,.003,0,'Y',(0,.128,0))
    for x,z in [(2.06,.464),(2.807,-.304)]:
        inset(x,s*1.006,z,.032)
    box('Shoulder • crest',(1.166,s*.618,.655),(2.186,.252,.225),ice,.03,.065)
    for x in [.251,1.564,2.01]:
        inset(x,s*.624,.77,.033,'Z')

section('05   /   Dorsal ridge')
box('Saddle • deck',(.438,0,.844),(1.173,.936,.115),blue,.022,.12,'Z')
for s in [-1,1]:
    box('Saddle • silver edge',(.439,s*.431,.888),(.926,.075,.062),steel,.01,.015,'Z')
    for x in [.072,.834]:
        box('Bridge • foot',(x,s*.201,.915),(.255,.23,.117),alloy,.017,.024,'Z')
        inset(x,s*.355,.904,.038,'Z')
    panel('Bridge • raised arch',[(-.025,.936),(.012,1.199),(.121,1.383),(.287,1.459),(.584,1.459),(.77,1.378),(.892,1.2),(.928,.936),(.759,.936),(.731,1.158),(.644,1.254),(.554,1.292),(.315,1.292),(.234,1.255),(.16,1.139),(.138,.936)],s*.196,.128,navy,.025)
    panel('Bridge • bright edge',[(.021,1.011),(.052,1.199),(.151,1.345),(.292,1.415),(.572,1.415),(.741,1.344),(.845,1.19),(.87,1.011),(.815,1.011),(.791,1.176),(.704,1.309),(.558,1.363),(.3,1.363),(.188,1.307),(.106,1.178),(.081,1.011)],s*.261,.014,ice,.005)
    decal_bar((.431,s*.273,1.385),(.11,.015,.057),ochre)
box('Bridge • tie',(.43,0,1.373),(.246,.391,.156),navy,.02,.03,'Y')
box('Bridge • register',(.43,0,1.455),(.113,.197,.014),ochre,.003,.013,'Z')
box('Canopy • foot',(1.994,0,.86),(1.85,.93,.153),alloy,.026,.113,'Z')
panel('Canopy • step',[(1.095,.899),(1.095,.968),(1.385,1.232),(2.525,1.232),(2.871,1.078),(2.871,.899)],0,.812,ice,.036)
box('Canopy • recess',(1.967,0,1.229),(1.04,.675,.032),navy,.01,.069,'Z')
for i in range(7):
    x=1.561+.135*i
    box('Canopy • fluting',(x,0,1.252),(.071,.554,.033),alloy,.008,.022,'Z')
for s in [-1,1]:
    panel('Canopy • pinstripe',[(1.314,.985),(1.395,1.06),(2.578,1.06),(2.733,.985)],.407*s,.016,blue,.004)
    for j in range(3):
        decal_bar((1.457+j*.109,.418*s,1.026),(.055,.007,.037),light)
    box('Upper return',(2.612,s*.608,.666),(.589,.236,.157),blue,.019,.055)

section('06   /   Tail')
box('Return • chamfer',(3.047,0,.025),(.247,1.423,1.314),navy,.043,.264)
box('Return • collar',(3.196,0,.036),(.119,1.244,1.107),alloy,.017,.215)
box('Return • inset',(3.292,0,.056),(.098,1.082,.935),pit,.017,.225)
box('Return • house',(3.776,0,.071),(.972,.971,.86),graphite,.041,.16)
box('Return • inlay',(3.784,0,.473),(.938,.527,.133),blue,.02,.043,'Z')
box('Return • index',(3.747,0,.547),(.604,.058,.026),light,.005)
for s in [-1,1]:
    for j in range(3):
        z=.072+(j-1)*.232
        box('Return • rail',(3.795,s*.492,z),(.936,.121,.106),steel if j!=1 else blue,.021,.039,'Y')
    for j in range(3):
        box('Return • tick',(3.548+j*.083,s*.555,.068),(.044,.01,.067),ochre,.002,0,'Y',(0,-.21,0))
box('Endpiece • gasket',(4.238,0,.071),(.084,1.016,.959),gasket,.016,.197)
box('Endpiece • frame',(4.345,0,.071),(.166,1.062,1.018),ice,.035,.204)
box('Endpiece • plate',(4.424,0,.071),(.058,.914,.87),navy,.017,.172)
box('Endpiece • pad',(4.458,0,.071),(.043,.693,.628),pit,.013,.145)
for j in range(3):
    box('Endpiece • groove',(4.483,0,.071+.138*(j-1)),(.027,.528,.064),alloy,.007,.026)
    box('Endpiece • light',(4.499,0,.071+.138*(j-1)),(.011,.406,.026),light if j==1 else blue,.003,.01)
for y in [-.307,.307]:
    for z in [-.238,.378]:inset(4.458,y,z,.038,'X')

section('07   /   Ventral trims')
box('Belly • leading plate',(.041,0,-.709),(.495,1.17,.207),graphite,.03,.089)
box('Belly • skeg',(2.658,0,-.726),(.744,1.026,.226),graphite,.026,.068)
for s in [-1,1]:
    box('Belly • cheek',(.17,s*.714,-.606),(.451,.325,.267),alloy,.022,.077,'Y')
    box('Belly • cheek cap',(.092,s*.877,-.605),(.173,.077,.158),navy,.013,.034,'Y')
    inset(.092,s*.921,-.605,.049)
    box('Belly • rear land',(2.752,s*.645,-.633),(.462,.415,.327),blue,.023,.115,'Y')
    inset(2.784,s*.853,-.65,.053)
    for x in [.396,2.478]:
        disc('Loop • ferrule',x-.097,x+.097,.106,graphite,.012,24,s*.828,-.676)
        disc('Loop • warm band',x-.032,x+.045,.115,bronze,.01,24,s*.828,-.676)
    lead('Side ribbon',[(.453,s*.828,-.676),(.593,s*.828,-.676),(1.18,s*.904,-.927),(1.63,s*.93,-.946),(2.263,s*.828,-.677),(2.452,s*.828,-.676)],.061,gasket)
    lead('Side ribbon • thread',[(.453,s*.876,-.676),(.593,s*.876,-.676),(1.18,s*.953,-.927),(1.63,s*.979,-.946),(2.263,s*.876,-.677),(2.452,s*.876,-.676)],.019,alloy)
    for j in range(2):
        box('Skeg • warning',(2.335+j*.107,s*.345,-.844),(.062,.149,.017),ochre,.003,.008,'Z')
box('Belly • inset',(2.714,0,-.843),(.44,.49,.038),pit,.009,.049,'Z')
for i in range(3):box('Belly • cut',(2.593+i*.125,0,-.864),(.051,.352,.023),alloy,.006)


# Preserve the editable solids in Blender. Bake only the exchange copy, grouped
# by assembly with separate surfaces. The inspection viewer uses these groups.
def export():
    stage=collection('Exchange copy')
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    objs=[]
    bounds=[]
    for section in parts:
        vs=[];fs=[];indices=[];normals=[];surfaces=[]
        for obj in section.objects:
            ob=obj.evaluated_get(dg)
            me=ob.to_mesh(preserve_all_data_layers=False,depsgraph=dg)
            me.calc_loop_triangles()
            base=len(vs)
            tr=ob.matrix_world
            rot=tr.to_3x3().inverted().transposed()
            vs.extend([tr@v.co for v in me.vertices])
            for f in me.loop_triangles:
                ix=[base+i for i in f.vertices]
                a,b,c=[vs[i] for i in ix]
                if (b-a).cross(c-a).length<1e-11:continue
                mat=me.materials[f.material_index]
                if mat not in surfaces:surfaces.append(mat)
                indices.append(surfaces.index(mat))
                fs.append(ix)
                for i in f.loops:
                    normal=rot@me.corner_normals[i].vector
                    if normal.length<.1:normal=(b-a).cross(c-a)
                    normals.append(tuple(normal.normalized()))
            ob.to_mesh_clear()
        bounds.extend(vs)
        me=bpy.data.meshes.new(section.name.strip())
        me.from_pydata(vs,[],fs)
        for m in surfaces:me.materials.append(m)
        me.polygons.foreach_set('material_index',indices)
        me.polygons.foreach_set('use_smooth',[True]*len(indices))
        me.update()
        me.normals_split_custom_set(normals)
        temp=bpy.data.objects.new(me.name,me)
        stage.objects.link(temp)
        objs.append(temp)
        print(section.name,len(fs),'tris')
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]
    bpy.ops.export_scene.gltf(filepath=str(HERE/'PulseLaser.glb'),export_format='GLB',use_selection=True,export_yup=True,export_animations=False,export_cameras=False,export_lights=False,export_texcoords=False,export_normals=True)
    for o in objs:
        data=o.data
        bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.meshes.remove(data)
    bpy.data.collections.remove(stage)
    return bounds
cloud=export()

# Very subtle, object-space roughness variation for large studio reflections.
# The exchange copy keeps the corresponding constant PBR surface value.
def finish(m,scale,spread):
    nt=m.node_tree;bs=nt.nodes.get("Principled BSDF")
    tex=nt.nodes.new("ShaderNodeTexCoord");tex.location=(-975,240)
    noise=nt.nodes.new("ShaderNodeTexNoise");noise.location=(-765,215)
    noise.inputs['Scale'].default_value=scale
    noise.inputs['Detail'].default_value=2.3
    noise.inputs['Roughness'].default_value=.48
    nt.links.new(tex.outputs['Object'],noise.inputs['Vector'])
    levels=nt.nodes.new("ShaderNodeMapRange");levels.location=(-507,208)
    r=bs.inputs['Roughness'].default_value
    levels.inputs['To Min'].default_value=r-spread
    levels.inputs['To Max'].default_value=r+spread
    nt.links.new(noise.outputs['Fac'],levels.inputs['Value'])
    nt.links.new(levels.outputs[0],bs.inputs['Roughness'])
for m in [ice,porcelain,blue,navy]:finish(m,39,.069)
for m in [alloy,steel,graphite,bronze]:finish(m,54,.112)
if '--mesh-only' in sys.argv:sys.exit(0)


# Studio and saved presentation cameras
sc.world=bpy.data.worlds.new('Studio sky')
sc.world.use_nodes=True
bg=sc.world.node_tree.nodes['Background']
bg.inputs[0].default_value=linear('879eb9'); bg.inputs[1].default_value=.49
col=studio
ground=material('Studio • slate','202c3f',.13,.54)
deck=box('Studio surface',(0,0,-1.426),(100,100,.06),ground,0)
deck.hide_set(True)
def aim(obj,at=(0,0,0)):
    obj.rotation_euler=(Vector(at)-obj.location).to_track_quat('-Z','Y').to_euler()
def softbox(name,p,target,w,h,color,watts):
    src=bpy.data.lights.new(name,'AREA')
    src.shape='RECTANGLE';src.size=w;src.size_y=h
    src.energy=watts;src.color=linear(color)[:3]
    obj=bpy.data.objects.new(name,src);studio.objects.link(obj);obj.location=p;aim(obj,target)
    return obj
softbox('Softbox • overhead',(-3,-3.5,7.1),(.1,0,0),7,3.5,'fff8ee',765)
softbox('Softbox • leading edge',(-6,2.9,2.3),(-1.75,0,0),4.1,1.9,'c1ddff',545)
softbox('Softbox • reflection',(1,-6.1,1.3),(1.7,0,0),6.5,1.9,'bfdbf7',325)
softbox('Softbox • contour',(3.5,4.6,4.6),(1.3,0,0),6.3,1.45,'8ac6ff',1050)
softbox('Softbox • warm detail',(5.5,-.4,3.7),(2,0,0),2.25,2.25,'ffe2bf',386)
def cam(label,p,frame=.846):
    data=bpy.data.cameras.new(label);data.type='ORTHO';data.lens=55
    obj=bpy.data.objects.new(label,data);studio.objects.link(obj)
    v=Vector(p).normalized()
    obj.location=v*16;aim(obj)
    r=obj.rotation_euler.to_matrix()
    x,y=[r@a for a in [Vector((1,0,0)),Vector((0,1,0))]]
    ux=[x.dot(pt) for pt in cloud];uy=[y.dot(pt) for pt in cloud]
    obj.location+=x*(max(ux)+min(ux))/2+y*((max(uy)+min(uy))/2-.045)
    data.ortho_scale=max((max(ux)-min(ux))/frame,(max(uy)-min(uy))*5/3/.813)
    data.passepartout_alpha=1
    return obj
hero=cam('01   /   Three-quarter',(-7.85,-10.9,5.22),.85)
reverse=cam('02   /   Rear', (8.5,10,5.4))
side=cam('03   /   Profile', (0,-1,0))
sc.camera=hero
# One transform for the model, one local pivot per group.
def pivot(name,pos,collection):
    obj=bpy.data.objects.new(name,None)
    obj.empty_display_type='PLAIN_AXES';obj.empty_display_size=.24
    obj.location=pos;collection.objects.link(obj)
    return obj
root=pivot('PL-01   /   Pulse Laser',(0,0,0),shell)
for group,pos in zip(parts,[(-1.4,0,0),(-.47,0,0),(0,0,0),(1.52,0,0),(1.4,0,.81),(2.995,0,.071),(1.51,0,-.73)]):
    control=pivot(group.name+'   /   Pivot',pos,group)
    control.parent=root
    for part in group.objects:
        if part==control:continue
        part.parent=control
        part.matrix_parent_inverse=Matrix.Translation(-Vector(pos))
sc.render.engine='CYCLES'
def device():
    prefs=bpy.context.preferences.addons['cycles'].preferences
    for name in ['OPTIX','CUDA','HIP','ONEAPI','METAL']:
        try:
            prefs.compute_device_type=name
            prefs.get_devices()
            if not any(d.type==name for d in prefs.devices):continue
            for d in prefs.devices:d.use=(d.type==name)
            sc.cycles.device='GPU'
            print('Using',name);return
        except TypeError:continue
    sc.cycles.device='CPU'
device()
sc.cycles.use_denoising=True;sc.cycles.max_bounces=6
sc.cycles.samples=48;sc.cycles.adaptive_threshold=.025
sc.render.resolution_x=2000;sc.render.resolution_y=1200;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.render.filepath='//PulseLaser.png'
bpy.context.view_layer.update()
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.overlay.show_overlays=False
            sp.shading.type='SOLID';sp.shading.light='STUDIO';sp.shading.color_type='MATERIAL'
            sp.shading.show_cavity=True;sp.shading.cavity_type='WORLD'
            sp.shading.curvature_ridge_factor=.8;sp.shading.curvature_valley_factor=1.3
            sp.region_3d.view_location=(0,0,0)
            sp.region_3d.view_distance=8.1
            sp.region_3d.view_rotation=hero.rotation_euler.to_quaternion()
            sp.region_3d.view_perspective='CAMERA'
            sp.region_3d.view_camera_zoom=10.
bpy.ops.object.select_all(action='DESELECT')
if '--save-only' in sys.argv:
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'PulseLaser.blend'),compress=True)
    sys.exit(0)
if '--preview' in sys.argv:
    sc.render.resolution_percentage=55;sc.cycles.samples=10
else:
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'PulseLaser.blend'),compress=True)
def render(camera,file):
    sc.camera=camera
    sc.render.filepath=str(HERE/file)
    bpy.ops.render.render(write_still=True)
render(hero,'Preview.png' if '--preview' in sys.argv else 'PulseLaser.png')
render(reverse,'PreviewBack.png' if '--preview' in sys.argv else 'PulseLaser_Rear.png')
