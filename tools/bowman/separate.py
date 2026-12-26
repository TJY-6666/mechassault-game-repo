"""Bowman 静态母版拆件，所有尺寸以 Blender 坐标乘 1000 表示。"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from hi3d.shells import components, cut, save_shell
from hi3d.surface import surface

BASE = ROOT / "art/Bowman"
CACHE = ROOT / "tmp/bowman-mechanical"
CACHE.mkdir(exist_ok=True, parents=True)
RAW = BASE / "Hi3D/Bowman-Hi3D.glb"
HASH = "e473356ee7cf1294fa1db7cae2bc002419fcc39a4cd6271c95689a869530acc0"
LIFT = 31
pivots = {}


def save(key, s, parent, xyz):
    if key.split(".")[0] in {
        "Chassis",
        "Engine",
        "Roof",
        "Shoulder",
        "Pod",
        "MuzzleHigh",
        "MuzzleLow",
    }:
        s = (s[0].copy(), *s[1:])
        s[0][:, 2] += LIFT
        xyz = (*xyz[:2], xyz[2] + (LIFT / 2 if key == "Chassis" else LIFT))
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


def waist(x, y):
    # Stay above the hip disk, curve below the radiator, and follow the
    # vertical seam behind the longer lower gun housings.
    hip = np.clip((abs(x) - 135) * 0.48, 0, 22) * np.clip((y + 28) / 36, 0, 1)
    grille = np.clip((y - 87) * 1.09, 0, 38) * np.clip((132 - abs(x)) / 28, 0, 1)
    return 66 + hip - grille - np.clip((-y - 12) * 4.87, 0, 172)


def boxes(x, y):
    return np.maximum(
        195 + np.clip((195 - abs(x)) * 0.41, 0, 55),
        np.maximum(
            207 + (147 - abs(x)) * 1.26, 206 + (136 - abs(x)) * 0.68 + (85 - y) * 0.62
        ),
    )


def leg(x, y, z):
    return (
        122
        - np.clip((-z - 16) * 0.92, 0, 111)
        + np.clip((-y - 1) * 0.69, 0, 25) * np.clip((z + 120) / 75, 0, 1)
    )


def struts(x, y):
    return np.maximum(
        139, np.maximum(162 + (147 - abs(x)) * 2.0, 161 + (121 - y) * 1.72)
    )


def left(pair_mesh):
    return next(c for c in components(pair_mesh) if c[0][:, 0].mean() > 0)


def legs(bottom, sockets):
    pel, donor = cut(bottom, 0, 0, distance=lambda x, y, z: x - leg(x, y, z))
    _, pel = cut(pel, 0, 0, distance=lambda x, y, z: x + leg(x, y, z))

    def exhaust(x, y, z):
        return y - 108 - np.clip((np.hypot(abs(x) - 62, z + 8) - 33) * 3, 0, 145)

    pel, jets = cut(clean(pel), 1, 0, distance=exhaust)
    save("Pelvis", clean(pel), None, (0, 36, 14))
    jet = left(jets)
    jet[0][:, 1] -= 1.5
    pair("Jet", jet, "Pelvis", (62, 109, -8))
    for side, sign in [(".L", 1), (".R", -1)]:
        sockets["Thruster" + side] = {
            "parent": "Jet" + side,
            "origin": [sign * 0.062, -0.029, -0.145],
            "axis": [0, -0.8, -0.6],
        }
    shin, thigh = cut(donor, 2, -169.0)
    foot, shin = cut(shin, 2, -382)
    floor = min(foot[0][:, 2])
    x, y, z = foot[0].T
    for dist, start, end in [(x - 176, 49, 93), (176 - x, 49, 93), (y - 15, 48, 72)]:
        dz = z[dist > end].min() - floor
        z -= (
            dz
            * np.clip((dist - start) / (end - start), 0, 1)
            * np.clip((-z - 450) / 32, 0, 1)
        )
    z[:] = np.maximum(z, floor)
    # Round over the two inner hip cheeks where they face the chin mounts.
    x, y, z = thigh[0].T
    y += 15 * np.clip((-y + 4) / 46, 0, 1) * np.clip((166 - x) / 35, 0, 1)
    pair("Thigh", clean(thigh), "Pelvis", (168, 66, 14))
    pair("Shin", clean(shin), "Thigh", (176, 174, -169.0))
    pair("Foot", clean(foot), "Shin", (176, -4, -382))
    return {
        side: {
            "upper": [sg * 238, 124.0, -96.0],
            "lower": [sg * 268, 91.0, -277.0],
            "radius": 10.8,
        }
        for side, sg in [(".L", 1), (".R", -1)]
    }


def shoulders(top, sockets):
    # The lower edge follows the existing V brace and clears the cockpit roof.
    core, racks = cut(top, 2, 0, distance=lambda x, y, z: z - boxes(x, y), curve=boxes)
    body, arms = cut(
        clean(core), 2, 0, distance=lambda x, y, z: z - struts(x, y), curve=struts
    )
    link = left(arms)
    bx, by, bz = link[0].T
    bz += -1.3 + np.clip((bz - 170) / 36, 0, 1) * np.clip((by - 110) / 28, 0, 1) * 10.0
    pair("Shoulder", link, "Chassis", (162, 138, 155))
    rack = left(racks)
    shift = np.array([7.0, 1.0, 7.0])
    rack[0][:] += shift
    pair("Pod", rack, "Shoulder", (181, 127, 232))
    # The inboard position in the bottom row is a raised plate on both sides.
    for side, sign in [("L", 1), ("R", -1)]:
        for row, z in enumerate([436.5, 391.7, 346.3, 302.0]):
            for col, x in enumerate([156.2, 202.6, 249.0, 294.0]):
                covered = row == 3 and col == 0
                label = (
                    f"Cap.{side}" if covered else f"Bank{side}{4 * row + col + 1:02d}"
                )
                x1, y1, z1 = (
                    [x, 33.2 if covered else 36.8 - row * 0.21, z] + shift
                ) * 0.001
                sockets[label] = {
                    "parent": "Pod." + side,
                    "origin": [sign * x1, z1 + LIFT * 0.001, -y1],
                    "axis": [0, 0, 1],
                }
    return body


def front(core):
    core, roof = cut(core, 2, 277)
    core, engine = cut(
        core,
        1,
        127,
        distance=lambda x, y, z: y - 127 - np.clip((abs(x) - 80) * 1.83, 0, 104),
    )
    roof[0][:, 2] -= 1.55
    engine[0][:, 1] -= 1.85
    engine[0][:, 0] *= 0.976
    x, _y, z = engine[0].T
    z += 12 * np.clip((80 - z) / 31, 0, 1) * np.clip((abs(x) - 44) / 35, 0, 1)
    save("Roof", clean(roof), "Chassis", (0, -50, 277))
    save("Engine", clean(engine), "Chassis", (0, 127, 118))

    def chin(x, y, z):
        return y + 243 + np.clip((np.hypot(abs(x) - 147.7, z + 60) - 35) * 2.5, 0, 150)

    lower, core = cut(core, 1, 0, distance=chin)
    tip = left(lower)
    tip[0][:, 1] += 1.3
    pair("MuzzleLow", tip, "Chassis", (147.7, -243, -60.1))

    def brow(x, y, z):
        return y + 276 + np.clip((np.hypot(abs(x) - 39, z - 19.5) - 19) * 2.3, 0, 91)

    upper, core = cut(core, 1, 0, distance=brow)
    tip = left(upper)
    tip[0][:, 1] += 1.1
    pair("MuzzleHigh", clean(tip), "Chassis", (39, -276, 19.5))
    return core


def main():
    raw = surface(RAW, HASH)
    shell, *loose = components(raw)
    assert len(shell[1]) == 1979742 and [len(c[1]) for c in loose] == [88, 14, 6]
    bottom, top = cut(
        shell, 2, 0, distance=lambda x, y, z: z - waist(x, y), curve=waist
    )
    sockets = {}
    pins = legs(bottom, sockets)
    top = shoulders(top, sockets)
    core = front(top)
    # Leave a curved clearance under the chin. Taper the adjustment to zero
    # before it reaches the barrel seats, hip centre or front window.
    x, y, z = core[0].T
    recess = (
        np.clip((-y + 8) / 63, 0, 1)
        * np.clip((216 + y) / 92, 0, 1)
        * np.clip((123 - z) / 82, 0, 1)
    )
    x *= 1 - 0.27 * np.clip((y + 167) / 88, 0, 1) * np.clip(
        (103 - z) / 73, 0, 1
    ) * np.clip((-y + 2) / 32, 0, 1)
    y -= 46 * recess
    z += 7 * recess
    z += 24 * np.clip((y - 73) / 33, 0, 1) * np.clip((92 - z) / 28, 0, 1)
    save("Chassis", clean(core), "Pelvis", (0, 36, 66))
    assert len(sockets) == 34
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
