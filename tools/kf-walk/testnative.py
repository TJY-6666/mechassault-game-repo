import bpy,sys,json,numpy as np,time
from pathlib import Path
from mathutils import Vector,Matrix
base=Path(__file__).parent
out=base.parents[1]/'art/KitFox/Walk'
bpy.ops.wm.open_mainfile(filepath=str(out/'KitFox-Walk.blend'),load_ui=False)
sc=bpy.context.scene
rig=next(o for o in sc.objects if o.type=='ARMATURE')
assert len(rig.data.bones)==17
print('actions',[(a.name,a.frame_range[:]) for a in bpy.data.actions])
print('textures',[tuple(x.size) for x in bpy.data.images if x.packed_file])
info=json.loads((base/'bones.json').read_text())
poses=np.load(base/'baked.npy')
print('modifiers',len([o for o in sc.objects if o.type=='MESH' and o.modifiers]))
for f in [1,11,24,31,32,37,40,44,48,57,60,61,92,121,163,180]:
 sc.frame_set(f)
 t=(f-1)%60
 dy=((f-1)//60)*4.26
 dg=bpy.context.evaluated_depsgraph_get()
 err=0
 for o in sc.objects:
  if o.type!='MESH' or not o.modifiers:continue
  i=info['names'].index(o['driven_by']);actual=o.evaluated_get(dg)
  for idx in [0,len(o.data.vertices)//2,-1]:
   trial=poses[t,i]@np.array([*o.data.vertices[idx].co,1]);trial[1]-=dy
   err=max(err,(Vector(trial[:3])-actual.data.vertices[idx].co).length)
 print('FRAME',f,'sample error',err,'camera',sc.camera.matrix_world.translation,flush=True)
 assert err<.0001
motion=rig.animation_data.action
rig.animation_data.action=next(a for a in bpy.data.actions if a.name.startswith('02'))
assert len(rig.animation_data.action.fcurves)>100
worst=0.
for j in list(range(1,62))+[82,108,132,179,180]:
 sc.frame_set(j)
 for ni,key in enumerate(info["names"]):
  p=rig.pose.bones[key]
  skin=np.asarray(p.matrix@p.bone.matrix_local.inverted())
  goal=poses[(j-1)%60,ni].copy()
  goal[1,3]-=poses[(j-1)%60,0,1,3]
  worst=max(worst,abs(skin-goal).max())
print("In-place maximum error",worst,flush=True)
assert worst<.00005
rig.animation_data.action=motion
print("Total character triangles",sum(len(o.data.polygons) for o in sc.objects if o.type=='MESH' and o.modifiers),flush=True)


sc.frame_set(11)
sc.cycles.samples=8;sc.cycles.use_denoising=True;sc.render.resolution_percentage=67
sc.render.filepath=str(base/'native.png')
bpy.ops.render.render(write_still=True)
