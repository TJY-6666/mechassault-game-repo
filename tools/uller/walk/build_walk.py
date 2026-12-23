"""Bake a forward action and its treadmill counterpart on a copy of the rig."""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export_walk import export
from gait import CACHE, DIST, FPS, FRAMES, OUT, RIG, SIDES, body, chest, leg, upper

C = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]], float)


def prepare(rig):
    p = rig.pose.bones
    rig.animation_data.action = None
    for b in p:
        b.matrix_basis = Matrix.Identity(4)
        if "stroke" in b:
            b["stroke"] = 0.0
    for name in ["Pelvis", "Chassis"] + [
        k + s for s in SIDES for k in ["CTRL.Foot", "Thigh", "Shin", "Ankle"]
    ]:
        b = p[name]
        for c in b.constraints:
            c.mute = True
        b.lock_rotation = (False, False, False)
        b.rotation_mode = "QUATERNION"
    p["Pelvis"].lock_location = (False, False, False)
    return p


def animate(sc, rig, travel):
    p = prepare(rig)
    rest = {
        b.name: C[:3, :3] @ np.array(b.matrix_local)[:3, :3] for b in rig.data.bones
    }
    prev = {}
    for i in range(FRAMES + 1):
        t = i / FPS

        def key(name, attr, val, frame=i + 1):
            b = p[name]
            setattr(b, attr, val)
            b.keyframe_insert(attr, frame=frame, group=name)

        def orient(name, rotation, parent=None):
            if parent is None:
                parent = np.eye(3)
            basis = rest[name]
            q = Matrix(basis.T @ parent.T @ rotation @ basis).to_quaternion()
            if name in prev and q.dot(prev[name]) < 0:
                q.negate()
            prev[name] = q
            key(name, "rotation_quaternion", q)

        key("Root", "location", (0, -DIST * i / FRAMES if travel else 0, 0))
        offset, pelvis = body(t)
        key("Pelvis", "location", rest["Pelvis"].T @ offset)
        orient("Pelvis", pelvis)
        orient("Chassis", chest(t), pelvis)
        for s in SIDES:
            _h, thigh, _k, shin, a, shoe, _, _angles = leg(t, s)
            orient("Thigh" + s, thigh, pelvis)
            orient("Shin" + s, shin, thigh)
            orient("Ankle" + s, shoe, shin)
            control = "CTRL.Foot" + s
            key(
                control,
                "location",
                rest[control].T
                @ (a - (C @ np.array(p[control].bone.matrix_local))[:3, 3]),
            )
            orient(control, shoe)
            shoulder, cradle, stroke = upper(t, s)
            key("Shoulder" + s, "rotation_euler", (shoulder, 0, 0))
            key("Pod" + s, "rotation_euler", (cradle, 0, 0))
            # Bake the same shoulder and pitch response as the editable rig so
            # players without custom property support get identical suspension.
            travel_y = min(0.02, stroke + abs(shoulder) * 0.021 + abs(cradle) * 0.058)
            key("Rod" + s, "location", (0, travel_y, 0))
    action = rig.animation_data.action
    action.name = "Walk Forward" if travel else "Walk In Place"
    action.use_fake_user = True
    for curve in action.fcurves:
        for keyframe in curve.keyframe_points:
            keyframe.interpolation = "LINEAR"
    return action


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
    for i in range(FRAMES + 1):
        sc.frame_set(i + 1)
        pose = C @ np.array([rig.pose.bones[k].matrix for k in names]) @ axes
        for s in SIDES:
            target = leg(i / FPS, s)[4] + [0, 0, DIST * i / FRAMES]
            assert (
                np.linalg.norm(pose[names.index("Ankle" + s), :3, 3] - target) < 1.0e-6
            ), (i, s)
        poses.append(pose)
    poses = np.array(poses)
    delta = poses[-1] - poses[0]
    delta[:, 2, 3] -= DIST
    assert abs(delta).max() < 2e-6, abs(delta).max()
    np.savez(CACHE / "motion.npz", names=names, parents=parents, bind=bind, poses=poses)
    return names, parents, bind, poses


def main():
    bpy.ops.wm.open_mainfile(
        filepath=str(RIG / "Uller-Rig.blend"), load_ui=False, use_scripts=False
    )
    sc = bpy.context.scene
    (rig,) = [o for o in sc.objects if o.type == "ARMATURE"]
    for driver in rig.animation_data.drivers:
        driver.mute = True
    sc.frame_start = 1
    sc.frame_end = FRAMES
    sc.render.fps = FPS
    sc.frame_set(1)
    sc.name = "Uller | Walk"
    sc.timeline_markers.clear()
    for i, label in [
        (0, "L contact"),
        (4, "Load L"),
        (6, "R release"),
        (30, "R contact"),
        (34, "Load R"),
        (36, "L release"),
        (60, "Cycle"),
    ]:
        sc.timeline_markers.new(label, frame=i + 1)
    animate(sc, rig, False)
    animate(sc, rig, True)
    data = sample(sc, rig)
    for level in range(4):
        export(level, *data)
    sc.frame_set(1)
    sc.camera.data.ortho_scale = 1.26
    sc.camera.location = Vector((2.56, -1.99, 0.33))
    sc.camera.rotation_euler = (-sc.camera.location).to_track_quat("-Z", "Y").to_euler()
    for i in [0, FRAMES]:
        sc.camera.location.y = -1.99 - i * DIST / FRAMES
        sc.camera.keyframe_insert("location", frame=i + 1, index=1)
    for curve in sc.camera.animation_data.action.fcurves:
        for k in curve.keyframe_points:
            k.interpolation = "LINEAR"
    sc.frame_set(1)
    rig["Controls"] = (
        "Walk legs use baked spatial IK. Rear hydraulic tracking remains live, arm strokes are baked. Use Rig/Uller-Rig.blend for live foot IK."
    )
    rig["Motion"] = (
        "Walk Forward and Walk In Place. Left foot lands at frame 1, right at 31. Frame 61 is the next cycle."
    )
    sc.render.filepath = "//frames/Walk-"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "Uller-Walk.blend"), compress=True)


if __name__ == "__main__":
    main()
