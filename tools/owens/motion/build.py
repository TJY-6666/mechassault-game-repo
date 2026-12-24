"""Author foot controls, mechanical poses and the glTF animation library from the same rig."""

import os

import bpy
import numpy as np
import profile_owens as cfg

# isort: split
import editor
import skin
from assets import parts
from mathutils import Vector
from rig import inputs, skeleton
from sequence import LIB, evaluate, ry, vec


def compose(sc, curves):
    from copy import copy

    delta = vec()
    yaw = 0
    samples = []
    sc.timeline_markers.clear()
    for name in LIB["playlist"]:
        sc.timeline_markers.new(name, frame=len(samples) + 1)
        for pose in curves[name]:
            p = copy(pose)
            p.delta = delta + ry(yaw) @ pose.delta
            p.yaw = yaw + pose.yaw
            samples.append(p)
        final = samples.pop()
        delta, yaw = final.delta, final.yaw
    samples.append(final)
    return samples


def tracks(rig, samples):
    data = [inputs(p) for p in samples]
    channels = []
    for key in data[0]:
        b = rig.pose.bones[key]
        if data[0][key][0] is not None:
            values = np.array([d[key][0] for d in data])
            channels.append((b.path_from_id("location"), key, values))
        if data[0][key][1] is not None:
            values = skin.quaternions(np.array([d[key][1] for d in data]))[
                :, [3, 0, 1, 2]
            ]
            channels.append((b.path_from_id("rotation_quaternion"), key, values))
    return channels


def main():
    bpy.ops.wm.open_mainfile(
        filepath=str(cfg.GAME / f"{cfg.MODEL}-LODs.blend"),
        load_ui=False,
        use_scripts=False,
    )
    sc = bpy.context.scene
    sc.name = f"{cfg.MODEL} | Motion"
    sc.render.fps = cfg.FPS
    sc.render.fps_base = 1.0
    cols = [bpy.data.collections["LOD" + str(i)] for i in range(4)]
    materials = [
        next(o.data.materials[0] for o in c.objects if o.type == "MESH") for c in cols
    ]
    for c in [*cols, bpy.data.collections["Collision"]]:
        for ob in list(c.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.collections.remove(bpy.data.collections["Collision"])
    bpy.ops.object.select_all(action="DESELECT")
    rig = skeleton(sc)
    rig.animation_data_create()
    names, parents, axes, bind = editor.skeleton(rig)
    assert len(names) == cfg.JOINT_COUNT and names[0] == "Root"
    assert np.allclose(bind[names.index("Root")], np.eye(4), atol=1e-6)
    samples = {}
    clips = {}
    for clip in LIB["clips"]:
        name = clip["name"]
        q = samples[name] = [evaluate(clip, i) for i in range(clip["frames"] + 1)]
        rig.animation_data.action = editor.action(name, tracks(rig, q))
        poses = clips[name] = editor.sample(sc, rig, names, axes, len(q))
        # Independently check Blender's two-bone IK against the analytic reverse-knee solution.
        err = 0
        for i, p in enumerate(q):
            local = np.linalg.inv(poses[i, 0]) @ poses[i]
            for s in cfg.SIDES:
                h, _, k, _, a, *_ = p.leg(s)
                for n, pos in [("Thigh", h), ("Shin", k), ("Foot", a)]:
                    err = max(
                        err, np.linalg.norm(local[names.index(n + s), :3, 3] - pos)
                    )
        print(name, len(q), err, flush=True)
        assert err < 3e-6
    sequence = compose(sc, samples)
    review = editor.action(f"{cfg.MODEL} Motion Review", tracks(rig, sequence))
    rig.animation_data.action = review
    sc.frame_start = 1
    sc.frame_end = len(sequence) - 1
    combined = editor.sample(sc, rig, names, axes, len(sequence))
    np.savez(
        cfg.CACHE / "rig.npz",
        names=names,
        parents=parents,
        bind=bind,
        review=combined,
        **clips,
    )
    if os.getenv("POSES_ONLY"):
        return
    for i, col in enumerate(cols):
        blocks, doc, images = parts(cfg, i)
        editor.attach(col, rig, blocks, materials[i])
        skin.write(
            cfg.OUT / f"{cfg.MODEL}-Motion-LOD{i}.glb",
            cfg.FPS,
            blocks,
            doc,
            images,
            names,
            parents,
            bind,
            clips,
        )
    rig["Controls"] = (
        "Root, Pelvis, Chassis, Shoulder and Pod. Move CTRL.Foot and CTRL.Knee to pose each leg. Cylinder and Piston aim at opposite pins."
    )
    rig["Socket notes"] = "Geometric axes only. No weapon assignment."
    sc["Preview"] = (
        "30 fps. Review follows the playlist. Switch LOD collections individually. Pose controls under Drive."
    )
    camera = sc.camera
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 1.24
    view = Vector((-1.8, -3, 0.66))
    camera.rotation_euler = (-view).to_track_quat("-Z", "Y").to_euler()
    for i, pose in enumerate(combined):
        camera.location = view + Vector((pose[0, 0, 3], -pose[0, 2, 3], 0))
        camera.keyframe_insert("location", frame=i + 1)
    sc.frame_set(1)
    sc.render.filepath = f"//{cfg.MODEL}-Motion.png"
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(
        filepath=str(cfg.OUT / f"{cfg.MODEL}-Motion.blend"), compress=True
    )
    print(sc.frame_end, "frames", len(clips), "clips", len(names), "joints")


if __name__ == "__main__":
    main()
