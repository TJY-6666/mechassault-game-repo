"""Mad Cat 静态母版拆件，所有尺寸以 Blender 坐标乘 1000 表示。"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from hi3d.shells import components, cut, save_shell
from hi3d.surface import surface

BASE = ROOT / "art/Mad Cat"
CACHE = ROOT / "tmp/mad-cat-mechanical"
CACHE.mkdir(exist_ok=True, parents=True)
RAW = BASE / "Hi3D/Mad Cat-Hi3D.glb"
HASH = "772f7a9c93b3b3de30fc91ab93b923a802ceb1a5d00e14ad908bad1b371ae06b"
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
        print(
            [(list(c[0].min(0).round()), list(c[0].max(0).round())) for c in chips[:2]]
        )
        print("shell fragments", len(main[1]), [len(c[1]) for c in chips[:8]])
    assert sum(len(c[1]) for c in chips) < limit
    return main


def legs(bottom):
    def side(z):
        return 112 - np.clip((-z - 63) * 0.8, 0, 104) + np.clip((z - 36) * 2, 0, 82)

    pel, donor = cut(bottom, 0, 0, distance=lambda x, y, z: x - side(z))
    _, pel = cut(pel, 0, 0, distance=lambda x, y, z: x + side(z))
    save("Pelvis", clean(pel), None, (0, 44, -22))

    def knee(x, y):
        return -181.27 + np.clip((y - 212.15) * 0.62, 0, 54)

    shin, thigh = cut(
        clean(donor), 2, 0, distance=lambda x, y, z: z - knee(x, y), curve=knee
    )
    foot, shin = cut(clean(shin), 2, -356)
    foot = clean(foot)
    x, y, z = foot[0].T
    floor = z.min()
    for d in (x - 192, 192 - x, y - 33, 33 - y):
        dz = z[d > 126].min() - floor
        z -= dz * np.clip((d - 96) / 30, 0, 1) * np.clip((-z - 453) / 32, 0, 1)
    z[:] = np.maximum(z, floor)
    pair("Thigh", clean(thigh), "Pelvis", (150, 44, -22))
    pair("Shin", clean(shin), "Thigh", (192, 229, -185))
    pair("Foot", foot, "Shin", (192, 31, -356))
    return {
        side: {
            "upper": [i * 204, 94, -84],
            "lower": [i * 211, 92, -293],
            "radius": 11.6,
        }
        for side, i in [(".L", 1), (".R", -1)]
    }


def arms(arm):
    arm[0][:, 0] += 10
    pod, link = cut(clean(arm), 2, 114)
    tip, pod = cut(clean(pod), 1, -216)
    tip[0][:, 1] += 1.15
    pair("Shoulder", clean(link), "Chassis", (279, 48, 200))
    pair("Pod", clean(pod), "Shoulder", (338, 15, 114))
    pair("MuzzleHigh", clean(tip), "Pod", (327, -216, 31))


def racks(top):
    def profile(x, y):
        return (
            273
            - np.clip((abs(x) - 254) * 0.3, 0, 4)
            + np.clip((139 - abs(x)) * 6, 0, 280)
        )

    top, rack = cut(
        top, 2, 0, distance=lambda x, y, z: z - profile(x, y), curve=profile
    )
    rack, other, *chips = components(rack)
    assert len(other[1]) > 0.78 * len(rack[1]) and sum(len(c[1]) for c in chips) < 1200
    if rack[0][:, 0].mean() < 0:
        rack = other
    # Keep the original 15 red cells, lift the inner dark insert to a sealed face.
    x, y, z = rack[0].T
    weight = np.clip((12.5 - np.hypot(x - 178, z - 320)) / 3, 0, 1)
    y -= weight * np.clip((-y - 55) / 14, 0, 1) * np.clip(y + 83, 0, 10) * 0.97
    rack[0][:, 2] -= 1.2
    pair("Rack", rack, "Chassis", (245, 85, 273))
    sockets = {}
    for label, sg in [("L", 1), ("R", -1)]:
        for row, z in enumerate([458, 412, 366, 320]):
            for col, x in enumerate([178, 226, 274, 322]):
                if row == 3 and col == 0:
                    continue
                sockets[f"Bank{label}{4 * row + col + 1:02d}"] = {
                    "parent": "Rack." + label,
                    "origin": [sg * x * 0.001, (z + 14.8) * 0.001, 0.086],
                    "axis": [0, 0, 1],
                }
    return clean(top), sockets


def main():
    shell, *loose = components(surface(RAW, HASH))
    assert len(shell[1]) == 1973604
    assert sum(len(c[1]) for c in loose) < 983
    top, sockets = racks(shell)

    def edge(z):
        return 264 - np.clip((143 - z) * 1.9, 0, 27) + np.clip((-z - 78) * 6, 0, 250)

    top, arm = cut(top, 0, 0, distance=lambda x, y, z: x - edge(z))
    _, top = cut(top, 0, 0, distance=lambda x, y, z: x + edge(z))
    arms(arm)
    bottom, top = cut(clean(top), 2, 79)
    pins = legs(bottom)
    aux, core = cut(
        top,
        1,
        0,
        distance=lambda x, y, z: (
            y + 124 + np.clip((np.hypot(abs(x) - 149, z - 209) - 18) * 5, 0, 200)
        ),
    )
    aux = next(c for c in components(aux) if c[0][:, 0].mean() > 0)
    aux[0][:, 1] += 1.15
    pair("MuzzleLow", aux, "Chassis", (149, -124, 209.5))
    core, roof = cut(clean(core), 2, 337)
    core, engine = cut(
        core,
        1,
        0,
        distance=lambda x, y, z: (
            y
            - 118
            - np.clip((abs(x) - 124) * 3, 0, 120)
            - np.clip((165 - z) * 3, 0, 100)
        ),
    )
    # Recess the rear grille beneath the upper lip and pare the hidden side flanges.
    engine[0][:, 2] -= 9.6
    engine[0][:, 0] *= 0.916
    roof[0][:, 0] *= 0.934
    roof[0][:, 2] -= 1.3
    engine[0][:, 1] -= 1.25
    save("Chassis", clean(core), "Pelvis", (0, 44, 79))
    save("Roof", clean(roof), "Chassis", (0, 0, 337))
    save("Engine", clean(engine), "Chassis", (0, 118, 207))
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
