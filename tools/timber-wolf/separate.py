"""Timber Wolf 静态母版拆件，所有尺寸以 Blender 坐标乘 1000 表示。"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from hi3d.shells import components, cut, save_shell
from hi3d.surface import surface

BASE = ROOT / "art/Timber Wolf"
CACHE = ROOT / "tmp/timber-wolf-mechanical"
CACHE.mkdir(exist_ok=True, parents=True)
RAW = BASE / "Hi3D/Timber Wolf-Hi3D.glb"
HASH = "b73e07e4f07fb1b2ea8a896fc4d1a7384e73a7850c4dd419b4e285843a805e23"
pivots = {}


def save(key, s, parent, xyz):
    if key.split(".")[0] in {
        "Chassis",
        "Roof",
        "Engine",
        "Pod",
        "Shoulder",
        "Rack",
        "MuzzleLow",
        "MuzzleCheek",
        "MuzzleHigh",
    }:
        s = (s[0].copy(), *s[1:])
        s[0][:, 2] += 19
        xyz = (xyz[0], xyz[1], xyz[2] + (9.5 if key == "Chassis" else 19))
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
        print(
            [(list(c[0].min(0).round()), list(c[0].max(0).round())) for c in chips[:2]]
        )
        print("shell fragments", len(main[1]), [len(c[1]) for c in chips[:8]])
    assert sum(len(c[1]) for c in chips) < limit
    return main


def legs(bottom):
    def side(z):
        return 106 - np.clip((-z + 12) * 0.94, 0, 100)

    pel, donor = cut(bottom, 0, 0, distance=lambda x, y, z: x - side(z))
    _, pel = cut(pel, 0, 0, distance=lambda x, y, z: x + side(z))
    save("Pelvis", clean(pel), None, (0, 33, 35))
    # Remove the fused section of the rear damper between its two lug castings.
    front, _old = cut(
        clean(donor),
        1,
        0,
        distance=lambda x, y, z: (
            y
            - (
                107
                + (z + 220) * 0.32
                + np.clip((-z - 345) * 3, 0, 470)
                + np.clip((z + 151) * 3, 0, 300)
            )
        ),
    )
    shin, thigh = cut(clean(front), 2, -156.5)
    # The closure across the removed hydraulic shell forms a raised ridge.
    # Recess it progressively without collapsing the original UV triangles.
    _, y, z = shin[0].T
    recess = 95 + 0.32 * (z + 220)
    y -= 0.87 * np.maximum(y - recess, 0) * np.clip((z + 338) / 46, 0, 1)
    foot, shin = cut(clean(shin), 2, -396)
    foot = clean(foot)
    x, y, z = foot[0].T
    floor = z.min()
    for d in (x - 196, 196 - x, y + 3, -3 - y):
        dz = z[d > 152].min() - floor
        z -= dz * np.clip((d - 92) / 60, 0, 1) * np.clip((-z - 434) / 35, 0, 1)
    z[:] = np.maximum(z, floor)
    pair("Thigh", clean(thigh), "Pelvis", (106, 33, 35))
    pair("Shin", clean(shin), "Thigh", (194, 114, -129))
    pair("Foot", foot, "Shin", (196, -4, -396))
    return {
        side: {
            "upper": [i * 196, 179, -72],
            "lower": [i * 196, 90, -368],
            "radius": 11.7,
        }
        for side, i in [(".L", 1), (".R", -1)]
    }


def arms(arm):
    arm[0][:, 0] += 15
    pod, link = cut(clean(arm), 2, 150)
    link[0][:, 2] -= 11 * np.clip((link[0][:, 2] - 240) / 52, 0, 1)
    face, pod = cut(
        clean(pod),
        1,
        0,
        distance=lambda x, y, z: (
            y + 174 + np.clip((np.hypot(x - 298, z - 86) - 22) * 2.8, 0, 44)
        ),
    )
    low, high = cut(clean(face), 2, 60)
    pair("Shoulder", clean(link), "Chassis", (252, 151, 230))
    pair("Pod", clean(pod), "Shoulder", (324, 170, 150))
    for label, nose, z in [("MuzzleHigh", high, 86.5), ("MuzzleLow", low, 38.2)]:
        nose[0][:, 1] += 1.2
        nose[0][:, 2] += (1 if label == "MuzzleHigh" else -1) * np.clip(
            1 - np.abs(nose[0][:, 2] - 60) / 9, 0, 1
        )
        pair(
            label, clean(nose), "Pod", (298, -174 if label == "MuzzleHigh" else -218, z)
        )


def racks(top):
    def profile(x, y):
        return 294 + np.clip((135 - abs(x)) * 4.1, 0, 225)

    top, rack = cut(
        top, 2, 0, distance=lambda x, y, z: z - profile(x, y), curve=profile
    )
    rack, other, *chips = components(rack)
    assert len(other[1]) > 0.8 * len(rack[1]) and sum(len(c[1]) for c in chips) < 1800
    if rack[0][:, 0].mean() < 0:
        rack = other
    rack[0][:, 2] -= 1.2
    pair("Rack", rack, "Chassis", (225, 152, 294))
    sockets = {}
    for label, sg in [("L", 1), ("R", -1)]:
        for row, z in enumerate([466, 421.3, 376.7, 333]):
            for col, x in enumerate([169, 212, 255.5, 304]):
                if row == 3 and col == 0:
                    continue
                sockets[f"Bank{label}{4 * row + col + 1:02d}"] = {
                    "parent": "Rack." + label,
                    "origin": [sg * x * 0.001, (z + 17.8) * 0.001, -0.022],
                    "axis": [0, 0, 1],
                }
    return clean(top), sockets


def main():
    shell, *loose = components(surface(RAW, HASH))
    assert len(shell[1]) == 1973380 and not loose
    top, sockets = racks(shell)

    def edge(z):
        return 204 + np.clip((z - 117) * 0.46, 0, 33) + np.clip((-z - 19) * 4, 0, 225)

    top, arm = cut(top, 0, 0, distance=lambda x, y, z: x - edge(z))
    _, top = cut(top, 0, 0, distance=lambda x, y, z: x + edge(z))
    arms(arm)
    bottom, top = cut(clean(top), 2, 102.5)
    pins = legs(bottom)
    aux, core = cut(
        top,
        1,
        0,
        distance=lambda x, y, z: (
            y + 92 + np.clip((np.hypot(abs(x) - 130, z - 242) - 12) * 7, 0, 200)
        ),
    )
    aux = next(c for c in components(aux) if c[0][:, 0].mean() > 0)
    aux[0][:, 1] += 1.15
    pair("MuzzleCheek", aux, "Chassis", (130, -92, 242))
    core, roof = cut(clean(core), 2, 383)
    core, engine = cut(
        core,
        1,
        0,
        distance=lambda x, y, z: (
            y
            - 194
            - np.clip((abs(x) - 115) * 3, 0, 120)
            - np.clip((184 - z) * 3, 0, 100)
        ),
    )
    engine[0][:, 2] -= 7
    engine[0][:, 1] -= 1.25
    roof[0][:, 0] *= 0.936
    roof[0][:, 2] -= 1.3
    save("Chassis", clean(core), "Pelvis", (0, 33, 102.5))
    save("Roof", clean(roof), "Chassis", (0, 0, 383))
    save("Engine", clean(engine), "Chassis", (0, 194, 282))
    assert len(sockets) == 30
    out = BASE / "Mechanical"
    out.mkdir(exist_ok=True)
    ordered = {k: pivots[k] for k in ["Pelvis", "Chassis", "Roof", "Engine"]}
    for side in [".L", ".R"]:
        for name in [
            "Rack",
            "Shoulder",
            "Pod",
            "MuzzleHigh",
            "MuzzleLow",
            "MuzzleCheek",
            "Thigh",
            "Shin",
            "Foot",
        ]:
            ordered[name + side] = pivots[name + side]
    assert ordered == pivots
    for path, data in [
        (out / "sockets.json", sockets),
        (CACHE / "pins.json", pins),
        (CACHE / "pivots.json", ordered),
    ]:
        path.write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    main()
