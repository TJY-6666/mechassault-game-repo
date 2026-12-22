"""Reopen the deliverable with scripts disabled and test live constraints and weights."""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from math import radians

from parts import OUT, SIDES
from source import open_glb

bpy.ops.wm.open_mainfile(
    filepath=str(OUT / "Uller-Rig.blend"), load_ui=False, use_scripts=False
)
sc = bpy.context.scene
(rig,) = [o for o in sc.objects if o.type == "ARMATURE"]
p = rig.pose.bones
assert len([i for i in bpy.data.images if i.packed_file]) == 12
assert len(rig.animation_data.drivers) == 8
assert all(
    d.driver.is_valid and d.driver.is_simple_expression
    for d in rig.animation_data.drivers
)
for level in range(4):
    (obj,) = bpy.data.collections[f"LOD{level}"].objects
    assert obj.parent == obj.modifiers[0].object == rig
    assert all(
        len(v.groups) == 1 and v.groups[0].weight == 1 for v in obj.data.vertices
    )
    doc, _, read = open_glb(OUT / f"Uller-Rig-LOD{level}.glb")
    pr = doc["meshes"][0]["primitives"][0]
    assert len(obj.data.polygons) * 3 == len(read(pr["indices"]))
    print("Rigid", obj.name, len(obj.data.vertices), len(obj.vertex_groups))
    # Verify every vertex of the actual saved modifier against its joint matrix.
    bpy.data.collections[f"LOD{level}"].hide_viewport = False
    ids = np.array([v.groups[0].group for v in obj.data.vertices])
    src = np.empty((len(ids), 3), "f")
    obj.data.vertices.foreach_get("co", src.ravel())
    for frame in [1, 107, 134, 221, 305]:
        sc.frame_set(frame)
        evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        dst = np.empty_like(src)
        evaluated.data.vertices.foreach_get("co", dst.ravel())
        mat = np.array(
            [
                p[g.name].matrix @ rig.data.bones[g.name].matrix_local.inverted()
                for g in obj.vertex_groups
            ]
        )
        ref = (mat[ids, :3, :3] @ src[:, :, None]).squeeze(-1) + mat[ids, :3, 3]
        assert np.max(abs(dst - ref)) < 1e-6
    bpy.data.collections[f"LOD{level}"].hide_viewport = level != 0

drift = 0
for frame in range(1, 362):
    sc.frame_set(frame)
    for s in SIDES:
        drift = max(drift, (p["CTRL.Foot" + s].head - p["Ankle" + s].head).length)
        assert (
            p["CTRL.Foot" + s]
            .matrix.to_quaternion()
            .rotation_difference(p["Ankle" + s].matrix.to_quaternion())
        ).angle < 0.002
        assert p["Rod" + s].location.y >= 0 and p["Rod" + s].location.y <= 0.02001
print("Max ankle target error", drift)
assert drift < 2e-6
# End stops and live pose controls, independent of keyed poses.
rig.animation_data.action = None
for b in p:
    b.matrix_basis = Matrix.Identity(4)
    if "stroke" in b:
        b["stroke"] = 0.0
bpy.context.view_layer.update()
for s in SIDES:
    for name, channel, axis, lo, hi in [
        ("Shoulder" + s, "rotation_euler", 0, radians(-33), radians(9)),
        ("Pod" + s, "rotation_euler", 0, radians(-12), radians(12)),
        ("Chassis", "rotation_euler", 2, radians(-30), radians(30)),
        ("Chassis", "rotation_euler", 0, radians(-3), radians(3)),
        ("Lower" + s, "location", 1, 0, 0.013 if s == ".R" else 0.005),
    ]:
        b = p[name]
        for value, expected in [(-1, lo), (1, hi)]:
            getattr(b, channel)[axis] = value
            bpy.context.view_layer.update()
            local = rig.convert_space(
                pose_bone=b, matrix=b.matrix, from_space="POSE", to_space="LOCAL"
            )
            actual = (
                local.to_euler() if channel == "rotation_euler" else local.translation
            )[axis]
            assert abs(actual - expected) < 1e-5, (name, actual, expected)
        getattr(b, channel)[axis] = 0.0
    b = p["Shoulder" + s]
    b["stroke"] = 0.017
    rig.update_tag()
    bpy.context.view_layer.update()
    assert abs(p["Rod" + s].location.y - 0.017) < 1e-6
    b["stroke"] = 0.0
    rig.update_tag()
    for height in [-0.022, 0, 0.007]:
        for forward in [-0.01, 0, 0.015]:
            p["Pelvis"].location = (0, forward, height)
            for y, z in [
                (-0.09, 0),
                (0.06, 0),
                (0, 0.05),
                (-0.09, 0.05),
                (0.06, 0.05),
                (0, 0),
            ]:
                p["CTRL.Foot" + s].location = Vector((0, y, z))
                bpy.context.view_layer.update()
                err = (p["CTRL.Foot" + s].head - p["Ankle" + s].head).length
                assert err < 2.0e-5, (s, height, forward, y, z, err)
    p["Pelvis"].location = (0, 0, 0)
    p["CTRL.Foot" + s].location = (0, 0, 0)
print("PASS live constraints, armature weights and end stops")
