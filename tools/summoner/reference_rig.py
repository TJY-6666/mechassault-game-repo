"""Check the asymmetric linkage in Blender using measured reference landmarks.

Run with Python + bpy, never from an open production Blender scene.
All calculations are for layout. Repeat them on the recovered mesh before delivery.
"""

import json
import os
import sys
from pathlib import Path
from types import ModuleType

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
os.environ["MECH_ASSET"] = "Summoner"
sys.path[:0] = [
    str(ROOT / "tools" / x) for x in ("owens/motion", "mech-motion", "owens")
]
from variant import MODEL, MOUNTED, PARENTS, PROFILE


def profile(out):
    cfg = ModuleType("profile_owens")
    cfg.MODEL, cfg.PROFILE = MODEL, PROFILE
    cfg.DIST, cfg.JUMP = PROFILE["stride"], PROFILE["jump"]
    cfg.ROOT, cfg.OUT = ROOT, out
    cfg.FPS, cfg.GAUSS_FRAME, cfg.GROUND = 30, 14, -0.5
    cfg.SIDES = (".L", ".R")

    # Projected centre in front view x, height in front view y,
    # forward depth from the right view x (near rim at x=884).
    def point(x, y, z):
        return np.array([(x - 561) / 1322, (685 - y) / 1322, (z - 540) / 1300])

    pivots = {
        "Chassis": point(561, 597, 532),
        "Pelvis": point(561, 665, 532),
        "Roof": point(407, 265, 619),
        "Engine": point(561, 381, 344),
        "Tower": point(667, 212, 490),
    }
    cfg.mesh, cfg.SOCKETS, cfg.EXTRA = {}, {}, {}
    for s, sign in zip(cfg.SIDES, (1, -1)):
        for label, x, y, z in (
            ("Thigh", 163, 683, 517),
            ("Shin", 181, 934, 640),
            ("Foot", 189, 1200, 516),
            ("Shoulder", 246, 350, 485),
            ("Pod", 297, 540, 492),
            ("Jet", 123, 485, 381),
            ("UpperPin", 280, 827, 551),
            ("LowerPin", 297, 1065, 524),
        ):
            pivots[label + s] = point(561 + sign * x, y, z)
        for name, key in (("Cylinder", "UpperPin"), ("Piston", "LowerPin")):
            pivots[name + s] = pivots[key + s]
        cfg.mesh["Foot" + s] = np.array(
            [
                point(561 + sign * 189 + dx, 1346, d)
                for dx in (-105, 105)
                for d in (397, 758)
            ]
        )
        cfg.EXTRA["Thruster" + s] = {
            "parent": "Jet" + s,
            "axis": PROFILE["thruster"]["axis"],
            "origin": point(561 + sign * 136, 545, 345),
        }
    for key, x, y in (
        ("MuzzleHigh.L", 910, 532),
        ("MuzzleHigh.R", 146, 526),
        ("MuzzleLow.R", 149, 586),
    ):
        pivots[key] = point(x, y, 777)
        cfg.SOCKETS[key] = point(x, y, 881)
    for i, (x, y) in enumerate(
        [
            (666, 79),
            (636, 92),
            (697, 92),
            (624, 122),
            (666, 122),
            (710, 122),
            (636, 152),
            (697, 152),
            (666, 165),
        ],
        1,
    ):
        cfg.EXTRA[f"Bank{i:02}"] = {
            "parent": "Tower",
            "axis": [0, 0, 1],
            "origin": point(x, y, 720),
        }
    for key, (target, *_) in PROFILE["bearings"].items():
        for s in ("",) if target in PROFILE["bodies"] else cfg.SIDES:
            pivots[key + s] = pivots[target + s]
    assert len(PARENTS) == 40 and set(pivots) == PARENTS.keys()
    assert "MuzzleLow.L" not in PARENTS
    cfg.PARTS = {key: {"parent": parent} for key, parent in PARENTS.items()}
    for key in PARENTS:
        if key.split(".")[0] not in MOUNTED:
            cfg.mesh.setdefault(key, np.array([pivots[key]]))
    assert len(cfg.mesh) == 24
    cfg.world = lambda n: pivots[n.replace("Ankle.", "Foot.")].copy()
    return cfg


def export_points(out, cfg, names, bind, library, samples):
    """Only positions from the evaluated armature. No source mesh in this diagnostic."""
    keys = [
        name
        for name in names
        if name.split(".")[0] not in MOUNTED
        and not name.startswith(("Piston.", "Cylinder."))
    ]
    keys.extend(k + s for s in cfg.SIDES for k in ("UpperPin", "LowerPin"))
    indices = [names.index(k) for k in keys]
    result = {
        "names": keys + [f"Sole{i}" + s for s in cfg.SIDES for i in range(4)],
        "clips": [],
        "fps": cfg.FPS,
    }
    labels = {c["name"]: c["label"] for c in library["clips"]}
    labels["all"] = "全部动作"
    cursor = 0
    # Use the sampled rigid transforms even for the piston rods. Position
    # interpolation alone loses the wrist angle of each cross pin.
    moving = ["Tower", "Pod.L", "Pod.R"]
    for side in cfg.SIDES:
        moving.extend(k + side for k in ("Thigh", "Shin", "Cylinder", "Piston"))
    drives = [names.index(key) for key in moving]
    result["drives"] = [names[i] for i in drives]
    rest = np.linalg.inv(bind[drives])
    with (out / "points.bin").open("wb") as f, (out / "axes.bin").open("wb") as axes:
        for key, stack in samples.items():
            blocks = [stack[:, :, :3, 3][:, indices]]
            for s in cfg.SIDES:
                idx = names.index("Foot" + s)
                m = stack[:, idx] @ np.linalg.inv(bind[idx])
                blocks.append(
                    cfg.mesh["Foot" + s] @ m[:, :3, :3].transpose(0, 2, 1)
                    + m[:, None, :3, 3]
                )
            positions = np.concatenate(blocks, axis=1)
            assert np.isfinite(positions).all()
            positions.astype("<f4").tofile(f)
            rotations = (stack[:, drives] @ rest)[:, :, :3, :3]
            assert np.allclose(np.linalg.det(rotations), 1, atol=3e-6)
            rotations.astype("<f4").tofile(axes)
            result["clips"].append(
                {
                    "key": key,
                    "label": labels[key],
                    "start": cursor,
                    "frames": len(stack) - 1,
                }
            )
            cursor += len(stack)
    (out / "points.json").write_text(json.dumps(result, ensure_ascii=False))


def check():
    out = ROOT / "tmp/summoner-reference"
    out.mkdir(parents=True, exist_ok=True)
    cfg = profile(out)
    sys.modules["profile_owens"] = cfg
    import library

    library.main()
    import build
    import editor
    import sequence
    from rig import skeleton

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = cfg.FPS
    rig = skeleton(scene)
    rig.animation_data_create()
    names, parents, axes, bind = editor.skeleton(rig)
    index = names.index
    assert len(names) == 55
    assert "Socket.MuzzleLow.L" not in names
    sockets = dict(cfg.EXTRA)
    sockets.update({k: {"parent": k} for k in cfg.SOCKETS})
    assert len(sockets) == 14
    for key, value in sockets.items():
        assert names[parents[index("Socket." + key)]] == value["parent"]
    curves = {}
    samples = {}
    ik = axis_error = mount_error = sole_error = 0.0
    ratios = []
    for clip in sequence.LIB["clips"]:
        name = clip["name"]
        poses = curves[name] = [
            sequence.evaluate(clip, k) for k in range(clip["frames"] + 1)
        ]
        rig.animation_data.action = editor.action(name, build.tracks(rig, poses))
        sampled = editor.sample(scene, rig, names, axes, len(poses))
        samples[name] = sampled
        local = np.linalg.inv(sampled[:, 0, None]) @ sampled
        skin = sampled @ np.linalg.inv(bind)
        for side in cfg.SIDES:
            joints = [index(k + side) for k in ("Thigh", "Shin", "Foot")]
            for i, p in enumerate(poses):
                hip, _, knee, _, ankle, _, lift, _ = p.leg(side)
                ik = max(
                    ik,
                    np.max(
                        np.linalg.norm(
                            local[i, joints, :3, 3] - [hip, knee, ankle], axis=1
                        )
                    ),
                )
                sole = cfg.mesh["Foot" + side]
                height = sole @ skin[i, joints[-1], 1, :3] + skin[i, joints[-1], 1, 3]
                sole_error = max(
                    sole_error, abs(height.min() - cfg.GROUND - lift - p.delta[1])
                )
            u, v = [index(k + side) for k in ("UpperPin", "LowerPin")]
            vec = sampled[:, v, :3, 3] - sampled[:, u, :3, 3]
            length = np.linalg.norm(vec, axis=1)
            ratios.extend(length / np.linalg.norm(bind[v, :3, 3] - bind[u, :3, 3]))
            for label, sgn in (("Cylinder", 1), ("Piston", -1)):
                delta = (
                    vec / length[:, None] - sgn * sampled[:, index(label + side), :3, 1]
                )
                axis_error = max(axis_error, np.max(np.abs(delta)))
        for key, info in sockets.items():
            base = info["parent"]
            if base.startswith("Muzzle"):
                base = cfg.PARTS[base]["parent"]
            if base.startswith("Jet"):
                base = "Chassis"
            delta = skin[:, index("Socket." + key)] - skin[:, index(base)]
            mount_error = max(mount_error, np.max(np.abs(delta)))
        if name == "Recoil":
            for key, peak in (("Pod.R", 14), ("Tower", 23), ("Pod.L", 32)):
                rot = np.linalg.inv(skin[:, index("Chassis")]) @ skin[:, index(key)]
                tilt = np.rad2deg(np.arctan2(-rot[:, 1, 2], rot[:, 2, 2]))
                assert np.argmin(tilt) == peak and tilt.min() < -7.7
    run = build.compose(scene, curves)
    rig.animation_data.action = editor.action(
        "Summoner | Reference", build.tracks(rig, run)
    )
    scene.frame_end = len(run) - 1
    authored = editor.sample(scene, rig, names, axes, len(run))
    scene.frame_set(1)
    report = {
        "referenceOnly": True,
        "joints": len(names),
        "sockets": len(sockets),
        "clips": len(curves),
        "frames": scene.frame_end,
        "ikError": float(ik),
        "soleError": float(sole_error),
        "axisError": float(axis_error),
        "mountError": float(mount_error),
        "minRatio": float(min(ratios)),
        "maxRatio": float(max(ratios)),
    }
    print(report, flush=True)
    assert ik < 3e-6 and sole_error < 4e-6 and axis_error < 1e-4 and mount_error < 1e-5
    assert min(ratios) > 0.84 and max(ratios) < 1.11
    assert report["clips"] == 19 and scene.frame_end == sequence.FRAME_COUNT
    target = out / "Summoner-Reference.blend"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(target), load_ui=False, use_scripts=False)
    rig = bpy.data.objects[cfg.MODEL]
    assert editor.skeleton(rig)[0] == names
    assert set(curves) <= set(bpy.data.actions.keys())
    assert rig.animation_data.action.name == "Summoner | Reference"
    reopened = editor.sample(bpy.context.scene, rig, names, axes, len(run))
    report["reopenError"] = float(np.max(np.abs(authored - reopened)))
    assert report["reopenError"] < 4e-6
    export_points(out, cfg, names, bind, sequence.LIB, {"all": reopened, **samples})
    (out / "reference.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    check()
