"""Catapult 静态母版拆件，所有尺寸以 Blender 坐标乘 1000 表示。"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from hi3d.shells import components, cut, save_shell
from hi3d.surface import surface

BASE = ROOT / "art/Catapult"
CACHE = ROOT / "tmp/catapult-mechanical"
CACHE.mkdir(exist_ok=True, parents=True)
RAW = BASE / "Hi3D/Catapult-Hi3D.glb"
HASH = "82a67a0416dce483c6a8b1cdcb6f757a8e667cf04f368ac5f0f8bc09053ef35c"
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
    # Follow the top edge of the red hip disk and descend below both rear grilles.
    hip = np.clip((abs(x) - 150) * 0.38, 0, 22) * np.clip((y + 72) / 38, 0, 1)
    aft = np.clip((y - 89) * 1.11, 0, 26) * np.clip((117 - abs(x)) / 22, 0, 1)
    return 72 + hip - aft - np.clip((-y - 47) * 4.5, 0, 160)


def boxes(x, y):
    return np.maximum(
        216 + np.clip((146 - abs(x)) * 0.55, 0, 43),
        np.maximum(264 + (58 - abs(x)) * 1.9, 235 + (48 - y) * 1.65),
    )


def leg(x, y, z):
    return (
        129
        - np.clip((-z - 32) * 0.37, 0, 106)
        + np.clip((-y - 33) * 0.36, 0, 23) * np.clip((z + 75) / 59, 0, 1)
    )


def struts(x, y):
    return np.maximum(
        128, np.maximum(143 + (135 - abs(x)) * 1.89, 147 + (132 - y) * 1.5)
    )


def left(pair_mesh):
    return next(c for c in components(pair_mesh) if c[0][:, 0].mean() > 0)


def legs(bottom, sockets):
    pel, donor = cut(bottom, 0, 0, distance=lambda x, y, z: x - leg(x, y, z))
    _, pel = cut(pel, 0, 0, distance=lambda x, y, z: x + leg(x, y, z))

    def exhaust(x, y, z):
        return y - 68.4 - np.clip((np.hypot(abs(x) - 84, z + 24) - 40) * 3, 0, 126)

    pel, jets = cut(clean(pel), 1, 0, distance=exhaust)
    save("Pelvis", clean(pel), None, (0, 48, 19))
    jet = left(jets)
    jet[0][:, 1] -= 1.5
    jet[0][:, 0] -= 12
    pair("Jet", jet, "Pelvis", (73, 68, -22))
    for side, sign in [(".L", 1), (".R", -1)]:
        sockets["Thruster" + side] = {
            "parent": "Jet" + side,
            "origin": [sign * 0.078, -0.041, -0.095],
            "axis": [0, -0.8, -0.6],
        }
    shin, thigh = cut(donor, 2, -158.6)
    foot, shin = cut(shin, 2, -373)
    floor = min(foot[0][:, 2])
    x, y, z = foot[0].T
    for dist, start, end in [(x - 180, 42, 85), (180 - x, 42, 85), (y - 12, 48, 72)]:
        dz = z[dist > end].min() - floor
        z -= (
            dz
            * np.clip((dist - start) / (end - start), 0, 1)
            * np.clip((-z - 450) / 32, 0, 1)
        )
    z[:] = np.maximum(z, floor)
    pair("Thigh", clean(thigh), "Pelvis", (172, 50, 19))
    pair("Shin", clean(shin), "Thigh", (180, 145, -158.6))
    pair("Foot", clean(foot), "Shin", (180, 7, -373))
    return {
        side: {
            "upper": [sg * 282.5, 123.0, -113.0],
            "lower": [sg * 282.5, 54.0, -254.0],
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
    _bx, by, bz = link[0].T
    bz += -1.3 + np.clip((bz - 174) / 37, 0, 1) * np.clip((by - 114) / 35, 0, 1) * 10.0
    pair("Shoulder", link, "Chassis", (162, 136, 146))
    rack = left(racks)
    shift = np.array([7.0, 3.0, 8.0])
    rack[0][:] += shift
    pair("Pod", rack, "Shoulder", (150.0, 119.0, 239.0))
    # Surveyed centres of the left panel's recessed 4x4 matrix. Keep the original UVs.
    for side, sign in [("L", 1), ("R", -1)]:
        for row, z in enumerate([441.2, 399.7, 358.9, 316.3]):
            for col, x in enumerate([129.2, 170.8, 207.7, 249.1]):
                x1, y1, z1 = ([x, 26.5 - row * 0.32, z] + shift) * 0.001
                sockets[f"Bank{side}{4 * row + col + 1:02d}"] = {
                    "parent": "Pod." + side,
                    "origin": [sign * x1, z1 + LIFT * 0.001, -y1],
                    "axis": [0, 0, 1],
                }
    return body


def front(core):
    core, roof = cut(core, 2, 267)
    core, engine = cut(
        core,
        1,
        144,
        distance=lambda x, y, z: y - 147 - np.clip((abs(x) - 99) * 1.68, 0, 58),
    )
    roof[0][:, 2] -= 1.55
    engine[0][:, 1] -= 1.85
    engine[0][:, 0] *= 0.976
    # Keep the grille upright while rounding the lip that faces the hip disk.
    x, _y, z = engine[0].T
    z += 9 * np.clip((92 - z) / 27, 0, 1) * np.clip((abs(x) - 47) / 29, 0, 1)
    save("Roof", clean(roof), "Chassis", (0, -79, 267))
    save("Engine", clean(engine), "Chassis", (0, 147, 124))

    def chin(x, y, z):
        return y + 263 + np.clip((np.hypot(abs(x) - 87, z - 12) - 26) * 1.95, 0, 110)

    lower, core = cut(core, 1, 0, distance=chin)
    tip = left(lower)
    tip[0][:, 1] += 1.3
    pair("MuzzleLow", tip, "Chassis", (87.1, -263, 11.9))
    # Retain solid material behind both blind holes before bisecting the shared collar.
    upper, core = cut(core, 1, -307.0)
    _, tip = cut(clean(upper), 0, 0.16)
    tip[0][:, 1] += 1.1
    pair("MuzzleHigh", clean(tip), "Chassis", (18.9, -307, 100.6))
    return core


def main():
    raw = surface(RAW, HASH)
    shell, *loose = components(raw)
    assert not loose and len(shell[1]) == 1979226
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
        np.clip((-y - 10) / 85, 0, 1)
        * np.clip((259 + y) / 90, 0, 1)
        * np.clip((128 - z) / 81, 0, 1)
    )
    x *= 1 - 0.22 * np.clip((y + 162) / 76, 0, 1) * np.clip(
        (112 - z) / 67, 0, 1
    ) * np.clip((-y - 29) / 32, 0, 1)
    y -= 25 * recess
    z += 6 * recess
    # Relieve the inside of the aft skirt above the thigh at full turn.
    z += 12 * np.clip((y - 83) / 22, 0, 1) * np.clip((98 - z) / 31, 0, 1)
    save("Chassis", clean(core), "Pelvis", (0, 48, 72))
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
