"""Cut the approved Uller surface into watertight, UV-preserving rigid shells."""

import hashlib
import json
import os
import struct
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hi3d.shells import components, save_shell, split

root = Path(__file__).resolve().parents[2] / "art/Uller"
cache = Path(os.environ.get("ULLER_CACHE", root / "Mechanical" / "cache"))
cache.mkdir(exist_ok=True, parents=True)
src = root / "Hi3D/Uller-Hi3D.glb"
data = src.read_bytes()
assert (
    hashlib.sha256(data).hexdigest()
    == "c0b510efa9d31e61fdf568d88a2ceb88627a6c5f897eaa2e297b9565602f9a0c"
)
n = struct.unpack_from("<I", data, 12)[0]
doc = json.loads(data[20 : 20 + n])


def read(i, dtype, dim):
    b = doc["bufferViews"][i]
    return np.frombuffer(
        data, dtype, b["byteLength"] // 4, 28 + n + b["byteOffset"]
    ).reshape(-1, dim)


# Blender axes, 1000 working units per normalized master unit. Preserve per-loop seams.
p = read(1, "f", 3)[:, [0, 2, 1]] * [1000, -1000, 1000]
f = read(0, "I", 3)
uv = read(4, "f", 2)[f]
points, inv = np.unique(p, axis=0, return_inverse=True)
faces = inv.reshape(-1)[f].astype("i")


parts = {}


def save(name, s):
    parts[name] = save_shell(name, s, cache)


def main():
    original = (points, faces, uv, np.zeros(len(f), "B"))
    body, *loose = components(original)
    assert sorted(len(s[1]) for s in loose) == [218, 442]
    # Isolate the two arm chains at their shoulder grooves without cutting the hips or toes.
    arms = {}
    for side, sgn, ax in [("L", 1, 290.21), ("R", -1, 270.47)]:

        def shoulder(x, y, z, sgn=sgn, ax=ax):
            return x - sgn * np.interp(z, [-165, -72, 118, 166], [445, 258, 258, ax])

        left, right = split(body, 0, 0, distance=shoulder)
        body, arms[side] = (left, right) if sgn == 1 else (right, left)
    # Shorten only the erroneous lower barrel, preserving the cast socket.
    short, arm = split(
        arms["L"],
        1,
        0,
        distance=lambda x, y, z: y + np.interp(z, [15, 38], [97.63, 129.0]),
    )
    print("Trim", short[0].min(0), short[0].max(0))
    arms["L"] = arm
    lower, top = split(body, 2, 99.65)
    base, roof = split(top, 2, 322.09)
    towerR, roof = split(
        roof,
        0,
        0,
        distance=lambda x, y, z: x + (132.65 - 0.128 * (y - 110) - 0.309 * (z - 322)),
    )
    cabin, towerL = split(
        roof,
        0,
        0,
        distance=lambda x, y, z: x - (151.59 - 0.128 * (y - 110) - 0.309 * (z - 322)),
    )
    for side, tower in [("L", towerL), ("R", towerR)]:
        tower, grille = split(tower, 1, 242.43, cap=2)
        print("Remove back", side, grille[0].min(0), grille[0].max(0))
        save("Tower." + side, tower)
    save("Canopy", cabin)
    save("Chassis", base)
    for side, arm in arms.items():
        L = side == "L"
        pod, link = split(arm, 2, 121.36 if L else 106.36)
        stem, shoulder = split(link, 2, 157.43 if L else 150.33)
        tubes, pod = split(pod, 1, -73.42 if L else -101.57)
        barrels = sorted(components(tubes), key=lambda s: s[0][:, 2].mean())
        assert len(barrels) == 2
        for key, s in [
            ("Shoulder", shoulder),
            ("Link", stem),
            ("Pod", pod),
            ("Lower", barrels[0]),
            ("Upper", barrels[1]),
        ]:
            save(key + "." + side, s)
    # Planar bearing at waist, mirrored hip cuts, curved knee and ankle seams.
    legR, lower = split(
        lower, 0, 0, distance=lambda x, y, z: x + np.interp(z, [-118, -74], [3, 119.38])
    )
    pelvis, legL = split(
        lower,
        0,
        0,
        distance=lambda x, y, z: x - np.interp(z, [-118, -74], [14, 138.71]),
    )
    save("Pelvis", pelvis)
    for side, leg, cx in [("L", legL, 180), ("R", legR, -162)]:

        def knee(x, y):
            return -171.32 - 30.1 * np.exp(-(((y - 196) / 38) ** 2))

        shin, thigh = split(
            leg, 2, 0, distance=lambda x, y, z: z - knee(x, y), curve=knee
        )

        def ankle(x, y, cx=cx):
            return -364.93 + 29.3 * np.exp(-(((y - 96) / 38) ** 2)) * np.clip(
                (67 - abs(x - cx)) / 15, 0, 1
            )

        heel, shin = split(
            shin, 2, 0, distance=lambda x, y, z: z - ankle(x, y), curve=ankle
        )
        foot, anklepart = split(heel, 2, -399.87)
        for key, s in [
            ("Thigh", thigh),
            ("Shin", shin),
            ("Ankle", anklepart),
            ("Foot", foot),
        ]:
            save(key + "." + side, s)
    print("total", sum(parts.values()), len(parts))


if __name__ == "__main__":
    main()
