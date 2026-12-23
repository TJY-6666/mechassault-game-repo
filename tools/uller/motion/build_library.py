"""Bake individual actions and a continuous review take, retaining the rig master."""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(1, str(Path(__file__).resolve().parents[1] / "walk"))
from build_walk import C, prepare
from export_walk import export_actions
from sequence import FPS, GROUND, LIB, OUT, SIDES, evaluate, g, ry, vec
from skin import local_tracks

CACHE = OUT.parents[2] / "tmp/uller-motion-data"
CACHE.mkdir(parents=True, exist_ok=True)
TAKE = "Uller Motion Review"


def poses_for(clip):
    result = []
    for i in range(clip["frames"] + 1):
        pose = evaluate(clip, i)
        for s in SIDES:
            angles = pose.leg(s)[-1][:3]
            assert np.all(angles >= [-17, -16, -5]) and np.all(
                angles <= [19, 12, 16]
            ), (clip["name"], i, s, angles)
        result.append(pose)
    return result


def tracks(rig, samples):
    """Generate local-space channels. Tracking constraints evaluate the rear struts."""
    p = rig.pose.bones
    bind = {b.name: C @ np.array(b.matrix_local) for b in rig.data.bones}
    rest = {k: m[:3, :3] for k, m in bind.items()}
    values = {}
    prev = {}

    def key(name, attr, val):
        values.setdefault((name, attr), []).append(tuple(val))

    def orient(name, rotation, parent=None):
        basis = rest[name]
        local = rotation if parent is None else parent.T @ rotation
        q = Matrix(basis.T @ local @ basis).to_quaternion()
        if name in prev and q.dot(prev[name]) < 0:
            q.negate()
        prev[name] = q
        key(name, "rotation_quaternion", q)

    for pose in samples:
        key("Root", "location", rest["Root"].T @ pose.delta)
        orient("Root", ry(pose.yaw))
        key("Pelvis", "location", rest["Pelvis"].T @ pose.shift)
        orient("Pelvis", pose.pelvis)
        orient("Chassis", pose.chest, pose.pelvis)
        for s in SIDES:
            _, thigh, _, shin, a, shoe, _, _ = pose.leg(s)
            orient("Thigh" + s, thigh, pose.pelvis)
            orient("Shin" + s, shin, thigh)
            orient("Ankle" + s, shoe, shin)
            ctrl = "CTRL.Foot" + s
            key(ctrl, "location", rest[ctrl].T @ (a - bind[ctrl][:3, 3]))
            orient(ctrl, shoe)
            shoulder, cradle, stroke = pose.arms[s]
            key("Shoulder" + s, "rotation_euler", (shoulder, 0, 0))
            key("Pod" + s, "rotation_euler", (cradle, 0, 0))
            length = min(0.02, stroke + abs(shoulder) * 0.021 + abs(cradle) * 0.058)
            key("Rod" + s, "location", (0, length, 0))
            for k in ["Upper", "Lower"]:
                key(k + s, "location", (0, pose.recoil.get(k + s, 0), 0))
    return [
        (p[n].path_from_id(attr), n, np.array(rows))
        for (n, attr), rows in values.items()
    ]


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
    bind = C @ np.array([rig.data.bones[k].matrix_local for k in names]) @ axes
    return names, parents, axes, bind


def sample(sc, rig, names, axes, count):
    result = []
    for i in range(count):
        sc.frame_set(i + 1)
        result.append(C @ np.array([rig.pose.bones[k].matrix for k in names]) @ axes)
    return np.array(result)


def encode(store, names, parents, bind, clips):
    # A single accessor for each shared time grid or repeated value stream.
    memo = {}

    def accessor(values):
        key = values.shape, values.astype("<f4").tobytes()
        if key not in memo:
            memo[key] = store(values)
        return memo[key]

    actions = []
    for name, pose in clips.items():
        times = accessor(np.arange(len(pose))[:, None] / FPS)
        clip = {"name": name, "channels": [], "samplers": []}
        for path, d in local_tracks(bind, pose, parents).items():
            for j in range(len(names)):
                samples = d[1:, j]
                if np.max(abs(samples - d[0, j])) < 1e-6:
                    continue
                clip["channels"].append(
                    {
                        "sampler": len(clip["samplers"]),
                        "target": {"node": j, "path": path},
                    }
                )
                clip["samplers"].append(
                    {
                        "input": times,
                        "output": accessor(samples),
                        "interpolation": "LINEAR",
                    }
                )
        actions.append(clip)
    return actions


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


def main():
    bpy.ops.wm.open_mainfile(
        filepath=str(g.RIG / "Uller-Rig.blend"), load_ui=False, use_scripts=False
    )
    sc = bpy.context.scene
    (rig,) = [o for o in sc.objects if o.type == "ARMATURE"]
    for driver in rig.animation_data.drivers:
        driver.mute = True
    bones = prepare(rig)
    bones["Root"].rotation_mode = "QUATERNION"
    names, parents, axes, bind = skeleton(rig)
    sc.render.fps = FPS
    sc.name = "Uller | Motion"
    sc.frame_start = 1
    clips = {}
    curves = {}
    for clip in LIB["clips"]:
        n = clip["name"]
        motion = curves[n] = poses_for(clip)
        rig.animation_data.action = action(n, tracks(rig, motion))
        poses = sample(sc, rig, names, axes, len(motion))
        err = np.max(
            abs(
                poses[:, 0, :3, 3]
                - bind[0, :3, 3]
                - np.array([p.delta for p in motion])
            )
        )
        assert err < 1e-6, (n, "root", err)
        for i, p in enumerate(motion):
            for s in SIDES:
                ankle = p.feet[s][0]
                expected = (
                    bind[0, :3, 3] + p.delta + ry(p.yaw) @ (ankle - bind[0, :3, 3])
                )
                assert (
                    np.linalg.norm(expected - poses[i, names.index("Ankle" + s), :3, 3])
                    < 1e-6
                ), (n, i, s)
        clips[n] = poses
        print("Baked", n, len(motion), flush=True)
    np.savez(
        CACHE / "motion.npz",
        names=names,
        parents=parents,
        bind=bind,
        poses=np.concatenate(list(clips.values())),
    )
    for level in range(4):
        export_actions(
            level,
            names,
            bind,
            OUT / f"Uller-Motion-LOD{level}.glb",
            {"fps": FPS, "ground": GROUND, "playlist": LIB["playlist"]},
            "Uller mechanical action library",
            lambda store: encode(store, names, parents, bind, clips),
        )
    samples = compose(sc, curves)
    rig.animation_data.action = action(TAKE, tracks(rig, samples))
    sc.frame_end = len(samples) - 1
    sc.camera.data.ortho_scale = 1.47
    home = Vector((2.42, -2.24, 0.54))
    sc.camera.rotation_euler = (-home).to_track_quat("-Z", "Y").to_euler()
    pan = np.array(
        [np.array(home) + C[:3, :3].T @ (p.delta * [1, 0.4, 1]) for p in samples]
    )
    sc.camera.animation_data_create().action = action(
        "Follow Review", [("location", "Follow", pan)]
    )
    sc.frame_set(1)
    rig["Controls"] = (
        "Baked leg IK and arm suspension. Rear hydraulic tracking is live. Edit in a copy."
    )
    rig["Motion"] = (
        "18 independent actions. Review combines all actions with continuous root motion. For individual actions use a standard viewport."
    )
    sc.render.filepath = "//frames/Motion-"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "Uller-Motion.blend"), compress=True)


if __name__ == "__main__":
    main()
