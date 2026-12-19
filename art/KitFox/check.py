"""Run with blender -b KitFox.blend --python-exit-code 1 -P check.py.

Only evaluated, temporary mesh copies are inspected. No scene edits or saves.
"""
import math
from collections import defaultdict

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TOL = 0.0002
model = bpy.context.scene.collection.children["KX-30 | Model"]
objects = set(model.all_objects)
solids = {o for o in objects if o.type in {"MESH", "CURVE"}}
errors = []


def check(condition, message):
    if not condition:
        errors.append(message)


# Follow dependencies from the model only. Studio props and the floor are
# outside this graph, even if both collections use the same materials.
refs = defaultdict(set)
for dep, users in bpy.data.user_map().items():
    for user in users:
        refs[user].add(dep)
deps = set()
pending = [model, *objects]
while pending:
    item = pending.pop()
    if item not in deps:
        deps.add(item)
        pending.extend(refs[item] - deps)
paths = bpy.data.file_path_map(subset=list(deps), include_libraries=True)
for data, files in paths.items():
    if files and not getattr(data, "packed_file", None):
        errors.append(f"External dependency on {data.name}: {sorted(files)}")

check(len(model.children) >= 10, "Missing section collections")
roots = [o for o in objects if not o.parent]
check(len(roots) == 1 and roots[0].type == "EMPTY", f"Expected one root Empty, found {roots}")
pivots = {}
for section in model.children:
    members = solids.intersection(section.all_objects)
    check(members, f"Empty section {section.name}")
    parents = {o.parent for o in members}
    if len(parents) == 1 and None not in parents:
        pivot = parents.pop()
        pivots[section.name] = pivot
        parent = pivot.parent.name if pivot.parent else "(root)"
        print(f"SECTION  {section.name}    {len(members)} parts    parent {parent}")
    else:
        errors.append(f"{section.name} lacks a common section pivot")
for side in (".L", ".R"):
    chain = ["Chassis", "Femur" + side, "Tibia" + side, "Foot" + side]
    for parent, child in zip(chain, chain[1:]):
        if child in pivots:
            check(pivots[child].parent == pivots.get(parent), f"{child} must pivot under {parent}")
for o in objects:
    check(o in solids or o.type == "EMPTY", f"Unexpected {o.type} in model: {o.name}")
    if o.parent or o in solids:
        check(o.parent in objects and o.parent.type == "EMPTY", f"Missing model pivot for {o.name}")
    m = o.matrix_world
    check(all(math.isfinite(x) for row in m for x in row) and m.determinant() != 0,
          f"Invalid transform on {o.name}")


class Shell:
    """One connected surface. Two disconnected islands can share a Blender object."""

    def __init__(self, name, faces):
        indices = {}
        polygons = [[indices.setdefault(v, len(indices)) for v in f.verts] for f in faces]
        coords = [v.co.copy() for v in indices]
        self.name = name
        self.lo = Vector(tuple(map(min, zip(*coords))))
        self.hi = Vector(tuple(map(max, zip(*coords))))
        self.coords = coords
        self.tree = BVHTree.FromPolygons(coords, polygons, epsilon=TOL)
        self.group = self

    def root(self):
        while self.group is not self.group.group:
            self.group = self.group.group
        return self.group

    def touches(self, other):
        # A triangle overlap query can miss flush, coplanar faces.
        return any(self.tree.find_nearest(v, TOL)[0] is not None for v in other.coords)

    def contains(self, other):
        # A fully inset part can be connected without crossing the outer shell.
        if any(self.lo[i] > other.lo[i] or self.hi[i] < other.hi[i] for i in range(3)):
            return False
        origin = other.coords[0]
        direction = Vector((1, .387, .213)).normalized()
        inside = False
        while True:
            hit, _, _, _ = self.tree.ray_cast(origin, direction)
            if hit is None:
                return inside
            inside = not inside
            origin = hit + direction * (TOL * 2)


def inspect(o):
    obj = o.evaluated_get(graph)
    bm = bmesh.new()
    try:
        bm.from_mesh(obj.to_mesh())
        if o.type == "CURVE":
            # Blender duplicates rim vertices where evaluated curve caps meet.
            bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-6)
        bm.transform(obj.matrix_world)
        if not bm.faces or not all(math.isfinite(x) for v in bm.verts for x in v.co):
            errors.append(f"Empty or non-finite geometry: {o.name}")
            return
        bad = sum(not e.is_manifold for e in bm.edges)
        check(not bad, f"{o.name}: {bad} boundary or non-manifold edges")
        check(all(v.is_manifold for v in bm.verts), f"{o.name}: non-manifold or loose vertices")
        unseen = set(bm.faces)
        island = 0
        while unseen:
            stack = [unseen.pop()]
            faces = []
            while stack:
                face = stack.pop()
                faces.append(face)
                for edge in face.edges:
                    for neighbor in edge.link_faces:
                        if neighbor in unseen:
                            unseen.remove(neighbor)
                            stack.append(neighbor)
            island += 1
            name = o.name if island == 1 else f"{o.name} island {island}"
            shells.append(Shell(name, faces))
    finally:
        obj.to_mesh_clear()
        bm.free()


graph = bpy.context.evaluated_depsgraph_get()
shells = []
for obj in sorted(solids, key=lambda x: x.name):
    inspect(obj)

# Sweep on X to discard distant pairs before checking triangle contacts.
active = []
for a in sorted(shells, key=lambda s: s.lo.x):
    active = [b for b in active if b.hi.x + TOL >= a.lo.x]
    for b in active:
        if a.root() == b.root():
            continue
        if any(a.lo[i] > b.hi[i] + TOL or b.lo[i] > a.hi[i] + TOL for i in (1, 2)):
            continue
        if (a.tree.overlap(b.tree) or a.touches(b) or b.touches(a)
                or a.contains(b) or b.contains(a)):
            a.root().group = b.root()
    active.append(a)

groups = defaultdict(list)
for s in shells:
    groups[s.root()].append(s)
print(f"MODEL    {len(solids)} parts, {len(objects)-len(solids)} pivots, "
      f"{len(shells)} shells, contact groups: {len(groups)}")
if len(groups) > 1:
    for group in sorted(groups.values(), key=len, reverse=True):
        p = group[0]
        center = tuple(round(x, 4) for x in (p.lo+p.hi)*.5)
        print(f"GROUP    {len(group)} near {center}   " + ", ".join(s.name for s in group[:6]))
check(len(groups) == 1, f"Expected a single connected model, got {len(groups)} groups")

if shells:
    low = [min(s.lo[i] for s in shells) for i in range(3)]
    high = [max(s.hi[i] for s in shells) for i in range(3)]
    print("BOUNDS   XYZ", [round(n, 6) for n in low], "to", [round(n, 6) for n in high])
    check(abs(low[2]) <= TOL, f"Expected feet on Z=0, lowest Z is {low[2]}")
    for sign in (-1, 1):
        feet = [s for s in shells if abs(s.lo.z) <= TOL and sign*(s.lo.x+s.hi.x)/2 > TOL]
        check(feet, f"Missing grounded foot on {'+' if sign > 0 else '-'}X")
        print(f"GROUND   X{sign:+}   " + ", ".join(f"{s.name} Z={s.lo.z:.6f}" for s in feet))

if errors:
    for issue in errors:
        print("FAIL    ", issue)
    raise RuntimeError(f"Model failed {len(errors)} checks")
print("PASS     Closed, connected, grounded model with local dependencies and valid pivots")
