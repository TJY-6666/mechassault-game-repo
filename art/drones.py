"""Hostile support frames. Run Blender 4.5 with -b -P art/drones.py.
The two models share foundry.py's modelling, colour and vertex-occlusion tools.
"""
import bpy, sys, math
from pathlib import Path
from collections import defaultdict
from math import pi,sin,cos
from mathutils import Vector as V
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import foundry as f
from foundry import (box,cyl,tube,hull,pose,joint,socket,grille,hatches,number,
                     face,lip,mid,pale,white,iron,steel,coal,black,rubber,alloy,
                     paint,flash,deep,amber,glow)

def init(kind):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    f.kind=kind
    f.tr=f.I.copy()
    f.parts=defaultdict(lambda:([],[],[]))
    f.pos={};f.rig={}
    f.assign_palette('rook')
    f.colors[:4]=map(f.srgb, ('DD4325','9A281D','FF6230','641C18'))
    f.colors[13:16]=map(f.srgb, ('FFAC36','C95A0D','FFDD84'))
    bs=f.mats[3].node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*f.srgb('FF5A17'),1)
    bs.inputs['Emission Color'].default_value=(*f.srgb('FF3208'),1)
    bs.inputs['Emission Strength'].default_value=3.6
    joint('Rig',(0,0,0))

def duct():
    # An open octadecagonal duct. Every wall segment is a tapered prism.
    def point(r,y,a):return (r*cos(a),y,r*sin(a))
    for i in range(18):
        a,b=(i-.5)*pi/9,(i+.5)*pi/9
        def rim(y,o,k):
            return [point(o,y,a),point(o,y,b),point(k,y,b),point(k,y,a)]
        c=paint if i in [0,1,8,9] else face
        hull([rim(-.13,.457,.408),rim(-.104,.5,.393),rim(.093,.5,.393),rim(.128,.47,.409)],c)
        hull([rim(-.039,.509,.493),rim(.026,.509,.493)],coal)
        hull([rim(-.1,.399,.377),rim(.098,.399,.377)],iron)
    # Three supporting struts below the rotating fan.
    for i in range(3):
        with pose(r=(0,i*120,0)):box(iron,.211,-.081,0,.367,.058,.059)
    cyl(iron,0,-.064,0,.139,.193,'y',12)
    cyl(black,0,-.162,0,.118,.069,'y',12)
    cyl(glow,0,-.196,0,.082,.027,'y',12)
    box(coal,.475,.01,0,.127,.206,.233,.032)
    box(glow,.534,.013,0,.032,.064,.153,.008)

def fan(name,x,y,z):
    joint(name,(x,y,z),'Hull')
    with pose((x,y,z)):
        for i in range(7):
            with pose(r=(0,i*360/7,0)):
                with pose((.203,.021,.035),(13,-13,0)):
                    box(iron,0,0,0,.282,.032,.098,top=(.97,.88),off=(.009,0))
                    box(white,.112,.017,0,.042,.009,.093)
        cyl(coal,0,.049,0,.12,.108,'y',12,.096)
        cyl(steel,0,.111,0,.068,.033,'y',10)
        cyl(black,0,.128,0,.03,.021,'y',6)

def mote():
    joint('Hull',(0,.841,0),'Rig')
    # Bulbous insect housing, underslung sensor and armored aperture.
    box(coal,0,.736,-.056,.724,.866,1.19,.115,(1.31,1.126),ch=.23)
    box(lip,0,.921,-.016,1.099,.517,1.502,.082,(.923,.867),(0,.083),.208)
    box(face,0,1.242,-.012,1.143,.422,1.459,.077,(.778,.816),(0,.095),.194)
    box(paint,0,1.331,-.062,.291,.243,1.403,.047,(.773,.812),(0,.123))
    box(iron,0,1.434,.067,.481,.127,.659,.034)
    for i in range(5):box(black,0,1.501,-.109+i*.089,.356,.023,.049)
    box(rubber,0,.881,-.616,1.07,.642,.521,.093,(1.038,.891),(0,.028))
    cyl(iron,0,.84,-.866,.33,.161,'z',16,.371)
    cyl(black,0,.84,-.969,.293,.088,'z',16)
    cyl(paint,0,.84,-1.024,.229,.031,'z',14)
    cyl(black,0,.84,-1.043,.192,.036,'z',14)
    cyl(glow,0,.84,-1.066,.157,.035,'z',14)
    cyl(amber,0,.84,-1.087,.083,.024,'z',12)
    box(iron,0,.486,-.584,.575,.149,.56,.035,(1.14,1.03))
    grille(0,.488,-.868,.356,.116,4,-1,True)
    box(iron,0,.817,.689,.781,.538,.206,.049)
    grille(0,.857,.798,.559,.309,4,1)
    box(black,0,.591,.759,.572,.127,.111,.02)
    box(glow,0,.591,.821,.403,.053,.017)
    box(lip,0,.35,.118,.535,.277,.808,.043)
    box(black,0,.217,.057,.406,.096,.598,.032)
    cyl(steel,0,.126,.152,.161,.178,'y',12)
    cyl(black,0,.035,.152,.126,.07,'y',12)
    for sg,side in [(-1,'L'),(1,'R')]:
        with pose(s=(sg,1,1)):
            with pose((.239,1.129,-.827),(0,0,19)):
                box(iron,0,-.008,.02,.596,.181,.478,.041)
                box(face,0,.106,.047,.604,.206,.54,.044,(.852,.76),(0,.117))
                box(paint,-.035,.043,-.218,.332,.041,.047)
            box(face,.416,.741,-.639,.193,.479,.616,.039,(1.178,.926))
            cyl(steel,.477,1.09,-.876,.095,.198,'z',10)
            cyl(black,.477,1.09,-.985,.074,.076,'z',10)
            cyl(glow,.477,1.09,-1.024,.046,.022,'z',10)
            socket('Pod'+side,(.477,1.09,-1.052),'Hull')
            # Lower cheek spars with small paired arc emitters.
            tube(steel,(.291,.646,-.168),(.455,.288,-.382),.083)
            box(coal,.417,.29,-.527,.257,.273,.797,.037)
            box(face,.439,.321,-.501,.307,.265,.587,.043)
            box(paint,.446,.325,-.621,.307,.272,.085,.016)
            cyl(iron,.422,.264,-.904,.152,.283,'z',10)
            cyl(black,.422,.264,-1.054,.116,.13,'z',10)
            cyl(glow,.422,.264,-1.122,.069,.037,'z',10)
            socket('Muzzle'+side,(.422,.264,-1.158),'Hull')
            box(lip,.379,1.384,.372,.175,.332,.364,.035,(.79,.61),(.087,.226))
            box(paint,.441,1.555,.553,.109,.154,.176,.027,(.76,.758),(.045,.117))
            for z,y in [(-.59,.867),(.617,1.089)]:
                # The fans sit just above / behind one another.
                tube(coal,(.328,.793,.036),(.886,y-.073,z),.149,.097,8)
                tube(steel,(.36,.901,.052),(.904,y,z),.052)
                with pose((1.031,y,z)):duct()
    for sg,s in [(-1,'L'),(1,'R')]:
        fan('RotorF'+s,sg*1.031,.867,-.59)
        fan('RotorB'+s,sg*1.031,1.089,.617)

def foot():
    # Single hydraulic support, copied at 120 degrees.
    box(rubber,0,.08,1.291,.681,.16,.639,.048,ch=.132)
    box(iron,0,.182,1.279,.732,.118,.705,.035,ch=.149)
    box(lip,0,.325,1.271,.674,.239,.636,.062,(.872,.873),(0,-.037))
    box(paint,0,.269,1.579,.391,.064,.057,.012)
    box(coal,0,.466,1.264,.401,.424,.417,.051,(1.083,1.039),(0,-.119))
    cyl(iron,0,.545,1.176,.178,.599,'x',12)
    for j in [-1,1]:
        cyl(steel,j*.317,.545,1.176,.128,.069,'x',10)
        cyl(black,j*.354,.545,1.176,.078,.043,'x',8)
        tube(steel,(j*.198,.299,1.167),(j*.198,.85,.385),.078)
        tube(coal,(j*.198,.495,.884),(j*.198,.85,.385),.111)
    box(iron,0,.983,1.138,.421,.986,.356,.047,(1.13,1.119),(0,-.719))
    box(face,0,.994,1.198,.531,.879,.344,.061,(1.135,1.116),(0,-.618))
    with pose((0,1.023,1.076),(-35,0,0)):
        box(black,0,-.097,.014,.339,.355,.079,.023)
        grille(0,-.112,.062,.275,.26,4,1)
        box(paint,0,.187,-.008,.537,.122,.059,.016)
    cyl(black,0,1.324,.526,.26,.749,'x',12)
    for j in [-1,1]:
        cyl(steel,j*.375,1.324,.526,.188,.059,'x',10)
        cyl(iron,j*.407,1.324,.526,.092,.052,'x',8)

def sentry():
    for j in [0,120,240]:
        with pose(r=(0,j,0)):foot()
    cyl(iron,0,.937,0,.361,.545,'y',12,.5)
    cyl(black,0,1.265,0,.591,.394,'y',12)
    cyl(lip,0,1.493,0,.731,.261,'y',12,.819)
    cyl(steel,0,1.634,0,.86,.127,'y',16)
    cyl(coal,0,1.762,0,.681,.162,'y',16)
    cyl(glow,0,1.772,0,.698,.054,'y',16)
    for i in range(8):
        with pose(r=(0,45*i,0)):
            box(iron,0,1.737,.681,.145,.163,.104,.023)
    joint('Hull',(0,1.823,0),'Rig')
    cyl(lip,0,1.921,0,.758,.208,'y',12,.851)
    box(iron,0,2.27,0,1.211,.67,1.212,.134,(1.41,1.217))
    box(coal,0,2.612,-.058,1.403,.857,1.279,.114,(1.121,1.174))
    box(face,0,2.969,.062,1.497,.781,1.387,.101,(.916,.938),(0,.074),.211)
    box(lip,0,3.304,.016,1.317,.289,1.175,.064,(.857,.906))
    box(iron,0,3.458,.099,.773,.139,.639,.038)
    for j in range(4):
        box(black,0,3.529,-.081+.119*j,.526,.022,.074)
    box(steel,0,2.301,-.593,.912,.37,.515,.066,(1.148,1.079),(0,-.069))
    grille(0,2.297,-.911,.609,.201,6,-1,True)
    box(rubber,0,2.777,-.622,1.412,.615,.539,.084,(1.012,1.034))
    box(iron,0,2.779,-.865,1.295,.406,.227,.049)
    box(black,0,2.767,-.984,1.126,.335,.102,.044)
    box(iron,0,2.784,.739,.714,.854,.311,.066)
    grille(0,2.843,.898,.54,.434,5,1)
    box(paint,0,2.491,.881,.504,.093,.116,.027)
    for sg,s in [(-1,'L'),(1,'R')]:
        with pose(s=(sg,1,1)):
            with pose((.306,2.786,-1.033),(0,0,13)):
                box(glow,-.011,-.009,0,.461,.116,.065,.019)
                box(lip,0,.173,.098,.714,.183,.339,.04)
                box(face,0,.277,.179,.735,.238,.547,.038,(1.04,.876),(0,.069))
                box(paint,.113,.237,-.081,.271,.063,.085,.014)
            cyl(iron,.608,2.667,-.964,.089,.121,'z',12)
            cyl(black,.608,2.667,-1.03,.05,.068,'z',10)
            # Shoulder pods with stacked triangular projectors.
            box(iron,.924,3.07,.116,.653,.71,1.173,.076)
            box(face,.989,3.184,.095,.716,.719,1.354,.091,(.834,.929))
            box(paint,1.009,3.193,.096,.711,.695,.201,.036,(.859,.962))
            box(coal,.977,3.215,-.521,.587,.544,.251,.049)
            for dx,dy in [(0,.106),(-.124,-.101),(.124,-.101)]:
                cyl(steel,.977+dx,3.215+dy,-.661,.109,.083,'z',10)
                cyl(black,.977+dx,3.215+dy,-.71,.089,.049,'z',10)
                cyl(glow,.977+dx,3.215+dy,-.741,.052,.022,'z',10)
            socket('Pod'+s,(.977,3.321,-.78),'Hull')
            grille(.98,3.168,.763,.444,.341,4,1)
            cyl(black,.934,2.551,.084,.336,.648,'x',12)
            box(iron,1.124,2.445,.143,.53,.582,1.291,.066)
            box(face,1.161,2.434,.185,.621,.575,.997,.084)
            box(paint,1.173,2.434,.442,.627,.593,.131,.028)
            with pose((1.464,2.428,.067),(0,-90,0)):grille(0,0,0,.48,.328)
            box(coal,1.124,2.422,.693,.454,.379,.289,.039)
            hatches(1.131,2.416,.843,.341,.122,4,paint)
            # Compact open fork-shaped emitter.
            cyl(coal,1.13,2.427,-.527,.27,.511,'z',12)
            cyl(steel,1.13,2.427,-.68,.282,.147,'z',12)
            cyl(black,1.13,2.427,-.907,.204,.445,'z',10)
            cyl(glow,1.13,2.427,-1.123,.139,.101,'z',10)
            for j in [-1,1]:
                box(iron,1.13+j*.207,2.427,-1.053,.169,.309,.831,.028)
                box(face,1.13+j*.207,2.427,-1.379,.189,.322,.247,.032)
                box(glow,1.13+j*.207,2.427,-1.506,.07,.192,.043,.011)
            socket('Muzzle'+s,(1.13,2.427,-1.552),'Hull')

def output(kind):
    f.assemble()
    bpy.ops.export_scene.gltf(filepath=str(f.DEST/(kind+'.glb')),export_format='GLB',export_yup=True,export_animations=False,export_vertex_color='MATERIAL',export_cameras=False,export_lights=False)
    # Studio lights and camera are saved only to the editable .blend.
    sc=bpy.context.scene
    sc.world=bpy.data.worlds.new('Studio')
    sc.world.use_nodes=True
    sc.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.427,.491,.613,1)
    center=V((0,0,.836 if kind=='mote' else 1.756))
    for p,e,c in [((-3,4,6),560,(1,.88,.75)),((3,2,5),293,(.61,.79,1)),((2,-4,6),796,(.84,.91,1))]:
        bpy.ops.object.light_add(type='AREA',location=p)
        lamp=bpy.context.object
        lamp.rotation_euler=(center-V(p)).to_track_quat('-Z','Y').to_euler()
        lamp.data.energy=e;lamp.data.size=4;lamp.data.color=c
    bpy.ops.object.camera_add(location=(-2.45,5.796,3.31) if kind=='mote' else (-3.45,6.85,3.766))
    cam=bpy.context.object
    sc.camera=cam;cam.data.lens=58 if kind=='mote' else 52
    cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.engine='CYCLES';sc.cycles.samples=7;sc.cycles.max_bounces=2
    sc.render.resolution_x=sc.render.resolution_y=704
    sc.render.resolution_percentage=100
    sc.view_settings.look='AgX - Medium High Contrast'
    bpy.ops.object.select_all(action='DESELECT')
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.overlay.show_overlays=False
            sp.shading.color_type='VERTEX'
            sp.region_3d.view_perspective='CAMERA'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(f.ART/(kind+'.blend')),compress=True)
    print('Finished',kind,flush=True)

if __name__=='__main__':
    for name,model in [('mote',mote),('sentry',sentry)]:
        init(name);model();output(name)
