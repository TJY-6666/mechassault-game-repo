"""Assemble the segmented mesh and bake the reverse-joint solution in Blender 4.5 LTS."""
from pathlib import Path
import sys, bpy, math, time, numpy as np
from mathutils import Matrix, Vector, Quaternion
sys.path.insert(0,str(Path(__file__).parent))
from hardware import *
start=time.time()
def log(*msg):
 print(round(time.time()-start,1),*msg,flush=True)
bpy.ops.wm.open_mainfile(filepath=str(root/'Hi3D/KitFox-Hi3D.blend'),load_ui=False)
sc=bpy.context.scene;sc.name='KX-30   /   Ground test'
bpy.context.preferences.filepaths.save_version=0
source=next(o for o in sc.objects if o.type=='MESH')
paint=source.data.materials[0];paint.name='Kit Fox   |   Salvage PBR   •   8192'
data=source.data
bpy.data.objects.remove(source,do_unlink=True);bpy.data.meshes.remove(data)
def new_collection(name):
 c=bpy.data.collections.new(name);sc.collection.children.link(c)
 return c
body=new_collection('01    /    Hi3D   •   Panels')
details=new_collection('02    /    Actuators & joints')
rigcol=new_collection('03    /    Skeleton')
stage=new_collection('04    /    Review studio')
for c in list(sc.collection.children):
 if c not in [body,details,rigcol,stage] and not c.all_objects:bpy.data.collections.remove(c)
def newmaterial(label,hexcol,metal,roughness):
 m=bpy.data.materials.new(label)
 m.use_nodes=True;c=tuple((v/255.)**2.2 for v in bytes.fromhex(hexcol[1:]))+(1,)
 m.diffuse_color=c
 bs=m.node_tree.nodes['Principled BSDF']
 for name,value in [('Base Color',c),('Metallic',metal),('Roughness',roughness)]:bs.inputs[name].default_value=value
 return m
mats=[newmaterial(*spec) for spec in materials]
arm=bpy.data.armatures.new('KX-30   /   Rig')
rig=bpy.data.objects.new('Kit Fox  ·  Actuation',arm);rigcol.objects.link(rig)
arm.display_type='OCTAHEDRAL'
rig.show_in_front=True
bpy.context.view_layer.objects.active=rig
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
for k in names:
 b=arm.edit_bones.new(k);b.head=joints['heads'][k];b.tail=joints['tails'][k]
 b.use_connect=False
 parent=joints['parents'][k]
 if parent:b.parent=arm.edit_bones[parent]
 b.use_deform=k!='Travel'
bpy.ops.object.mode_set(mode='OBJECT')
for title,keys in [('Core',['Travel','Cabin','Pelvis']),('Legs',['Foot','Shin','Thigh']),('Arms',['UpperArm','Forearm']),('Hydraulics',['Ram','Slide'])]:
 sec=arm.collections.new(title)
 for b in arm.bones:
  if b.name.split('_')[0] in keys:
   sec.assign(b);b.color.palette={'Core':'THEME04','Legs':'THEME03','Arms':'THEME02','Hydraulics':'THEME09'}[title]
rig['Notes']='Forward is -Y. 1 step = 30 frames. 1 cycle = 60 frames. 2.13 m/s. Use the second action for in-place playback.'
rig['Source']='Hi3D / KitFox-Hi3D.glb'
def buildmesh(key,title,collection,V,F,slots,labels,uvs):
 me=bpy.data.meshes.new(title)
 for mat in slots:me.materials.append(mat)
 pts=np.ascontiguousarray(V[:,:3],dtype='f')
 verts,inv=np.unique(pts.view('V12').ravel(),return_index=False,return_inverse=True)
 vs=verts.view('f').reshape(-1,3);faces=inv.ravel()[F].astype('i')
 me.vertices.add(len(vs));me.vertices.foreach_set('co',vs.ravel())
 me.loops.add(faces.size);me.loops.foreach_set('vertex_index',faces.ravel())
 me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,faces.size,3,dtype='i'))
 me.polygons.foreach_set('material_index',np.array(labels,dtype='i'))
 me.update(calc_edges=True)
 if uvs:
  layer=me.uv_layers.new(name='Hi3D UV')
  uv=V[F.ravel(),3:5].copy();uv[:,1]=1-uv[:,1]
  layer.data.foreach_set('uv',uv.ravel())
  me.polygons.foreach_set('use_smooth',np.array(labels==0,dtype=bool))
 else:
  me.polygons.foreach_set('use_smooth',np.ones(len(F),dtype=bool))
  me.set_sharp_from_angle(angle=math.radians(35))
 me.update()
 obj=bpy.data.objects.new(title,me);collection.objects.link(obj)
 obj.parent=rig
 # One full-weight deform group per shell: rigid links remain separate editable solids.
 g=obj.vertex_groups.new(name=key)
 g.add(list(range(len(vs))),1.,'REPLACE')
 mod=obj.modifiers.new('Rigid linkage   |   '+key,'ARMATURE')
 mod.object=rig;mod.use_bone_envelopes=False;mod.use_vertex_groups=True
 obj['driven_by']=key
 log(title,len(vs),len(F))
for file in sorted((base/'solids').glob('*.npz')):
 s=np.load(file);V=s['V'];F=s['F'];ncap=int(s['cap']);labels=np.zeros(len(F),'i');labels[-ncap:]=1
 buildmesh(file.stem,'Shell    |    '+file.stem,body,V,F,[paint,mats[0]],labels,True)
for key,listparts in solid().items():
 vs=[];fs=[];ix=[];offset=0
 for i,V,F in listparts:
  vs.append(V);fs.append(F+offset);offset+=len(V);ix.extend([i]*len(F))
 buildmesh(key,'Link    |    '+key,details,np.concatenate(vs),np.concatenate(fs),mats,np.array(ix),False)
# Convert world skinning matrices to pose channels in each bone's bind frame.
sc.render.fps=30;sc.render.fps_base=1
sc.frame_start=1;sc.frame_end=180
M=np.load(base/'poses.npy')
B={k:arm.bones[k].matrix_local.copy() for k in names}
last={}
for t,matrices in enumerate(M):
 D={k:Matrix(v.tolist()) for k,v in zip(names,matrices)}
 for k in names:
  b=rig.pose.bones[k];parent=joints['parents'][k]
  loc=B[k].inverted()@(D[parent].inverted() if parent else Matrix.Identity(4))@D[k]@B[k]
  p,q,scal=loc.decompose()
  if k in last and q.dot(last[k])<0:q.negate()
  last[k]=q.copy()
  b.rotation_mode='QUATERNION'
  b.rotation_quaternion=q;b.location=p
  b.keyframe_insert(data_path='location',frame=t+1,group=k)
  b.keyframe_insert(data_path='rotation_quaternion',frame=t+1,group=k)
act=rig.animation_data.action;act.name='01   •   Stomp   |   Forward · 2.13 m-s'
act.use_fake_user=True
for fc in act.fcurves:
 for point in fc.keyframe_points:point.interpolation='LINEAR'
 loop=fc.modifiers.new('CYCLES')
 if 'Travel' in fc.data_path and 'location' in fc.data_path:
  loop.mode_before='REPEAT_OFFSET';loop.mode_after='REPEAT_OFFSET'
inplace=act.copy();inplace.name='02   •   Stomp   |   In place · 60 f';inplace.use_fake_user=True
for fc in inplace.fcurves:
 if 'Travel' in fc.data_path and 'location' in fc.data_path:
  for kp in fc.keyframe_points:kp.co.y=0.
  fc.update()
for t in range(0,180,30):
 sc.timeline_markers.new(('LEFT' if t%60==0 else 'RIGHT')+'   |   contact',frame=t+1)
 sc.timeline_markers.new('Load',frame=t+5)
 sc.timeline_markers.new('Passing',frame=t+16)
rig.update_tag()
actual=[]
for t in range(61):
 sc.frame_set(t+1)
 actual.append([np.array(rig.pose.bones[k].matrix@B[k].inverted()) for k in names])
actual=np.array(actual)
log('BAKE ERROR',np.max(abs(actual-M)))
assert np.max(abs(actual-M))<.00008
np.save(base/'baked.npy',actual)
sc.frame_set(1)
log('Pose baking complete')
# Renderable camera rig separate from mesh and armature
sc.render.engine='CYCLES';sc.cycles.samples=24;sc.cycles.use_denoising=True;sc.cycles.max_bounces=4
sc.render.resolution_x=1600;sc.render.resolution_y=1000;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.world=bpy.data.worlds.new('Cold sky');sc.world.use_nodes=True
bg=sc.world.node_tree.nodes['Background'];bg.inputs[0].default_value=(.214,.296,.391,1);bg.inputs[1].default_value=.625
sc.render.filepath='//frames/KX-30-'
camdata=bpy.data.cameras.new('Review   |   39.5 mm');camdata.lens=58;camdata.clip_end=450
cam=bpy.data.objects.new('Tracking camera',camdata);stage.objects.link(cam)
cam.location=(8.82,-15.93,6.16);cam.rotation_euler=(Vector((0,0,3.856))-cam.location).to_track_quat('-Z','Y').to_euler()
camdata.lens=39.5
sc.camera=cam
def follow(obj):
 con=obj.constraints.new('COPY_LOCATION')
 con.target=rig;con.subtarget='Travel'
 con.use_offset=True;con.use_x=False;con.use_z=False
for name,xyz,W,hue,size in [('Key',(-4.2,-5.5,11.34),1574,(1,.827,.645),5.1),('Sky',(5.71,-4.73,7.35),1003,(.724,.849,1),5.6),('Rim',(2.65,4.48,9.43),1673,(1,.933,.821),4)]:
 li=bpy.data.lights.new(name,'AREA');li.energy=W;li.shape='DISK';li.size=size;li.color=hue
 o=bpy.data.objects.new(name,li);stage.objects.link(o)
 o.location=xyz;o.rotation_euler=(Vector((0,0,4))-o.location).to_track_quat('-Z','Y').to_euler();follow(o)
follow(cam)
plane=bpy.data.meshes.new('Test track');plane.from_pydata([(-160,-160,-.003),(160,-160,-.003),(160,160,-.003),(-160,160,-.003)],[],[(0,1,2,3)])
floor=bpy.data.objects.new('Test track',plane);stage.objects.link(floor)
slate=newmaterial('Slate','#41474a',.21,.63);plane.materials.append(slate)
nodes=slate.node_tree.nodes;links=slate.node_tree.links
tex=nodes.new('ShaderNodeTexCoord');tex.location=(-985,0)
brick=nodes.new('ShaderNodeTexBrick');brick.location=(-646,0)
brick.inputs['Scale'].default_value=1.;brick.inputs['Mortar Size'].default_value=.009;brick.inputs['Mortar Smooth'].default_value=.004
brick.inputs['Brick Width'].default_value=3.;brick.inputs['Row Height'].default_value=2.
brick.inputs['Color1'].default_value=(.095,.11,.13,1);brick.inputs['Color2'].default_value=(.083,.094,.112,1);brick.inputs['Mortar'].default_value=(.017,.022,.026,1)
links.new(tex.outputs['Object'],brick.inputs['Vector']);links.new(brick.outputs['Color'],nodes['Principled BSDF'].inputs['Base Color'])
bpy.context.view_layer.update()
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   sp=area.spaces.active;sp.overlay.show_overlays=False
   sp.shading.type='SOLID';sp.shading.color_type='TEXTURE';sp.shading.light='STUDIO'
   sp.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
   sp.region_3d.view_distance=12.7;sp.region_3d.view_location=(0,0,4)
   sp.region_3d.view_perspective='CAMERA'
   sp.region_3d.view_camera_zoom=7.
sc.sync_mode='FRAME_DROP'
sc.frame_set(1)
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
assert len([im for im in bpy.data.images if im.packed_file])>=2
log('Writing editable master')
bpy.ops.wm.save_as_mainfile(filepath=str(out/'KitFox-Walk.blend'),compress=True)
log('Saved',out)
