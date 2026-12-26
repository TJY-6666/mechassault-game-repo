"""Vulture 静态母版拆件，所有尺寸以 Blender 坐标乘 1000 表示。"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from hi3d.shells import components, cut, save_shell
from hi3d.surface import surface

BASE = ROOT / "art/Vulture"
CACHE = ROOT / "tmp/vulture-mechanical"
CACHE.mkdir(exist_ok=True, parents=True)
RAW = BASE / "Hi3D/Vulture-Hi3D.glb"
HASH = "be9e1a53e753f1dfee7b3436e5d7ca8bda2a1cc6bb3e69003985f6d7ddd43892"
pivots = {}


def save(key, s, parent, xyz):
    if key.split(".")[0] in {
        "Chassis",
        "Roof",
        "Engine",
        "RingAux",
        "Pod",
        "Shoulder",
        "Rack",
        "MuzzleLow",
        "MuzzleHigh",
    }:
        s = (s[0].copy(), *s[1:])
        s[0][:, 2] += 16
        xyz = (xyz[0], xyz[1], xyz[2] + (8 if key == "Chassis" else 16))
    count = [len(c[1]) for c in components(s)]
    assert len(count) == 1, (key, count)
    save_shell(key, s, CACHE)
    pivots[key] = (parent, xyz)


def mirror(part, axis=0):
    p, f, u, m = part
    new = p.copy()
    new[:, axis] *= -1
    return new, f[:, ::-1].copy(), u[:, ::-1].copy(), m.copy()


def pair(label, shell, parent, center):
    for side, sign in [(".L", 1), (".R", -1)]:
        owner = parent if parent in ("Chassis", "Pelvis") else parent + side
        save(
            label + side,
            shell if sign == 1 else mirror(shell),
            owner,
            (sign * center[0], *center[1:]),
        )


def clean(s, limit=1800):
    main, *chips = components(s)
    if chips:
        print("shell fragments", len(main[1]), [len(c[1]) for c in chips[:8]])
    assert sum(len(c[1]) for c in chips) < limit
    return main


def legs(bottom):
    pel, donor = cut(
        bottom, 0, 0, distance=lambda x, y, z: x - 133 + np.clip(-z - 270, 0, 80)
    )
    _, pel = cut(pel, 0, 0, distance=lambda x, y, z: x + 133 - np.clip(-z - 270, 0, 80))
    save("Pelvis", clean(pel), None, (0, 58, 24))

    def knee(x, y):
        return -100 - 24 * np.exp(-(((y - 236) / 40) ** 2))

    shin, thigh = cut(donor, 2, 0, distance=lambda x, y, z: z - knee(x, y), curve=knee)
    foot, shin = cut(shin, 2, -378)
    x, y, z = foot[0].T
    floor = z.min()
    for dist in [x - 258, 258 - x, y - 50, 50 - y]:
        dz = z[dist > 134].min() - floor
        z -= dz * np.clip((dist - 105) / 29, 0, 1) * np.clip((-z - 436) / 40, 0, 1)
    assert z.min() >= floor - 0.01
    pair("Thigh", clean(thigh), "Pelvis", (153, 58, 24))
    pair("Shin", clean(shin), "Thigh", (257, 235, -123))
    pair("Foot", clean(foot), "Shin", (257, 51, -378))
    return {
        side: {
            "upper": [sg * 257, 80, -74],
            "lower": [sg * 257, 86, -194],
            "radius": 10.5,
        }
        for side, sg in [(".L", 1), (".R", -1)]
    }


def arms(arm):
    arm[0][:, 0] += 11
    pod, link = cut(arm, 1, 84)
    tips, pod = cut(pod, 1, -148)
    barrels = sorted(components(tips), key=lambda c: c[0][:, 2].mean())
    assert len(barrels) == 2, [len(c[1]) for c in barrels]
    pair("Shoulder", clean(link), "Chassis", (266, 191, 212))
    pair("Pod", clean(pod), "Shoulder", (343, 84, 193))
    for label, s, z in zip(["MuzzleLow", "MuzzleHigh"], barrels, [158, 201]):
        pair(label, s, "Pod", (340, -148, z))


def racks(top):
    def profile(x, y):
        return 251 + np.clip((127 - abs(x)) * 7, 0, 300)

    top, rack = cut(
        top, 2, 0, distance=lambda x, y, z: z - profile(x, y), curve=profile
    )
    rack, other, *chips = components(rack)
    assert len(other[1]) > 0.85 * len(rack[1]) and sum(len(c[1]) for c in chips) < 500
    if rack[0][:, 0].mean() < 0:
        rack = other
    rack[0][:, 0] = 191 + (rack[0][:, 0] - 191) * 0.971
    # Seat the underside on the chassis. Keep the aft cover clear of the engine.
    rx, ry, rz = rack[0].T
    rz += np.clip((ry - 230) * 0.15, 0, 7) - 1.8
    pair("Rack", rack, "Chassis", (191, 192, 251))
    sockets = {}
    for label, sg in [("L", 1), ("R", -1)]:
        i = 0
        for z, y in [(382, 24), (356, 13), (331, 1), (304, -12)]:
            for x in (163, 191, 220):
                i += 1
                sockets[f"Bank{label}{i}"] = {
                    "parent": "Rack." + label,
                    "origin": [
                        sg * (191 + (x - 191) * 0.971) * 0.001,
                        (z + 14.2) * 0.001,
                        -y * 0.001,
                    ],
                    "axis": [0, 0, 1],
                }
    return clean(top), sockets


def main():
    raw = surface(RAW, HASH)
    assert len(raw[1]) == 1967030
    shell, t1, t2 = components(raw)
    assert (len(t1[1]), len(t2[1])) == (1184, 532)
    bottom, top = cut(shell, 2, 114)
    pins = legs(bottom)

    # Follow the angled shoulder brace. Leave the entire upper grille and
    # the small outboard housings on the rigid rack when the arm elevates.
    def edge(z):
        return 261 + np.clip((z - 258) * 0.87, 0, 43)

    top, arm = cut(top, 0, 0, distance=lambda x, y, z: x - edge(z))
    _, top = cut(top, 0, 0, distance=lambda x, y, z: x + edge(z))
    arms(arm)
    top, sockets = racks(top)
    core, roof = cut(top, 2, 321)
    core, engine = cut(core, 1, 274)
    aux, core = cut(
        core,
        1,
        0,
        distance=lambda x, y, z: (
            y
            + 233
            + np.clip((z - 180) * 4, 0, 170)
            + np.clip((abs(x - 46) - 22) * 2, 0, 95)
        ),
    )
    roof[0][:, 0] *= 0.934
    roof[0][:, 2] -= 1.4
    engine[0][:, 2] -= 7
    engine[0][:, 0] *= 0.972
    save("Chassis", clean(core), "Pelvis", (0, 58, 114))
    save("Roof", clean(roof), "Chassis", (0, 79, 321))
    save("Engine", clean(engine), "Chassis", (0, 274, 240))
    save("RingAux", clean(aux), "Chassis", (46, -233, 157))
    out = BASE / "Mechanical"
    out.mkdir(exist_ok=True)
    for path, data in [
        (out / "sockets.json", sockets),
        (CACHE / "pins.json", pins),
        (
            CACHE / "pivots.json",
            dict(Pelvis=pivots.pop("Pelvis"), Chassis=pivots.pop("Chassis"), **pivots),
        ),
    ]:
        path.write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    main()
