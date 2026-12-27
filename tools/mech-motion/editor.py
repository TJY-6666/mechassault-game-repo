"""Rigid mesh assembly and sampled Blender actions."""

import bpy
import numpy as np

C = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]], float)


def attach(col, rig, blocks, material):
    v = np.vstack([v for _, v, _ in blocks])
    offset = 0
    faces = []
    mesh = bpy.data.meshes.new(rig.name + " | " + col.name)
    obj = bpy.data.objects.new(mesh.name, mesh)
    col.objects.link(obj)
    obj.parent = rig
    obj.data.materials.append(material)
    for key, vertices, tri in blocks:
        faces.append(tri + offset)
        offset += len(vertices)
    faces = np.vstack(faces)
    # GLB is split along UV seams. Weld matching positions within each rigid
    # shell, keeping normals and UV data on the original face corners.
    positions = []
    remap = []
    start = 0
    for key, vertices, tri in blocks:
        p, ids = np.unique(vertices[:, :3].astype("f"), axis=0, return_inverse=True)
        positions.append(p)
        remap.append(ids.ravel() + start)
        start += len(p)
    p = np.vstack(positions) @ C[:3, :3]
    loops = faces.ravel()
    mesh.from_pydata(
        p.tolist(), [], np.concatenate(remap)[faces].tolist(), shade_flat=False
    )
    mesh.update()
    assert len(mesh.polygons) == len(faces)
    mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
    uv = v[loops, 6:8].copy()
    uv[:, 1] = 1 - uv[:, 1]
    layer = mesh.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", np.ascontiguousarray(uv, "f").ravel())
    mesh.normals_split_custom_set((v[loops, 3:6] @ C[:3, :3]).tolist())
    start = 0
    for (key, _, _), points in zip(blocks, positions):
        assert rig.data.bones[key].use_deform
        g = obj.vertex_groups.get(key) or obj.vertex_groups.new(name=key)
        g.add(list(range(start, start + len(points))), 1.0, "REPLACE")
        start += len(points)
    mod = obj.modifiers.new("Rigid • 1 joint per vertex", "ARMATURE")
    mod.object = rig
    mod.use_bone_envelopes = False
    mod.use_vertex_groups = True
    mod.use_deform_preserve_volume = False
    print(
        col.name,
        len(mesh.vertices),
        len(mesh.polygons),
        "faces",
        len(obj.vertex_groups),
        "weighted bones",
        flush=True,
    )


def action(name, channels):
    a = bpy.data.actions.new(name)
    a.use_fake_user = True
    for path, group, values in channels:
        for axis, column in enumerate(values.T):
            f = a.fcurves.new(path, index=axis, action_group=group)
            f.keyframe_points.add(len(column))
            f.keyframe_points.foreach_set(
                "co",
                np.column_stack([np.arange(1, len(column) + 1), column])
                .astype("f")
                .ravel(),
            )
            for point in f.keyframe_points:
                point.interpolation = "LINEAR"
            f.update()
    return a


def skeleton(rig):
    names = [
        b.name for b in rig.data.bones if not b.name.startswith(("CTRL.", "Anchor."))
    ]
    parents = [
        names.index(rig.data.bones[n].parent.name) if n != "Root" else -1 for n in names
    ]
    axes = np.array([C if n.startswith("Socket.") else np.eye(4) for n in names])
    # Keep exported +Y pointing to the opposite pin, even when Blender
    # tracks via -Y. This proper rotation is applied to bind and pose alike.
    for i, name in enumerate(names):
        if rig.data.bones[name].get("reverse_piston_axis"):
            axes[i] = np.diag([1, -1, -1, 1])
    bind = C @ np.array([rig.data.bones[k].matrix_local for k in names]) @ axes
    return names, parents, axes, bind


def sample(sc, rig, names, axes, count):
    result = []
    for i in range(count):
        sc.frame_set(i + 1)
        result.append(C @ np.array([rig.pose.bones[k].matrix for k in names]) @ axes)
    return np.array(result)
