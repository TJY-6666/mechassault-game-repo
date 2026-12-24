"""Puma 静态母版拆件，所有尺寸以 Blender 坐标乘 1000 表示。"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from hi3d.shells import components, cut, save_shell
from hi3d.surface import surface

BASE = ROOT / "art/Puma"
CACHE = ROOT / "tmp/puma-mechanical"
CACHE.mkdir(exist_ok=True, parents=True)
RAW = BASE / "Hi3D/Puma-Hi3D.glb"
HASH = "cf296e97008e6e9fb6d7208c3199af7298bfbd399980386d37c15114ab5dccd8"
pivots = {}


def save(key, s, parent, xyz):
    count = [len(c[1]) for c in components(s)]
    assert len(count) == 1, (key, count)
    save_shell(key, s, CACHE)
    pivots[key] = (parent, xyz)


def leg(s, side, sign):
    x0 = sign * 193

    # Axle caps travel with the upper strut. Split around the rear of the knee.
    def knee(x, y):
        return -125.7 - 34.6 * np.exp(-(((y - 132.9) / 53.6) ** 2))

    shin, thigh = cut(s, 2, 0, distance=lambda x, y, z: z - knee(x, y), curve=knee)
    save("Thigh." + side, thigh, "Pelvis", (x0, 43.3, 44.8))

    def ankle(x, y):
        return -321.7 + 36.2 * np.exp(-(((y + 2.7) / 42.6) ** 2))

    foot, shin = cut(shin, 2, 0, distance=lambda x, y, z: z - ankle(x, y), curve=ankle)

    # Replace the fused cylinder on the rear of each shin while keeping the front rail.
    def channel(x, y, z):
        return y - (
            194
            + z * 0.805
            + np.clip((-z - 233) * 2.3, 0, 180)
            + np.clip((z + 176) * 0.92, 0, 45)
        )

    shin, old = cut(shin, 1, 0, distance=channel)
    assert (np.abs(old[0] - [x0, 83, -202]).max(0) < [48, 79, 56]).all()
    save("Shin." + side, shin, "Thigh." + side, (x0, 132.9, -115.6))
    save("Foot." + side, foot, "Shin." + side, (x0, -2.7, -323.8))


def upper(s, side, sign):
    link, shoulder = cut(s, 2, 190.8)
    cradle, pod = cut(link, 2, 100.6)
    tips, core = cut(cradle, 1, -247.6)
    low, high = sorted(components(tips), key=lambda c: c[0][:, 2].mean())
    save("Shoulder." + side, shoulder, "Chassis", (sign * 369.2, 24.1, 258.75))
    save("Pod." + side, pod, "Shoulder." + side, (sign * 426.8, -69.35, 141.7))
    save("Cradle." + side, core, "Pod." + side, (sign * 426.8, -128.5, 64.7))
    for n, piece in [("High", high), ("Low", low)]:
        p = piece[0]
        rim = p[p[:, 1] < p[:, 1].min() + 4.5]
        x, _, z = (rim.min(0) + rim.max(0)) / 2
        save(
            "Muzzle" + n + "." + side,
            piece,
            "Cradle." + side,
            (float(x), -247.6, float(z)),
        )


def main():
    main, foot_chip, arm_chip, flake = components(surface(RAW, HASH))
    assert [len(k[1]) for k in (main, foot_chip, arm_chip, flake)] == [
        1976316,
        724,
        114,
        2,
    ]
    sockets = {}
    for side, sign in [("L", 1), ("R", -1)]:

        def plane(x, y, z, sign=sign):
            return x - sign * np.interp(z, [318, 342], [369.2, 397])

        main, arm = cut(main, 0, 0, distance=plane)[::sign]
        upper(arm, side, sign)
        # 两排肩孔。用腔内截面校正逐孔坐标，按上至下、内至外编号。
        x, y, z = main[0].T
        bores = [(241, 351), (274, 351), (308, 350), (238, 314), (273, 312), (310, 313)]
        for i, (cx, cz) in enumerate(bores, 1):
            rim = main[0][
                (abs(sign * x - cx) < 15) & (abs(z - cz) < 15) & (y < -136) & (y > -151)
            ]
            dx, _, dz = (rim.min(0) + rim.max(0)) / 2000
            assert len(rim) > 20 and np.hypot(dx * 1000 - sign * cx, dz * 1000 - cz) < 3
            sockets[f"Bank{i}.{side}"] = {
                "parent": "Chassis",
                "origin": [float(dx), float(dz), 0.171 if i <= 3 else 0.174],
                "axis": [0, 0, 1],
            }
    bottom, top = cut(main, 2, 142.7)
    body, roof = cut(
        top,
        2,
        0,
        distance=lambda x, y, z: z - np.interp(abs(x), [69, 89], [438.4, 510]),
    )
    body, jet = cut(
        body,
        1,
        0,
        distance=lambda x, y, z: (
            y - np.interp(z, [212, 256, 334, 382], [202, 269.6, 269.6, 294])
        ),
    )
    save("Chassis", body, "Pelvis", (0, 27.3, 142.7))
    save("Roof", roof, "Chassis", (0, 75, 438.4))
    save("Jet", jet, "Chassis", (0, 269.6, 270))
    sockets["Thruster"] = {
        "parent": "Jet",
        "origin": [0, 0.148, -0.256],
        "axis": [0, -1, 0],
    }
    pins = {}
    for side, sign in [("L", 1), ("R", -1)]:

        def hip(x, y, z, sign=sign):
            return x - sign * np.interp(z, [-92, -18, 140], [46, 117.4, 117.4])

        bottom, limb = cut(bottom, 0, 0, distance=hip)[::sign]
        leg(limb, side, sign)
        pins["." + side] = {
            "upper": (sign * 193, 150, -121),
            "lower": (sign * 193, 23, -266),
            "radius": 16.8,
        }
    save("Pelvis", bottom, None, (0, 43.3, 44.8))
    out = BASE / "Mechanical"
    out.mkdir(exist_ok=True)
    (out / "sockets.json").write_text(json.dumps(sockets, indent=2) + "\n")
    (CACHE / "pins.json").write_text(json.dumps(pins, indent=2) + "\n")
    (CACHE / "pivots.json").write_text(
        json.dumps(
            dict(Pelvis=pivots.pop("Pelvis"), Chassis=pivots.pop("Chassis"), **pivots),
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
