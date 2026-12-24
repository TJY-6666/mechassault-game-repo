"""Cougar 静态母版拆件，所有尺寸以 Blender 坐标乘 1000 表示。"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from hi3d.shells import components, cut, save_shell
from hi3d.surface import surface

BASE = ROOT / "art/Cougar"
CACHE = ROOT / "tmp/cougar-mechanical"
CACHE.mkdir(exist_ok=True, parents=True)
RAW = BASE / "Hi3D/Cougar-Hi3D.glb"
HASH = "3c632235a69ad3d84367f19e636faecd9cbb068ee043a399f6ed05f6810c13fc"
pivots = {}


def save(key, s, parent, xyz):
    count = [len(c[1]) for c in components(s)]
    assert len(count) == 1, (key, count)
    save_shell(key, s, CACHE)
    pivots[key] = (parent, xyz)


def leg(s, side, sign):
    x0 = sign * 189

    # Axle caps travel with the upper strut. Split around the rear of the knee.
    def knee(x, y):
        return -119.4 - 34.21 * np.exp(-(((y - 134.6) / 53.6) ** 2))

    shin, thigh = cut(s, 2, 0, distance=lambda x, y, z: z - knee(x, y), curve=knee)
    save("Thigh." + side, thigh, "Pelvis", (x0, 44.75, 59.25))

    def ankle(x, y):
        return -323.9 + 37.4 * np.exp(-(((y + 5.2) / 40.6) ** 2))

    foot, shin = cut(shin, 2, 0, distance=lambda x, y, z: z - ankle(x, y), curve=ankle)

    # Replace the fused cylinder on the rear of each shin while keeping the front rail.
    def channel(x, y, z):
        return y - (180 + z * 0.75 + np.clip((-z - 240) * 2.7, 0, 180))

    shin, old = cut(shin, 1, 0, distance=channel)
    assert (np.abs(old[0] - [x0, 65, -195]).max(0) < [43, 68, 68]).all()
    save("Shin." + side, shin, "Thigh." + side, (x0, 134.5, -109.1))
    save("Foot." + side, foot, "Shin." + side, (x0, -5.2, -324))


def upper(s, side, sign):
    link, shoulder = cut(s, 2, 201.5)
    cradle, pod = cut(link, 2, 116.3)
    tips, core = cut(cradle, 1, -239.6)
    low, high = sorted(components(tips), key=lambda c: c[0][:, 2].mean())
    save("Shoulder." + side, shoulder, "Chassis", (sign * 375.6, 21.8, 275))
    save("Pod." + side, pod, "Shoulder." + side, (sign * 428, -69.8, 155.5))
    save("Cradle." + side, core, "Pod." + side, (sign * 428, -115, 84))
    for n, piece in [("High", high), ("Low", low)]:
        p = piece[0]
        rim = p[p[:, 1] < p[:, 1].min() + 4.5]
        x, _, z = (rim.min(0) + rim.max(0)) / 2
        save(
            "Muzzle" + n + "." + side,
            piece,
            "Cradle." + side,
            (float(x), -239.6, float(z)),
        )


def main():
    main, foot_chip, arm_chip = components(surface(RAW, HASH))
    assert [len(k[1]) for k in (main, foot_chip, arm_chip)] == [1977346, 154, 40]
    sockets = {}
    for side, sign in [("L", 1), ("R", -1)]:

        def plane(x, y, z, sign=sign):
            panel = np.clip((-y - 39) * 0.46, 0, 18) * np.clip((z - 210) / 28, 0, 1)
            return x - sign * (375.6 + panel + np.clip((z - 340) * 1.7, 0, 17))

        main, arm = cut(main, 0, 0, distance=plane)[::sign]
        upper(arm, side, sign)
        # Sample the bores behind the bevel. Label positions inboard to outboard only.
        x, y, z = main[0].T
        for i, (cx, front) in enumerate(
            zip((219, 252, 285, 324), (176, 174, 170, 166)), 1
        ):
            rim = main[0][
                (abs(sign * x - cx) < 17)
                & (abs(z - 340) < 21)
                & (y < -139)
                & (y > -149)
            ]
            dx, _, dz = (rim.min(0) + rim.max(0)) / 2000
            sockets[f"Bank{i}.{side}"] = {
                "parent": "Chassis",
                "origin": [float(dx), float(dz), front / 1000],
                "axis": [0, 0, 1],
            }
    bottom, top = cut(main, 2, 153.8)
    body, roof = cut(
        top,
        2,
        0,
        distance=lambda x, y, z: z - np.interp(abs(x), [70, 90], [444.84, 515]),
    )
    body, jet = cut(
        body,
        1,
        0,
        distance=lambda x, y, z: y - np.interp(z, [201, 235], [193.5, 248.26]),
    )
    save("Chassis", body, "Pelvis", (0, 27.3, 153.8))
    save("Roof", roof, "Chassis", (0, 75, 444.84))
    save("Jet", jet, "Chassis", (0, 248.26, 290))
    sockets["Thruster"] = {
        "parent": "Jet",
        "origin": [0, 0.160, -0.249],
        "axis": [0, -1, 0],
    }
    pins = {}
    for side, sign in [("L", 1), ("R", -1)]:

        def hip(x, y, z, sign=sign):
            return x - sign * np.interp(z, [-100, -21, 140], [48, 114.7, 114.7])

        bottom, limb = cut(bottom, 0, 0, distance=hip)[::sign]
        leg(limb, side, sign)
        pins["." + side] = {
            "upper": (sign * 189, 147, -115),
            "lower": (sign * 189, 19, -265),
            "radius": 16.8,
        }
    save("Pelvis", bottom, None, (0, 44.75, 59.25))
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
