"""KX-30   /   Original hard surface scout, authored for Blender 4.5 LTS. Run in a fresh background session."""
import bpy, bmesh, math, sys
from pathlib import Path
from math import pi, sin, cos, radians
from mathutils import Vector, Matrix


HERE=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.name="KX-30  |  Light walker"
sc.unit_settings.system='NONE'
bpy.context.preferences.filepaths.save_version=0
def collection(name,parent=None):
    col=bpy.data.collections.new(name)
    (parent or sc.collection).children.link(col)
    return col
shell=collection('KX-30 | Model')
studio=collection('Studio')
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
def revolve(name,steps,m,y=0,z=0,n=32,loop=False,phase=0,b=0):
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
    o=mesh(name,vs,faces,m,b,2,n>=16)
    o.location=(cx,y,z)
    return o
def disc(name,x0,x1,r,m,b=.008,n=32,y=0,z=0):
    return revolve(name,[(x0,r),(x1,r)],m,y,z,n,b=b)
def washer(name,x0,x1,outer,inner,m,b=.01,n=40):
    return revolve(name,[(x0,inner),(x0,outer),(x1,outer),(x1,inner)],m,n=n,loop=True,b=b)
def dial(name,x,y,z,r,m,axis='Y',n=12,depth=.026):
    o=disc(name,-depth*.5,depth*.5,r,m,min(depth*.23,.006),n)
    o.location=(x,y,z)
    if axis=='Y':o.rotation_euler.z=pi*.5
    if axis=='Z':o.rotation_euler.y=pi*.5
    return o
def lead(name,points,r,m):
    cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D'
    cu.resolution_u=6;cu.bevel_depth=r;cu.bevel_resolution=2;cu.use_fill_caps=True
    s=cu.splines.new('BEZIER');s.bezier_points.add(len(points)-1)
    for p,q in zip(s.bezier_points,points):
        p.co=q;p.handle_left_type='AUTO';p.handle_right_type='AUTO'
    cu.materials.append(m);o=bpy.data.objects.new(name,cu);col.objects.link(o);return o


amber=material('01   /   Cinder orange','d96319',.46,.33)
sun=material('02   /   Marigold','ff9628',.36,.31)
red=material('03   /   Red oxide','873018',.53,.37)
cream=material('04   /   Warm ivory','eee5cd',.33,.32)
tin=material('05   /   Ceramic grey','98a2a0',.49,.36)
gun=material('06   /   Blackened nickel','37404a',.69,.32)
iron=material('07   /   Basalt','212931',.7,.38)
rubber=material('08   /   Rubber','131822',.07,.57)
pit=material('09   /   Shadow','080e16',.28,.5)
alloy=material('10   /   Brushed steel','8998a3',.85,.28)
steel=material('11   /   Bright alloy','bdc9c9',.92,.23)
copper=material('12   /   Anodised bronze','c18441',.8,.28)
glass=material('13   /   Petrol glass','074457',.63,.136)
glint=material('14   /   Polarised visor','047f94',.56,.165,.22)
light=material('15   /   Ice signal','64f7ff',.12,.21,4.8)
warm=material('16   /   Amber signal','ff711c',.2,.18,4.1)
white=material('17   /   White light','fff4df',.11,.18,5)
black=material('18   /   Printed black','10161a',.19,.42)
for m in (glass,glint):
    bs=m.node_tree.nodes.get("Principled BSDF")
    bs.inputs['Coat Weight'].default_value=.65
    bs.inputs['Coat Roughness'].default_value=.126
joints={}
def section(key,anchor,parent=None):
    global col
    col=collection(key,shell)
    parts.append(col)
    joints[key]=(Vector(anchor),parent)
def loft(name,slices,m,ax='Z',b=.025): # plane, centre u/v, width, depth, corner cut
    def cv(d,u,v):return (u,v,d) if ax=='Z' else ((d,u,v) if ax=='X' else (u,d,v))
    verts=[]
    for d,u,v,w,h,c in slices:
        verts.extend([cv(d,u+x,v+y) for x,y in chamfer(w,h,c)])
    N=len(verts)
    fs=[tuple(range(8)),tuple(range(N-8,N))]
    for k in range(0,N-8,8):
        for i in range(8):
            j=(i+1)%8
            fs.append((k+i,k+j,k+j+8,k+i+8))
    center=sum((Vector(v) for v in verts),Vector((0,0,0)))/len(verts)
    obj=mesh(name,[Vector(p)-center for p in verts],fs,m,b,3 if b>=.03 else 2)
    obj.location=center
    return obj
def place(obj,a,b,axis='Z'):
    a=Vector(a);b=Vector(b)
    obj.location=(a+b)*.5
    obj.rotation_mode='QUATERNION'
    obj.rotation_quaternion=Vector((1,0,0) if axis=='X' else (0,0,1)).rotation_difference((b-a).normalized())
    return obj
def rod(name,a,b,r,m,be=.009,n=20):
    return place(disc(name,0,(Vector(b)-Vector(a)).length,r,m,be,n),a,b,'X')
def rail(name,a,b,w,d,m,c=.065,be=.019):
    return place(box(name,(0,0,0),(w,d,(Vector(b)-Vector(a)).length),m,be,c,'Z'),a,b)
def ring(name,p,r,d,m,ax='Z',be=.012,n=32):
    o=disc(name,0,d,r,m,be,n);o.location=p
    if ax=='Z':o.rotation_euler.y=-pi/2
    if ax=='Y':o.rotation_euler.z=pi/2
    return o
def bolt(p,ax='Y',s=-1,r=.041):
    p=Vector(p);vec=Vector((ax=='X',ax=='Y',ax=='Z'))*s
    ring('Fixing | washer',p,r,.016,pit,ax,.002,12)
    ring('Fixing | cap',p+vec*.008,r*.69,.016,alloy,ax,.002,6)
def pin(x,y,z,s,r,half,accent=amber):
    # wheel with stacked concentric side faces, aligned with the lateral joint
    for off,w,f,mat in [(0,half*2,1,rubber),(half-.064,.152,.94,gun),(half+.018,.036,.886,alloy),(half+.048,.052,.803,iron),(half+.078,.04,.647,accent),(half+.108,.045,.495,gun),(half+.135,.04,.28,alloy)]:
        ring('Bearing | outer wheel',(x+s*off,y,z),r*f,w,mat,'X',min(w*.23,.017),24 if f>.5 else 12)
    ring('Bearing | centre',(x+s*(half+.153),y,z),r*.14,.02,pit,'X',.004,6)
def side(name,points,x,depth,m,b=.018):
    cy=sum(p[0] for p in points)/len(points);cz=sum(p[1] for p in points)/len(points)
    return extrusion(name,[(y-cy,z-cz) for y,z in points],(x,cy,cz),depth,m,'X',b,2)
def jack(name,a,b,r):
    a=Vector(a);b=Vector(b)
    def t(v):return a.lerp(b,v)
    for i,j,f,m in [(0,.61,1,gun),(.04,.14,1.11,alloy),(.39,.44,1.03,copper),(.505,.623,1.13,alloy),(.59,1,.66,steel),(.84,.94,.83,rubber),(.91,1,1.05,gun)]:
        rod(name,t(i),t(j),r*f,m,.008,16)
def stripe(name,x,y,z,dim,mat,ang=0):
    return box(name,(x,y,z),dim,mat,.004,0,'X',(ang,0,0))
def code(x,y,z,h,s,material):
    # Original angular markings '30' on the outside of a side panel.
    for j in range(2):
        yy=y+s*(j-.5)*h*.708
        for p in [-.45,.45]+([0] if j==0 else []):
            box('Serial | dash',(x,yy,z+p*h),(.01,h*.556,h*.115),material,.001)
        for v in [1]+([-1] if j else []):
            box('Serial | stem',(x,yy+s*v*.224*h,z),(.01,h*.115,h*.88),material,.001)



section('Chassis',(0,0,3.58))
loft('Hip | lower cradle',[(3.11,0,.12,.85,.72,.16),(3.38,0,.08,1.51,1.06,.22),(3.95,0,.05,1.79,1.29,.25),(4.09,0,.05,1.45,1.14,.21)],gun,'Z',.048)
box('Hip | beam',(0,.04,3.58),(2.14,1.02,.83),iron,.061,.245)
loft('Hip | nose',[(3.27,0,-.34,.62,.375,.102),(3.81,0,-.474,1.16,.595,.164),(4.002,0,-.494,1.22,.582,.145)],amber,'Z',.036)
box('Hip | dark brow',(0,-.781,3.905),(.927,.074,.119),iron,.017,.048,'Y')
for i in [-1,0,1]:box('Hip | id',(i*.139,-.819,3.906),(.093,.017,.048),light if i==0 else tin,.005)
for i in range(4):
    box('Hip | rear vents',(0,.655,3.492+.114*i),(1.09,.144,.058),alloy,.01,.022,'Y')
for z,r,h,m in [(4.041,.743,.15,iron),(4.169,.654,.187,alloy),(4.23,.702,.071,pit),(4.274,.703,.053,copper),(4.341,.789,.119,gun),(4.425,.75,.1,rubber)]:
    ring('Waist | turntable',(0,.026,z),r,h,m,'Z',.014,40)
for s,tag in [(1,'.L'),(-1,'.R')]:
    hx,hy,hz=(1.108*s,.04,3.59)
    kx,ky,kz=(1.452*s,.833-s*.362,2.233+s*.082)
    ax,ay,az=(1.733*s,-.16-s*.664,.68)
    section('Femur'+tag,(hx,hy,hz),'Chassis')
    pin(hx,hy,hz,s,.588,.351,amber)
    for offset,mat in [(-.302,alloy),(-.221,copper),(.229,alloy)]:
        ring('Hip | seam',(hx+s*offset,hy,hz),.607,.058,mat,'X',.009,32)
    for j in range(12):
        a=2*pi*j/12
        stripe('Hip | rib',hx,hy-.586*cos(a),hz-.586*sin(a),(.378,.048,.085),alloy if j in (1,2) else gun,a)
    for j in range(5):
        t=2*pi*j/5
        bolt((hx+s*.428,hy+.425*sin(t),hz+.425*cos(t)),'X',s,.038)
    rail('Femur | long spar',(hx,hy,hz-.14),(kx,ky,kz),.618,.594,iron,.124,.034)
    loft('Femur | orange inset',[(kz+.077,kx,ky-.084,.47,.436,.085),(kz+.48,(kx+hx)/2,ky*.656-.085,.652,.66,.12),(3.32,hx,hy-.056,.544,.541,.07)],gun,'Z',.031)
    jack('Femur | outrigger',(hx+s*.148,hy-.293,3.496),(kx+s*.22,ky-.213,kz-.028),.119)
    jack('Femur | trailing link',(hx-s*.145,hy+.396,3.745),(kx-s*.144,ky+.227,kz-.006),.102)
    rail('Femur | bronze strip',(hx-s*.16,hy-.337,3.404),(kx-s*.17,ky-.258,kz+.034),.098,.16,copper,.032,.013)
    lead('Femur | flex',[(hx+s*.037,hy+.346,hz+.08),(hx+s*.227,hy+.627,3.314),(kx+s*.237,ky+.331,kz+.448),(kx+s*.213,ky+.203,kz+.082)],.048,rubber)
    section('Tibia'+tag,(kx,ky,kz),'Femur'+tag)
    pin(kx,ky,kz,s,.385,.354,tin)
    ring('Knee | inner bolt',(kx-s*.359,ky,kz),.294,.079,alloy,'X',.015,12)
    ring('Knee | inner inset',(kx-s*.41,ky,kz),.186,.044,gun,'X',.006,12)
    rail('Shin | brace',(kx,ky,kz),(ax,ay,az),.618,.568,gun,.132,.038)
    for j in [-1,1]:
        jack('Ankle | strut',(kx+j*.236,ky+.237,kz),(ax+j*.253,ay+.173,az),.116)
    def shin(t,dy=0):
        return Vector((ax,ay,az)).lerp(Vector((kx,ky,kz)),t)+Vector((0,dy,0))
    def shsection(t,d,w,depth,c):
        x,y,z=shin(t,d)
        return (z,x,y,w,depth,c)
    loft('Shin | collar',[shsection(.018,-.067,.99,.93,.17),shsection(.29,-.134,1.103,1.162,.227),shsection(.81,-.106,.649,.747,.161)],iron,'Z',.036)
    loft('Shin | main enamel',[shsection(.108,-.13,1.069,1.062,.211),shsection(.323,-.196,1.135,1.19,.264),shsection(.754,-.163,.791,.86,.184),shsection(.895,-.136,.679,.646,.126)],amber,'Z',.043)
    loft('Shin | gold toe guard',[shsection(.11,-.596,.614,.161,.059),shsection(.316,-.712,.675,.212,.068),shsection(.721,-.537,.445,.167,.063),shsection(.876,-.408,.349,.145,.059)],sun,'Z',.025)
    loft('Shin | inlaid race stripe',[shsection(.129,-.674,.129,.061,.015),shsection(.316,-.813,.129,.052,.014),shsection(.719,-.61,.099,.053,.014),shsection(.848,-.493,.086,.062,.015)],cream,'Z',.009)
    # Ridge fasteners and an enamel break on the front faces.
    for t,d,offset in [(.187,-.718,.217),(.629,-.648,.15)]:
        q=shin(t,d)
        for j in [-1,1]:
            p=q+Vector((j*offset,0,0))
            ring('Shin | button',p,.033,.072,iron,'Y',.006,10)
    for j in [-1,1]:
        # Grooves along both edges of the coloured face.
        u,v,w=shin(.32,-.799),shin(.587,-.658),shin(.721,-.586)
        for a,shift in [(u,.307),(v,.237),(w,.202)]:a.x+=j*shift
        rail('Shin | inlaid reveal',u,w,.021,.05,red,.006,.003)
        sx=ax+j*.484
        q=shin(.28)
        pts=[(q.y-.465,q.z-.194),(q.y-.071,q.z-.178),(q.y+.167,q.z+.101),(q.y+.048,q.z+.368),(q.y-.181,q.z+.256),(q.y-.42,q.z+.069)]
        side('Calf | cheek',pts,sx,.131,red,.025)
        side('Calf | marking',[(q.y-.321,q.z-.096),(q.y-.126,q.z-.093),(q.y+.027,q.z+.102),(q.y-.085,q.z+.119)],sx+j*.064,.018,cream,.004)
        bolt((sx+j*.065,q.y-.003,q.z+.189),'X',j,.044)
    lead('Ankle | rear flex',[tuple(shin(.938,.14)),tuple(shin(.678,.445)),tuple(shin(.395,.523)),tuple(shin(.108,.326))],.064,rubber)
    section('Foot'+tag,(ax,ay,az),'Tibia'+tag)
    pin(ax,ay,az,s,.338,.403,amber)
    box('Foot | arch',(ax,ay,.351),(1.01,1.12,.468),gun,.057,.214,'Z')
    box('Foot | sole',(ax,ay,.117),(1.118,1.19,.234),rubber,.033,.226,'Z')
    for j in [-1,0,1]:
        x0=ax+j*.369;y0=ay-.334
        x1=ax+j*.704;y1=ay-(1.36 if not j else 1.10)
        pace=(.601 if j==0 else .459)
        def toe(t,z,w,h,c):
            return (y0+t*(y1-y0),x0+t*(x1-x0),z,w,h,c)
        loft('Toe | grip',[toe(-.17,.096,pace*.75,.192,.044),toe(.76,.095,pace,.19,.047),toe(1.0,.095,pace*.88,.19,.047)],rubber,'Y',.023)
        loft('Toe | rim',[toe(-.12,.31,pace*.703,.402,.073),toe(.34,.316,pace*.998,.409,.102),toe(.875,.248,pace*.985,.293,.066),toe(.992,.187,pace*.90,.139,.036)],iron,'Y',.024)
        loft('Toe | tile',[toe(.014,.431,pace*.643,.234,.043),toe(.298,.461,pace*.878,.263,.059),toe(.803,.354,pace*.95,.211,.068),toe(.946,.288,pace*.843,.117,.045)],amber if not j else gun,'Y',.02)
        loft('Toe | chalk',[toe(.374,.566,.112,.043,.009),toe(.803,.455,.112,.046,.01),toe(.909,.373,.107,.045,.011)],cream if not j else sun,'Y',.005)
    box('Heel | rubber',(ax,ay+.601,.128),(.746,.659,.256),rubber,.026,.118,'Z')
    box('Heel | spur',(ax,ay+.562,.265),(.713,.698,.345),gun,.036,.136,'Z')
    box('Heel | heel tape',(ax,ay+.912,.279),(.403,.03,.106),sun,.009)
    for j in [-1,1]:bolt((ax+j*.369,ay-.22,.588),'Z',1,.058)


section('Carapace',(0,.026,4.27),'Chassis')
# Scalloped core, broad shoulders and engraved keel.
loft('Hull | shell',[(4.325,0,.152,1.656,1.717,.328),(4.639,0,.045,2.34,2.271,.4),(5.324,0,.036,2.678,2.667,.474),(6.08,0,.154,2.63,2.32,.511),(6.562,0,.235,2.105,1.781,.377)],iron,'Z',.058)
loft('Hull | prow keel',[(-1.871,0,5.203,1.263,.38,.152),(-1.55,0,5.044,1.951,.81,.28),(-.723,0,4.902,2.297,1.094,.326),(.624,0,4.887,2.281,1.022,.255)],gun,'Y',.044)
loft('Hull | lip',[(-1.923,0,5.261,1.366,.273,.092),(-1.66,0,5.24,1.983,.469,.145),(-.87,0,5.163,2.401,.548,.174),(.564,0,5.145,2.504,.674,.217)],alloy,'Y',.03)
loft('Hull | broad cheeks',[(-1.933,0,5.51,1.376,.469,.158),(-1.682,0,5.485,1.981,.702,.183),(-.998,0,5.415,2.417,.88,.212),(-.182,0,5.409,2.688,.978,.203),(.739,0,5.515,2.634,1.031,.258)],amber,'Y',.046)
loft('Chin | recessed grille',[(-1.852,0,5.043,.759,.207,.075),(-1.628,0,4.885,1.032,.388,.101),(-1.231,0,4.833,1.143,.493,.14)],pit,'Y',.024)
for i in range(5):
    x=(i-2)*.141
    rail('Chin | fins',(x,-1.874,5.111),(x,-1.573,4.726),.066,.089,alloy,.016,.008)
# Continuous smoked canopy with opaque armoured surround and tapered quarter glass.
loft('Canopy | surround',[(5.698,0,-.573,2.226,2.562,.529),(5.852,0,-.56,2.352,2.616,.534),(6.435,0,-.419,2.126,2.17,.436),(6.592,0,-.372,1.985,2.027,.426)],rubber,'Z',.05)
loft('Canopy | glazing',[(5.805,0,-.604,2.276,2.584,.513),(5.904,0,-.586,2.351,2.648,.549),(6.364,0,-.441,2.135,2.277,.459),(6.449,0,-.418,2.002,2.194,.41)],glass,'Z',.032)
loft('Canopy | front pane',[(5.879,0,-1.871,1.078,.113,.036),(5.946,0,-1.852,1.155,.134,.043),(6.303,0,-1.601,1.097,.105,.04),(6.361,0,-1.554,.993,.107,.036)],glint,'Z',.017)
for s in [-1,1]:
    rail('Canopy | A pillar',(s*.606,-1.893,5.826),(s*.572,-1.466,6.491),.086,.13,iron,.021,.016)
    rail('Canopy | B pillar',(s*1.113,-1.289,5.767),(s*1.004,-1.021,6.444),.144,.112,gun,.021,.017)
    rail('Canopy | rear pillar',(s*1.14,-.536,5.771),(s*.997,-.36,6.456),.144,.147,iron,.028,.014)
    rail('Canopy | polished edge',(s*.637,-1.881,5.86),(s*.606,-1.484,6.44),.037,.053,alloy,.012,.007)
    rail('Canopy | corner lamp',(s*.819,-1.708,5.897),(s*1.026,-1.5,5.897),.051,.049,light,.011,.005)
    rail('Canopy | lower rim',(s*.63,-1.892,5.805),(s*1.166,-1.346,5.805),.083,.099,iron,.021,.01)
box('Canopy | brow strip',(0,-1.524,6.384),(1.141,.153,.097),iron,.017,.035,'Y')
box('Canopy | inlet',(0,-1.604,6.374),(.649,.018,.027),light,.005)
loft('Cupola | lining',[(6.373,0,-.319,2.167,2.543,.475),(6.481,0,-.312,2.306,2.527,.488),(6.674,0,-.222,1.903,2.263,.421)],gun,'Z',.043)
loft('Cupola | enamel',[(6.447,0,-.316,2.262,2.6,.524),(6.57,0,-.274,2.209,2.549,.512),(6.835,0,-.093,1.7,1.971,.377),(6.9,0,-.04,1.393,1.628,.295)],amber,'Z',.049)
loft('Cupola | ivory racing stripe',[(6.454,-.347,-1.598,.217,.074,.016),(6.569,-.347,-1.529,.217,.082,.016),(6.831,-.347,-1.061,.217,.079,.016),(6.911,-.347,-.842,.217,.063,.016)],cream,'Z',.006)
box('Cupola | stripe',(-.347,-.441,6.895),(.217,.841,.031),cream,.006)
box('Roof | inspection panel',(0,.225,6.901),(1.026,.747,.079),red,.018,.119,'Z')
box('Roof | recessed lid',(0,.224,6.939),(.943,.667,.038),gun,.013,.096,'Z')
for i in range(5):
    box('Roof | ribs',(0,-.009+.115*i,6.967),(.705,.063,.031),alloy,.008,.02,'Z')
# Nose identity, a white offset stripe and an original negative-space chevron.
box('Nose | stripe',(-.347,-1.93,5.505),(.217,.028,.401),cream,.005)
box('Nose | lower trim',(0,-1.932,5.313),(1.093,.022,.065),red,.005)
panel('Nose | insignia',[(.032,5.638),(.248,5.568),(.483,5.65),(.384,5.465),(.251,5.38),(.124,5.478)],-1.936,.018,black,.003)
panel('Nose | chevron',[(.115,5.58),(.247,5.505),(.403,5.59),(.247,5.436)],-1.947,.009,sun,.002)
for s in [-1,1]:
    bolt((s*.487,-1.934,5.461),'Y',-1,.035)
    # Narrow black inlay riding the curved quarter panel.
    rail('Cheek | dark slot',(s*.804,-1.853,5.532),(s*.957,-1.723,5.532),.113,.127,pit,.025,.014)
    rail('Cheek | headlight',(s*.821,-1.898,5.525),(s*1.003,-1.744,5.525),.067,.047,white,.012,.008)
    side('Cheek | lacquer', [(-1.262,5.153),(-.413,4.867),(.699,5.075),(.689,5.847),(-.46,5.891),(-1.039,5.707)],s*1.21,.245,red,.033)
    side('Cheek | hatch', [(-1.216,5.234),(-.51,4.991),(.46,5.149),(.492,5.746),(-.482,5.814),(-1.039,5.635)],s*1.327,.104,amber,.03)
    side('Cheek | safety stripe',[(-1.046,5.234),(-.894,5.193),(-.752,5.678),(-.898,5.624)],s*1.379,.019,cream,.004)
    for j in range(3):
        y=-.627+j*.112
        stripe('Cheek | slash',s*1.38,y,5.381,(.028,.062,.273),pit,-.266)
    for y,z in [(-.966,5.42),(-.519,5.688),(-.319,5.153)]:bolt((s*1.38,y,z),'X',s,.037)
    box('Throat | vent',(s*.803,-1.223,4.735),(.396,.408,.296),iron,.026,.099)
    for j in range(3):
        box('Throat | vent tabs',(s*.803,-1.431,4.677+.071*j),(.263,.061,.03),steel,.006)


section('Spine',(0,.943,5.49),'Carapace')
box('Back | central plate',(0,1.28,5.505),(1.523,.68,1.983),gun,.054,.298,'Y')
box('Back | collar',(0,1.565,5.521),(1.27,.246,1.718),amber,.044,.24,'Y')
box('Back | recessed radiator',(0,1.692,5.578),(1.026,.117,1.346),pit,.035,.158,'Y')
for j in range(8):
    z=5.002+j*.155
    box('Back | louvre',(0,1.787,z),(.84,.119,.073),alloy,.012,.034,'Y',(-.32,0,0))
    if j in [1,3,6]:box('Back | hot vein',(0,1.751,z+.065),(.707,.013,.039),warm,.005)
box('Back | keel',(0,1.856,5.561),(.104,.048,1.21),iron,.013)
for s in [-1,1]:
    for z in [5.051,6.147]:bolt((s*.555,1.688,z),'Y',1,.037)
    ring('Pack | socket',(s*.412,1.493,4.719),.185,.161,alloy,'Y',.016)
    ring('Pack | rubber',(s*.412,1.595,4.719),.138,.08,rubber,'Y',.012,16)
    lead('Pack | return',[(s*.412,1.615,4.719),(s*.427,1.773,4.598),(s*.693,1.501,4.358),(s*.666,.694,4.467)],.071,iron)
    lead('Pack | companion',[(s*.411,1.593,4.742),(s*.351,1.7,4.54),(s*.573,1.413,4.347),(s*.563,.671,4.427)],.027,copper)
for s,tag in [(1,'.L'),(-1,'.R')]:
    section('Pylon'+tag,(s*1.135,.85,5.477),'Carapace')
    x=s*1.314
    loft('Tower | spine',[(4.616,s*.979,1.123,.683,.99,.139),(5.001,s*1.102,1.037,.858,1.173,.155),(6.205,x,.658,.677,1.329,.144),(6.941,x,.658,.588,1.014,.093)],gun,'Z',.045)
    box('Tower | outrider',(s*1.222,.552,6.008),(.812,1.438,.736),red,.044,.187)
    side('Tower | flared enclosure',[(-.254,6.086),(-.251,7.443),(-.066,7.562),(.589,7.437),(1.332,6.913),(1.409,6.154),(1.008,5.874),(.15,5.865)],x,.726,amber,.04)
    side('Tower | contrasting cap',[(-.255,7.328),(-.251,7.455),(-.066,7.575),(.603,7.448),(1.335,6.928),(1.345,6.788),(.525,7.309),(-.072,7.425)],x,.739,cream,.022)
    box('Tower | surround',(x,-.263,6.824),(.632,.136,1.18),alloy,.029,.095,'Y')
    box('Tower | intake',(x,-.337,6.824),(.536,.052,1.063),pit,.018,.057,'Y')
    for j in range(8):
        z=6.394+j*.123
        stripe('Tower | front louvre',x,-.374,z,(.478,.112,.052),gun if j<7 else steel,-.318)
    box('Tower | beacon',(x,-.376,6.253),(.307,.068,.042),light,.007)
    side('Tower | dark trench',[(.188,6.35),(.142,7.145),(.531,7.063),(1.172,6.653),(1.151,6.333),(.482,6.216)],x+s*.364,.057,red,.014)
    side('Tower | stripe',[(.402,6.28),(.403,7.034),(.553,6.982),(.554,6.26)],x+s*.392,.023,cream,.005)
    for j in range(3):stripe('Tower | diagonal',x+s*.396,.693+j*.137,6.583,(.037,.074,.336),iron,-.243)
    for y,z in [(.009,6.463),(.009,7.201),(1.135,6.842)]:bolt((x+s*.363,y,z),'X',s,.039)
    # Twin aft nacelles.
    box('Pack | nacelle',(s*1.084,1.358,5.604),(.827,.677,1.546),iron,.047,.178,'Y')
    box('Pack | rear skin',(s*1.084,1.621,5.683),(.729,.373,1.246),amber,.032,.13,'Y')
    box('Pack | insert',(s*1.084,1.811,5.688),(.575,.067,.983),red,.016,.069,'Y')
    for j in [-1,1]:
        box('Pack | vertical stripe',(s*1.084+j*.11,1.85,5.681),(.119,.063,.733),pit,.016,.036,'Y')
        box('Pack | running light',(s*1.084+j*.11,1.884,5.701),(.045,.02,.578),warm,.004,.012,'Y')
    for z,d,r,m in [(4.935,.361,.339,gun),(4.774,.084,.372,steel),(4.645,.213,.321,iron),(4.553,.085,.349,alloy),(4.501,.037,.286,pit),(4.481,.023,.201,light),(4.465,.025,.135,rubber)]:
        ring('Pack | underside',(s*1.072,1.335,z),r,d,m,'Z',.009,24)
    # Two narrow seams in the upper casing.
    for z in [6.105,6.185]:
        box('Tower | side seam',(x+s*.358,.566,z),(.036,.694,.044),gun,.007,.018,'X')
    # Small antennae sweep from one side only.
    if s<0:
        rod('Aerial | base',(-1.297,.905,6.801),(-1.298,1.074,7.407),.082,gun)
        rod('Aerial | tip',(-1.298,1.061,7.33),(-1.305,1.365,8.035),.022,steel,.004,12)
        rod('Aerial | cap',(-1.304,1.346,7.956),(-1.305,1.373,8.054),.029,warm,.004,12)


for s,tag in [(1,'.L'),(-1,'.R')]:
    sx,sy,sz=(s*2.113,.075,5.674)
    ex,ey,ez=(s*2.527,-.288 if s>0 else -.516,4.537 if s>0 else 4.284)
    section('Humerus'+tag,(sx,sy,sz),'Carapace')
    ring('Shoulder | root',(s*1.65,sy,sz),.468,.787,gun,'X',.026)
    for t,r,m in [(1.398,.489,alloy),(1.484,.49,pit),(1.597,.51,copper),(1.691,.5,iron)]:
        ring('Shoulder | lamella',(s*t,sy,sz),r,.078,m,'X',.012)
    pin(sx,sy,sz,s,.489,.313,amber)
    for t,r,m in [(1.951,.512,alloy),(2.049,.505,gun),(2.149,.51,gun),(2.231,.514,alloy)]:
        ring('Shoulder | ring',(s*t,sy,sz),r,.066,m,'X',.008)
    # Shield over the upper half of each pivot.
    side('Shoulder | outer arch',[(-.492,5.654),(-.482,5.938),(-.205,6.244),(.379,6.244),(.656,5.977),(.656,5.757),(.575,5.76),(.529,5.959),(.327,6.117),(-.176,6.119),(-.38,5.908),(-.392,5.643)],sx,.51,amber,.021)
    for j in [-1,1]:
        bolt((sx+j*.152,-.483,5.825),'Y',-1,.034)
    box('Shoulder | trim',(sx,-.482,5.719),(.332,.038,.034),red,.004)
    box('Shoulder | register',(sx,-.103,6.246),(.31,.106,.025),cream,.003)
    rail('Arm | inboard link',(s*2.254,.104,5.572),(ex,ey,ez),.46,.472,iron,.084,.026)
    rail('Arm | outboard link',(s*2.403,-.129,5.542),(ex+s*.146,ey-.183,ez),.297,.354,alloy,.078,.021)
    rail('Arm | linkage seam',(s*2.439,-.189,5.38),(ex+s*.12,ey-.159,ez+.201),.346,.421,gun,.072,.022)
    jack('Arm | ram',(s*2.284,sy+.322,sz-.018),(ex,ey+.356,ez+.013),.108)
    lead('Arm | cable',[(s*1.691,.207,5.709),(s*1.976,.441,5.189),(s*2.239,.213,4.763),(ex,ey+.04,ez)],.059,rubber)
    rail('Arm | inset stripe',(s*2.489,-.386,5.29),(ex+s*.125,ey-.365,ez+.245),.082,.067,copper,.022,.009)
    section('Pod'+tag,(ex,ey,ez),'Humerus'+tag)
    pin(ex,ey,ez,s,.361,.358,red)
    box('Arm | wrist',(ex,ey,ez-.197),(.735,.729,.525),iron,.051,.147)
    cx=ex;cy=ey-.357;cz=ez-.28
    if s>0:
        loft('Pod | core',[(cy-1.053,cx,cz,.89,1.117,.124),(cy-.791,cx,cz,1.098,1.269,.19),(cy+.17,cx,cz,1.123,1.244,.18),(cy+.701,cx,cz+.041,.831,.892,.135)],gun,'Y',.034)
        box('Pod | graphite bumper',(cx,cy-.921,cz),(1.076,.34,1.315),iron,.041,.157,'Y')
        box('Pod | entrance',(cx,cy-1.075,cz),(.975,.154,1.213),alloy,.022,.151,'Y')
        box('Pod | face',(cx,cy-1.141,cz),(.847,.11,1.112),pit,.022,.101,'Y')
        for j in [-1,1]:
            z=cz+.259*j
            for shift,f,m in [(1.207,.244,gun),(1.248,.223,steel),(1.281,.194,iron),(1.292,.158,pit),(1.324,.106,glass),(1.333,.069,glint if j<0 else light)]:
                ring('Pod | doublet',(cx,cy-shift,z),f,.056,m,'Y',.009,12 if f>.19 else 24)
            for k in [-1,1]:
                bolt((cx+.316*k,cy-1.193,cz+j*.421),'Y',-1,.04)
        for j in [-1,1]:
            side('Pod | cheek',[(cy-.817,cz-.494),(cy-.817,cz+.488),(cy-.684,cz+.608),(cy+.029,cz+.605),(cy+.491,cz+.222),(cy+.493,cz-.276),(cy+.152,cz-.556),(cy-.595,cz-.594)],cx+j*.528,.204,amber,.038)
            side('Pod | fillet',[(cy-.808,cz-.474),(cy-.808,cz+.478),(cy-.654,cz+.581),(cy-.654,cz-.551)],cx+j*.631,.02,cream,.005)
            side('Pod | cheek detail',[(cy-.524,cz-.473),(cy-.524,cz-.204),(cy+.19,cz-.204),(cy-.027,cz-.473)],cx+j*.629,.031,red,.006)
            for i in range(4):
                stripe('Pod | dash',cx+j*.642,cy-.421+i*.126,cz-.339,(.022,.064,.163),black,-.262)
            code(cx+j*.63,cy-.187,cz+.152,.435,j,cream)
            for y,z in [(.278,.112),(-.509,.444),(-.55,-.41)]:bolt((cx+j*.63,cy+y,cz+z),'X',j,.037)
        box('Pod | crown',(cx,cy-.348,cz+.626),(.869,.919,.157),amber,.034,.099,'Z')
        for i in range(4):box('Pod | crown rib',(cx,cy-.633+i*.149,cz+.709),(.597,.074,.041),iron,.01)
        box('Pod | bottom',(cx,cy-.159,cz-.615),(.788,1.193,.161),gun,.034,.093,'Z')
    else:
        box('Prism pod | motor',(cx,cy-.024,cz),(.919,1.706,.846),gun,.049,.171)
        box('Prism pod | rear',(cx,cy+.714,cz),(.809,.417,.737),iron,.034,.127,'Y')
        box('Prism pod | crown',(cx,cy-.139,cz+.392),(.719,1.363,.242),amber,.03,.125,'Z')
        for j in [-1,1]:
            box('Prism pod | side',(cx+j*.449,cy-.142,cz),(.193,1.369,.756),amber,.041,.152,'X')
            box('Prism pod | recess',(cx+j*.548,cy-.025,cz),(.053,.846,.481),red,.017,.078,'X')
            for i in range(4):
                stripe('Prism pod | slit',cx+j*.577,cy-.272+i*.159,cz,(.029,.079,.314),iron,-.226)
            stripe('Prism pod | ivory',cx+j*.546,cy-.598,cz,(.021,.118,.699),cream)
        for t,r,d,m in [(.85,.495,.271,iron),(.966,.502,.081,amber),(1.118,.469,.255,gun),(1.241,.438,.108,steel),(1.296,.37,.071,iron),(1.319,.304,.069,light),(1.362,.268,.112,gun),(1.602,.201,.462,tin),(1.825,.168,.12,alloy),(1.915,.146,.125,iron),(1.99,.137,.055,light),(2.245,.108,.514,gun),(2.476,.117,.048,steel),(2.511,.092,.055,glass),(2.547,.066,.028,light)]:
            ring('Prism pod | collar',(cx,cy-t,cz),r,d,m,'Y',min(.013,d*.2),32)
        for i in range(24):
            a=pi*i/12
            box('Prism pod | ridges',(cx+.474*cos(a),cy-1.119,cz+.474*sin(a)),(.046,.196,.056),alloy,.005,rot=(0,-a,0))
    box('Arm | spine',(cx,cy+.726,cz),(.72,.44,.776),iron,.037,.134,'Y')
    for j in range(3):
        box('Arm | rear vent',(cx,cy+.947,cz-.168+j*.166),(.486,.092,.072),alloy,.012,.034,'Y')

# Set the toe spread and slight differences in arm carriage directly in the rest pose.
for section in parts:
    axis,angle={'Foot.L':('Z',10),'Foot.R':('Z',-14),'Pod.R':('X',-3.85),'Pod.L':('X',7.5)}.get(section.name,('Z',0))
    if angle:
        at=joints[section.name][0]
        rotation=Matrix.Translation(at) @ Matrix.Rotation(radians(angle),4,axis) @ Matrix.Translation(-at)
        bpy.context.view_layer.update()
        for ob in section.objects:
            ob.matrix_world=rotation @ ob.matrix_world
bpy.context.view_layer.update()

# Preserve the editable solids in Blender. Bake only the exchange copy, grouped
# by assembly with separate surfaces. The inspection viewer uses these groups.
def export():
    stage=collection('Exchange copy')
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    objs=[]
    bounds=[]
    exportNodes={}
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
                if (b-a).cross(c-a).length<1e-9:continue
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
        pos,parent=joints[section.name]
        me.from_pydata([v-pos for v in vs],[],fs)
        for m in surfaces:me.materials.append(m)
        me.polygons.foreach_set('material_index',indices)
        me.polygons.foreach_set('use_smooth',[True]*len(indices))
        me.update()
        me.normals_split_custom_set(normals)
        temp=bpy.data.objects.new(me.name,me)
        stage.objects.link(temp)
        if parent:
            temp.parent=exportNodes[parent]
            temp.location=pos-joints[parent][0]
        else:temp.location=pos
        exportNodes[section.name]=temp
        objs.append(temp)
        print(section.name,len(fs),'tris')
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]
    bpy.ops.export_scene.gltf(filepath=str(HERE/'KitFox.glb'),export_format='GLB',use_selection=True,export_yup=True,export_animations=False,export_cameras=False,export_lights=False,export_texcoords=False,export_normals=True)
    for o in objs:
        data=o.data
        bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.meshes.remove(data)
    bpy.data.collections.remove(stage)
    return bounds
cloud=export()



def pivot(name,pos,collection,parent=None):
    obj=bpy.data.objects.new(name,None)
    obj.empty_display_type='PLAIN_AXES'
    obj.empty_display_size=.337;obj.show_in_front=True
    obj.location=pos;collection.objects.link(obj)
    if parent:obj.parent=parent
    return obj
ctrl={None:pivot('KX-30 | Master',(0,0,0),shell)}
ctrl[None].empty_display_type='CIRCLE';ctrl[None].empty_display_size=2.879
for section in parts:
    pos,parent=joints[section.name]
    loc=pos-joints[parent][0] if parent else pos
    control=pivot('CTRL | '+section.name,loc,section,ctrl[parent])
    ctrl[section.name]=control
    for ob in section.objects:
        if ob==control:continue
        ob.parent=control
        ob.matrix_parent_inverse=Matrix.Translation(-pos)
bpy.context.view_layer.update()

# Blade paint and metal get fine roughness break-up in the Cycles master.
def finish(m,scale,variation):
    nt=m.node_tree;bs=nt.nodes.get('Principled BSDF')
    tex=nt.nodes.new('ShaderNodeTexCoord');tex.location=(-989,202)
    noise=nt.nodes.new('ShaderNodeTexNoise');noise.location=(-745,212)
    noise.inputs['Scale'].default_value=scale
    noise.inputs['Detail'].default_value=3.
    levels=nt.nodes.new('ShaderNodeMapRange');levels.location=(-493,222)
    r=bs.inputs['Roughness'].default_value
    levels.inputs['To Min'].default_value=r-variation
    levels.inputs['To Max'].default_value=r+variation
    nt.links.new(tex.outputs['Object'],noise.inputs['Vector'])
    nt.links.new(noise.outputs['Fac'],levels.inputs['Value'])
    nt.links.new(levels.outputs[0],bs.inputs['Roughness'])
for m in [cream,amber,sun,red,tin]:finish(m,26,.109)
for m in [steel,copper,alloy,gun,iron]:finish(m,53,.114)

sc.world=bpy.data.worlds.new('Observatory')
sc.world.use_nodes=True
bg=sc.world.node_tree.nodes['Background']
bg.inputs[0].default_value=linear('99a9bb');bg.inputs[1].default_value=.416
# In the flat inspection cameras only the subject lies between the clipping planes.
# Use a slate background for camera rays without affecting materials or lighting.
world=sc.world.node_tree
def node(t,x,y):
    n=world.nodes.new(t);n.location=(x,y);return n
window=node("ShaderNodeTexCoord",-858,-304)
split=node("ShaderNodeSeparateXYZ",-667,-304)
ramp=node("ShaderNodeValToRGB",-452,-304)
ramp.color_ramp.elements[0].color=linear("17263a")
ramp.color_ramp.elements[1].color=linear("1a2a3b")
ramp.color_ramp.elements.new(.54).color=linear("32475b")
matte=node("ShaderNodeBackground",-115,-286)
paths=node("ShaderNodeLightPath",-205,472)
mix=node("ShaderNodeMixShader",206,26)
out=next(n for n in world.nodes if n.type=="OUTPUT_WORLD")
out.location=(426,26)
world.links.new(window.outputs['Window'],split.inputs[0])
world.links.new(split.outputs['Y'],ramp.inputs[0])
world.links.new(ramp.outputs[0],matte.inputs[0])
world.links.new(paths.outputs['Is Camera Ray'],mix.inputs[0])
world.links.new(bg.outputs[0],mix.inputs[1])
world.links.new(matte.outputs[0],mix.inputs[2])
world.links.new(mix.outputs[0],out.inputs[0])
col=studio
ground=material('Studio | seamless slate','2a3648',.16,.64)
# Seamless circular cyclorama with a smooth radial bend and a real contact plane.
N=112
cross=[(11,-.003)]+[(11+11*sin(pi*i/40),10.997-11*cos(pi*i/40)) for i in range(1,21)]+[(22,25)]
vertices=[(r*cos(i*2*pi/N),r*sin(i*2*pi/N),z) for r,z in cross for i in range(N)]
faces=[tuple(range(N))]
for k in range(len(cross)-1):
    for i in range(N):
        a=k*N+i;d=k*N+(i+1)%N;faces.append((a,a+N,d+N,d))
deck=mesh('Backdrop',vertices,faces,ground,0,2,True)
deck.visible_shadow=False
deck.hide_set(True)
def aim(obj,at):
    obj.rotation_euler=(Vector(at)-obj.location).to_track_quat('-Z','Y').to_euler()
def softbox(name,p,target,w,h,color,watts):
    src=bpy.data.lights.new(name,'AREA')
    src.shape='RECTANGLE';src.size=w;src.size_y=h
    src.energy=watts;src.color=linear(color)[:3]
    obj=bpy.data.objects.new(name,src);studio.objects.link(obj);obj.location=p;aim(obj,target)
    return obj
softbox('Softbox | key',(-6.8,-3.98,10.3),(0,0,4.9),4.4,4.7,'ffe5c0',899)
softbox('Softbox | strip',(6.43,-3.7,6.6),(0,0,4.63),4.3,6.3,'d7ebff',656)
softbox('Softbox | glazing',(-1.7,-7.6,4.85),(0,0,4.45),5.2,1.88,'dbefff',265)
softbox('Softbox | amber rim',(2.1,4.7,10.74),(0,0,4.783),4,3,'ffe3c0',1460)
softbox('Softbox | edge',(-5.5,3.1,6.7),(-.5,0,3.27),3,4.93,'9fdbff',1210)
softbox('Softbox | distant wash',(-3,4,5),(-4,8,0),7,3.5,'83bbff',348)
softbox('Softbox | cove',(-5,9,7),(-8,17,1),11,7,'74b1f3',1930)
softbox('Softbox | cove back',(4,-11,9),(9,-17,1),11,7,'7fbdfe',1385)
def cam(label,p,ortho=False,frame=.842):
    data=bpy.data.cameras.new(label)
    obj=bpy.data.objects.new(label,data);studio.objects.link(obj)
    v=Vector(p).normalized()
    target=Vector((0,-.107,4.025))
    dist=19.4
    obj.location=target+v*dist;aim(obj,target)
    r=obj.rotation_euler.to_matrix()
    x,y=[r@a for a in [Vector((1,0,0)),Vector((0,1,0))]]
    # Fit the evaluated geometry in the camera, with identical margins.
    for k in range(2):
        xx=[];yy=[]
        for pt in cloud:
            w=pt-obj.location
            factor=1 if ortho else dist/(-w.dot(v))
            xx.append(w.dot(x)*factor);yy.append(w.dot(y)*factor)
        obj.location+=x*(min(xx)+max(xx))*.5+y*((min(yy)+max(yy))*.5)
    width=max(max(xx)-min(xx),max(yy)-min(yy))/frame
    data.type='ORTHO' if ortho else 'PERSP'
    if ortho:
        data.ortho_scale=width
        data.clip_start=dist-6.4;data.clip_end=dist+6.4
    else:data.lens=dist*data.sensor_width/width
    data.passepartout_alpha=1
    return obj
hero=cam('01 | Three-quarter',(.498,-1,.121))
reverse=cam('02 | Rear',(-.7,1,.294))
front=cam('03 | Frontal',(0,-1,0),True)
sideView=cam('04 | Lateral',(1,0,0),True)
sc.camera=hero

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
sc.cycles.samples=48;sc.cycles.adaptive_threshold=.018
sc.render.resolution_x=1800;sc.render.resolution_y=1800;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.render.filepath='//KitFox.png'
bpy.context.view_layer.update()
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.overlay.show_overlays=False
            sp.shading.type='SOLID';sp.shading.light='STUDIO';sp.shading.color_type='MATERIAL'
            sp.shading.show_cavity=True;sp.shading.cavity_type='WORLD'
            sp.shading.curvature_ridge_factor=.8;sp.shading.curvature_valley_factor=1.3
            sp.region_3d.view_location=(0,0,4.02)
            sp.region_3d.view_distance=10.5
            sp.region_3d.view_rotation=hero.rotation_euler.to_quaternion()
            sp.region_3d.view_perspective='CAMERA'
            sp.region_3d.view_camera_zoom=-1.
bpy.ops.object.select_all(action='DESELECT')
if '--save-only' in sys.argv:
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'KitFox.blend'),compress=True)
    sys.exit(0)
if '--preview' in sys.argv:
    sc.render.resolution_percentage=56;sc.cycles.samples=8
else:
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'KitFox.blend'),compress=True)
def render(camera,file):
    sc.camera=camera
    sc.render.filepath=str(HERE/file)
    bpy.ops.render.render(write_still=True)
if '--ortho-only' not in sys.argv:
    render(hero,'Preview.png' if '--preview' in sys.argv else 'KitFox.png')
    render(reverse,'PreviewBack.png' if '--preview' in sys.argv else 'KitFox_Rear.png')
if '--views' in sys.argv:
    sc.render.resolution_percentage=72
    sc.cycles.samples=24
    render(front,'KitFox_Front.png')
    render(sideView,'KitFox_Side.png')
