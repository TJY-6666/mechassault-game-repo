"""Inspect final GLBs directly. Reconstruct local tracks, rigid skin and actual sole envelope."""

import json
import sys

import numpy as np
import profile_owens as cfg

# isort: split
from assets import parts
from sequence import FRAME_COUNT, LIB, evaluate

sys.path.insert(1, str(cfg.ROOT / "tools/uller/motion/film"))
from playback import SCALE, Sequence


def check(level):
    path = cfg.OUT / f"{cfg.MODEL}-Motion-LOD{level}.glb"
    m = Sequence(path, LIB)
    doc = m.doc
    blocks, ref, textures = parts(cfg, level)
    assert (
        doc["materials"] == ref["materials"]
        and len(doc["images"]) == len(textures) == 3
    )
    assert all(m.buffer(i["bufferView"]) == v for i, v in zip(doc["images"], textures))
    assert len(m.names) == len(set(m.names)) == cfg.JOINT_COUNT
    assert (
        len(doc["skins"])
        == len(doc["meshes"])
        == len(doc["meshes"][0]["primitives"])
        == 1
    )
    assert len(m.indices) == sum(len(f) * 3 for _, _, f in blocks)
    start = 0
    for name, v, _ in blocks:
        group = m.vertices[start : start + len(v)]
        assert np.array_equal(v, group[:, :12]) and np.all(
            group[:, -1] == m.names.index(name)
        )
        start += len(v)
    assert start == len(m.vertices)
    assert len(m.strikes) == (21 if cfg.JUMP else 19)
    if cfg.JUMP:
        landing = m.at("Heavy Landing").first
        assert {s.side for s in m.strikes if s.frame == landing} == {0, 1}
        first = m.at("Airborne").first
        air = (m.root[first:landing, 2] - m.root[first, 2]) / SCALE
        assert abs(air.max() - cfg.JUMP["height"]) < 0.002
        assert (air[1:] > 0).all()
    assert len(m.pose) == FRAME_COUNT
    motions = {a["name"]: a for a in doc["animations"]}
    assert list(motions) == [c["name"] for c in LIB["clips"]]
    frames = 0
    seam = contact = alignment = slip = error = 0.0
    low, high = 2.0, 0.0
    strokes = {}
    states = {}
    allposes = []
    index = m.names.index
    response = {}
    # Verify exported socket locations against the surveyed bore centres, then
    # track each point through every clip, including clips outside the reel.
    markers = {key: (key, pos) for key, pos in cfg.SOCKETS.items()}
    markers.update({key: (v["parent"], v["origin"]) for key, v in cfg.EXTRA.items()})
    marker_ids = [index("Socket." + key) for key in markers]
    owners = [index(parent) for parent, position in markers.values()]
    for owner, child in zip(owners, marker_ids):
        assert child in m.nodes[owner].get("children", []), m.names[child]
    offsets = np.array([list(position) + [1] for parent, position in markers.values()])
    drift = 0.0
    for c in LIB["clips"]:
        name = c["name"]
        clip = motions[name]
        n = c["frames"]
        assert all(
            len(m.read(ch["input"])) == n + 1
            and np.allclose(m.read(ch["input"]).ravel(), np.arange(n + 1) / 30)
            for ch in clip["samplers"]
        )
        pose = m.sample(clip, n)
        frames += n + 1
        local = np.linalg.inv(pose[:, 0, None]) @ pose
        for flag, i in [("from", 0), ("to", -1)]:
            key = c[flag]
            seam = max(
                seam, float(abs(states.setdefault(key, local[i]) - local[i]).max())
            )
        if level == 0:
            allposes.append(pose)
        skin = pose @ m.bind
        if marker_ids:
            targets = (skin[:, owners] @ offsets[..., None])[..., 0]
            drift = max(
                drift, float(np.max(abs(pose[:, marker_ids][..., 3] - targets)))
            )
            assert drift < 3e-6, (name, level, drift)
        assert np.max(abs(np.linalg.det(skin[:, :, :3, :3]) - 1)) < 2e-5
        if "MuzzleTower" in cfg.EXTRA:
            axis = np.array(cfg.EXTRA["MuzzleTower"]["axis"])
            aim = skin[:, index("MuzzleTower"), :3, :3] @ axis
            actual = pose[:, index("Socket.MuzzleTower"), :3, 2]
            assert np.max(abs(aim - actual)) < 1e-5
        if cfg.MODEL in {"Uziel", "Belial"} and name == "Recoil":
            relative = np.linalg.inv(skin[:, index("Chassis")])
            axes = [relative @ skin[:, index("Muzzle" + side)] for side in cfg.SIDES]
            pitch = np.rad2deg([np.arctan2(-m[:, 1, 2], m[:, 2, 2]) for m in axes])
            assert np.max(abs(pitch[0] - pitch[1])) < 0.001
            for side, values in zip(cfg.SIDES, pitch, strict=True):
                peak = np.argmax(abs(values - values[0]))
                response[side] = float(abs(values[peak] - values[0]))
                assert 21 <= peak <= 23 and response[side] > 7
                if cfg.MODEL == "Belial":
                    # Isolate actual barrel translation in its own housing, independent of pitch.
                    inv = np.linalg.inv(skin[:, index("Pod" + side)])
                    slide = inv @ skin[:, index("Muzzle" + side)]
                    assert np.max(np.abs(slide[:, :2, 3])) < 1e-5
                    stroke = -slide[:, 2, 3]
                    assert np.argmax(stroke) == 21 and np.min(stroke) >= -1e-6
                    assert abs(stroke[21] - cfg.PROFILE["barrelTravel"]) < 1e-6
                    assert np.max(np.abs(stroke[:21])) < 1e-6
                    assert np.max(np.abs(stroke[29:])) < 1e-6
        if cfg.MODEL in {"Thor", "Summoner", "Ragnarok", "Ymir"}:
            relative = np.linalg.inv(skin[:, index("Chassis")])
            drum = relative @ skin[:, index("Tower")]
            tilt = np.rad2deg(np.arctan2(-drum[:, 1, 2], drum[:, 2, 2]))
            assert tilt.min() >= -8.501 and tilt.max() < 0.001
            if name == "Recoil":
                assert np.argmin(tilt) == 23 and tilt.min() < -8.49
                response["Tower"] = float(-tilt.min())
            for side, peak in ((".R", 14), (".L", 32)):
                pod = relative @ skin[:, index("Pod" + side)]
                tubes = (
                    ("MuzzleHigh",)
                    if cfg.MODEL == "Summoner" and side == ".L"
                    else ("MuzzleHigh", "MuzzleLow")
                )
                for tube in tubes:
                    assert (
                        np.max(abs(relative @ skin[:, index(tube + side)] - pod)) < 1e-5
                    )
                if cfg.MODEL in {"Ragnarok", "Ymir"}:
                    tip = relative @ skin[:, index("MuzzleTower")]
                    assert np.max(abs(tip - drum)) < 1e-5
                else:
                    assert (
                        np.max(abs(relative @ skin[:, index("Jet" + side)] - np.eye(4)))
                        < 1e-5
                    )
                    assert cfg.EXTRA["Thruster" + side]["axis"] == LIB["thruster"]["axis"]
                if name == "Recoil":
                    aim = np.rad2deg(np.arctan2(-pod[:, 1, 2], pod[:, 2, 2]))
                    assert np.argmin(aim) == peak and aim.min() < -7.7
                    response[side] = float(-aim.min())
        if cfg.MODEL in {"Catapult", "Bowman"}:
            relative = np.linalg.inv(skin[:, index("Chassis")])
            for side, peak in ((".R", 12), (".L", 29)):
                assert (
                    np.max(
                        np.abs(skin[:, index("Jet" + side)] - skin[:, index("Pelvis")])
                    )
                    < 1e-5
                )
                assert cfg.EXTRA["Thruster" + side]["axis"] == LIB["thruster"]["axis"]
                for fixed in ("Shoulder", "MuzzleHigh", "MuzzleLow"):
                    assert (
                        np.max(
                            np.abs(relative @ skin[:, index(fixed + side)] - np.eye(4))
                        )
                        < 1e-5
                    )
                pod = relative @ skin[:, index("Pod" + side)]
                pitch = np.rad2deg(np.arctan2(-pod[:, 1, 2], pod[:, 2, 2]))
                assert pitch.min() >= -12.001 and pitch.max() <= 4.001
                if name == "Recoil":
                    assert np.argmin(pitch) == peak and pitch[peak] < -8
                    response[side] = {"peakFrame": peak, "degrees": float(-pitch[peak])}
        if cfg.MODEL in {"Vulture", "Mad Dog", "Mad Cat", "Timber Wolf", "Atlas", "Prometheus"} and name == "Recoil":
            relative = np.linalg.inv(skin[:, index("Chassis")])
            left_peak = 24 if cfg.MODEL == "Mad Dog" else 29
            for side, peak in ((".R", 12), (".L", left_peak)):
                pod = relative @ skin[:, index("Pod" + side)]
                pitch = np.rad2deg(np.arctan2(-pod[:, 1, 2], pod[:, 2, 2]))
                delta = np.abs(pitch - pitch[0])
                assert np.argmax(delta) == peak and delta[peak] > 5
                bores = (
                    ("Muzzle",)
                    if cfg.MODEL == "Mad Dog"
                    else ("MuzzleHigh",)
                    if cfg.MODEL == "Mad Cat"
                    else ("MuzzleHigh", "MuzzleLow")
                )
                if cfg.MODEL in {"Mad Cat", "Timber Wolf"}:
                    tube = "MuzzleCheek" if cfg.MODEL == "Timber Wolf" else "MuzzleLow"
                    cheek = relative @ skin[:, index(tube + side)]
                    assert np.max(np.abs(cheek - np.eye(4))) < 1e-5
                for bore in bores:
                    assert (
                        np.max(np.abs(relative @ skin[:, index(bore + side)] - pod))
                        < 1e-5
                    )
                fixed_parts = ("ChestPod", "MuzzleChest") if cfg.MODEL in {"Atlas", "Prometheus"} else ("Rack",)
                for fixed in fixed_parts:
                    offset = relative @ skin[:, index(fixed + side)]
                    assert np.max(np.abs(offset - np.eye(4))) < 1e-5
                response[side] = {"peakFrame": peak, "degrees": float(delta[peak])}
        if cfg.MODEL == "Puma" and name == "Recoil":
            # Measure actual wrist elevation in chest space on the serialized skin.
            # With the torso transform removed, a turn cannot fake a right-arm lead.
            relative = np.linalg.inv(skin[:, index("Chassis")])
            for side in cfg.SIDES:
                wrist = relative @ skin[:, index("Cradle" + side)]
                angle = np.arctan2(-wrist[:, 1, 2], wrist[:, 2, 2])
                response[side] = float(np.rad2deg(np.max(abs(angle - angle[0]))))
            assert response[".R"] > 2 * response[".L"] > 0
        expected = [evaluate(c, k) for k in range(n + 1)]
        for s in cfg.SIDES:

            def bone(key, pose=pose, s=s):
                return pose[:, index(key + s)]

            for prefix in ("", "Ankle"):
                if prefix + "Cylinder" + s not in cfg.PARTS:
                    continue
                a, b = bone(prefix + "Cylinder"), bone(prefix + "Piston")
                pin1, pin2 = bone(prefix + "UpperPin"), bone(prefix + "LowerPin")
                axis = b[:, :3, 3] - a[:, :3, 3]
                length = np.linalg.norm(axis, axis=1)
                ratio = length / np.linalg.norm(
                    cfg.world(prefix + "UpperPin" + s)
                    - cfg.world(prefix + "LowerPin" + s)
                )
                bounds = strokes.setdefault(prefix or "Knee", [2.0, 0.0])
                bounds[0] = min(bounds[0], float(min(ratio)))
                bounds[1] = max(bounds[1], float(max(ratio)))
                low = min(low, float(min(ratio)))
                high = max(high, float(max(ratio)))
                alignment = max(
                    alignment,
                    *[
                        float(np.abs(val).max())
                        for val in (
                            a[:, :3, 3] - pin1[:, :3, 3],
                            b[:, :3, 3] - pin2[:, :3, 3],
                            axis / length[:, None] - a[:, :3, 1],
                            axis / length[:, None] + b[:, :3, 1],
                        )
                    ],
                )
            foot = skin[:, index("Foot" + s)]
            v = m.vertices[m.vertices[:, -1] == index("Foot" + s), :3].astype(float)
            sole = v[v[:, 1] < v[:, 1].min() + 0.045]
            gap = foot[:, 1, :3] @ sole.T + foot[:, 1, 3, None] - cfg.GROUND
            lift = np.array([p.feet[s][2] + p.delta[1] for p in expected])
            contact = max(contact, float(abs(gap.min(1) - lift).max()))
            for k in np.where((lift[1:] + lift[:-1]) < 1e-8)[0]:
                if name == "Walk In Place":
                    continue
                # A rotating shoe uses successive ground contacts. Track translation
                # of a planted sole only across intervals without a rolling pivot.
                if abs(foot[k + 1, :3, :3] - foot[k, :3, :3]).max() < 1e-5:
                    slip = max(
                        slip, float(abs(foot[k + 1, :3, 3] - foot[k, :3, 3]).max())
                    )
            ankle = local[:, index("Foot" + s), :3, 3]
            error = max(
                error,
                float(abs(ankle - np.array([p.feet[s][0] for p in expected])).max()),
            )
            if level == 0:
                for label in ("Thigh", "Shin", "Foot"):
                    j = index(label + s)
                    assert np.allclose(
                        skin[:, j, :3, 3] + skin[:, j, :3, :3] @ cfg.world(label + s),
                        pose[:, j, :3, 3],
                        atol=1e-6,
                    )
    result = {
        "frames": frames,
        "seam": seam,
        "sole": contact,
        "flatSlip": slip,
        "pinAxis": alignment,
        "ratio": [low, high],
        "ik": error,
        "footfalls": len(m.strikes),
    }
    print(level, result, flush=True)
    if level == 0:
        np.savez(
            cfg.CACHE / "checked.npz",
            names=m.names,
            transforms=np.concatenate(allposes) @ m.bind,
        )
    if cfg.MODEL in {"Uziel", "Belial"}:
        assert len(response) == 2
        result["synchronousPitchDegrees"] = response
        if cfg.MODEL == "Belial":
            result["barrelTravel"] = cfg.PROFILE["barrelTravel"]
        assert set(strokes) == {"Knee", "Ankle"}
        assert all(hi - lo > 0.005 for lo, hi in strokes.values())
        result["strokeRatios"] = strokes
        overlap = {
            key: sum(cfg.PROFILE["ramLength"][key.lower()]) - hi
            for key, (_, hi) in strokes.items()
        }
        assert min(overlap.values()) > 0.04, overlap
        result["minimumRodEngagement"] = overlap
    if cfg.MODEL in {
        "Vulture",
        "Mad Dog",
        "Mad Cat",
        "Timber Wolf",
        "Atlas",
        "Prometheus",
        "Catapult",
        "Bowman",
        "Thor",
        "Summoner",
        "Ragnarok",
        "Ymir",
    }:
        assert len(response) == (3 if cfg.MODEL in {"Thor", "Summoner", "Ragnarok", "Ymir"} else 2)
        assert set(strokes) == {"Knee"}
        result["podPitch" if cfg.MODEL in {"Catapult", "Bowman"} else "armPitch"] = (
            response
        )
        result["socketDrift"] = drift
        result["strokeRatios"] = strokes
        lo, hi = strokes["Knee"]
        engaged = sum(cfg.PROFILE["ramLength"]["knee"]) - hi
        assert hi - lo > 0.005 and engaged > 0.04
        result["minimumRodEngagement"] = {"Knee": engaged}
    if cfg.MODEL == "Puma":
        assert len(response) == 2
        result["cradleDegrees"] = response
    assert seam < 2e-5 and alignment < 1e-5 and error < 4e-6
    assert slip < 3e-6 and contact < [5e-6, 0.0008, 0.0013, 0.0025][level]
    assert low > 0.84 and high < 1.17
    return result


if __name__ == "__main__":
    results = [check(i) for i in range(4)]
    (cfg.OUT / "checks.json").write_text(json.dumps(results, indent=2) + "\n")
