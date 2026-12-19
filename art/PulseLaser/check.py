"""Inspect contacts between visible solids and check that the source loads."""
import bpy,bmesh
from mathutils.bvhtree import BVHTree
from mathutils import Vector
dg=bpy.context.evaluated_depsgraph_get()
sc=bpy.context.scene
collection=next(c for c in sc.collection.children if 'Model' in c.name)
assert len(collection.children)==7
assert sc.camera
trees={};parents={};bb={};nms=[]
def group(x):
    while parents[x]!=x:x=parents[x]
    return x
for o in collection.all_objects:
    if o.type not in {'MESH','CURVE'}:continue
    e=o.evaluated_get(dg)
    bm=bmesh.new()
    bm.from_mesh(e.to_mesh())
    e.to_mesh_clear()
    # Evaluated capped curves have separate rings at the two cap seams.
    if o.type=="CURVE":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-6)
    bm.transform(e.matrix_world)
    if any(not ed.is_manifold for ed in bm.edges):nms.append(o.name)
    trees[o]=BVHTree.FromBMesh(bm,epsilon=0.0002)
    vs=[v.co.copy() for v in bm.verts]
    bb[o]=[(min(v[i] for v in vs),max(v[i] for v in vs)) for i in range(3)]
    bm.free()
    parents[o]=o
    for other in trees:
        if group(o)==group(other):continue
        if any(a>y+.0002 or x>b+.0002 for (a,b),(x,y) in zip(bb[o],bb[other])):continue
        if trees[o].overlap(trees[other]):parents[group(o)]=group(other)
from collections import defaultdict
comp=defaultdict(list)
for o in trees:comp[group(o)].append(o)
print('MODEL',len(trees),'solids',len(comp),'contact groups. Open edge meshes',nms)
for k,objs in sorted(comp.items(),key=lambda i:-len(i[1])):
    if len(objs)<100:print('CHECK',len(objs),objs[0].name, *(round(a,4) for a in objs[0].matrix_world.translation))
assert not any(im.source=='FILE' and im.filepath for im in bpy.data.images)



