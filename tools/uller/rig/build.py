"""Rebuild the editable Blender rig and bake four glTF skins from the same poses."""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import skin
from controls import skeleton
from motion import pose_test
from parts import CACHE, GAME, OUT, parts

# Convert Blender world space to glTF. Bone +Y is the long axis. Socket +Z
# points outward in exported GLBs so clients can use it as the launch vector.
C = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]], float)


def sample(sc, rig):
    names = [
        b.name for b in rig.data.bones if not b.name.startswith(("CTRL.", "Anchor."))
    ]
    parents = [
        names.index(rig.data.bones[n].parent.name) if n != "Root" else -1 for n in names
    ]
    axes = np.array([C if n.startswith("Socket.") else np.eye(4) for n in names])
    bind = C @ np.array([rig.data.bones[k].matrix_local for k in names]) @ axes
    poses = []
    for frame in range(1, 362):
        sc.frame_set(frame)
        poses.append(C @ np.array([rig.pose.bones[k].matrix for k in names]) @ axes)
    poses = np.array(poses)
    sc.frame_set(1)
    assert np.max(abs(poses[0] - bind)) < 1e-5
    assert np.max(abs(poses[-1] - poses[0])) < 1e-5
    np.savez(CACHE / "motion.npz", names=names, parents=parents, bind=bind, poses=poses)
    print("Sampled", len(names), "joints and sockets", flush=True)
    return names, parents, bind, poses


def attach(col, rig, blocks, material):
    v = np.vstack([v for _, v, _ in blocks])
    offset = 0
    faces = []
    mesh = bpy.data.meshes.new("Uller | " + col.name)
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


def main():
    bpy.ops.wm.open_mainfile(
        filepath=str(GAME / "Uller-LODs.blend"), load_ui=False, use_scripts=False
    )
    sc = bpy.context.scene
    sc.name = "Uller | Rig"
    cols = [bpy.data.collections[f"LOD{i}"] for i in range(4)]
    materials = [
        next(o.data.materials[0] for o in c.objects if o.type == "MESH") for c in cols
    ]
    for c in [*cols, bpy.data.collections["Collision"]]:
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(bpy.data.collections["Collision"])
    bpy.ops.object.select_all(action="DESELECT")
    rig = skeleton(sc)
    pose_test(sc, rig)
    rig["Controls"] = (
        "Pose mode: pelvis translation, X/Z chassis, X shoulders and pods, local Y recoil. Foot IK targets use Y/Z. Shoulder stroke adds suspension travel."
    )
    rig["Motion"] = (
        "Joint inspection at 30 fps. Frame 361 repeats frame 1. Mute the action for manual posing."
    )
    samples = sample(sc, rig)
    for level, col in enumerate(cols):
        blocks, doc, images = parts(level)
        path = skin.write(level, blocks, doc, images, *samples)
        print(path, flush=True)
        attach(col, rig, blocks, materials[level])
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    sc["Display"] = (
        "Switch LOD collections with viewport/render toggles. Show overlays to pose controls."
    )
    sc.render.filepath = "//renders/Rig.png"
    for scr in bpy.data.screens:
        for area in scr.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.overlay.show_overlays = False
                space.shading.color_type = "TEXTURE"
                space.region_3d.view_location = (0, 0, 0)
                space.region_3d.view_rotation = Vector(
                    (1.75, -2.9, 0.69)
                ).to_track_quat("Z", "Y")
                space.region_3d.view_distance = 1.75
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.select_all(action="DESELECT")
    rig.data.bones.active = rig.data.bones["Chassis"]
    sc.frame_set(1)
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "Uller-Rig.blend"), compress=True)


if __name__ == "__main__":
    main()
