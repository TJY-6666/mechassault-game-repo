"""Ymir 静态母版拆件，所有尺寸以 Blender 坐标乘 1000 表示。"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from hi3d.shells import components, cut, save_shell
from hi3d.surface import surface

BASE = ROOT / "art/Ymir"
CACHE = ROOT / "tmp/ymir-mechanical"
CACHE.mkdir(exist_ok=True, parents=True)
RAW = BASE / "Hi3D/Ymir-Hi3D.glb"
HASH = "ebf8e453dbbdf0c6c191b507d09d7dd45f3e4f3a493d5fc1b2e98e70da60d95e"
pivots = {}


def save(key, s, parent, xyz):
    if key.split(".")[0] in {
        "Chassis",
        "Roof",
        "Engine",
        "Pod",
        "Shoulder",
        "Tower",
        "MuzzleLow",
        "MuzzleTower",
        "MuzzleHigh",
    }:
        s = (s[0].copy(), *s[1:])
        s[0][:, 2] += 27
        xyz = (xyz[0], xyz[1], xyz[2] + (13.5 if key == "Chassis" else 27))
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
    def inner(z):
        return 69 - np.clip((-82 - z) * 0.68, 0, 68) - np.clip((z + 53) * 0.65, 0, 65)

    pel, leg = cut(bottom, 0, 0, distance=lambda x, y, z: x - inner(z))
    _, pel = cut(pel, 0, 0, distance=lambda x, y, z: x + inner(z))
    save("Pelvis", clean(pel), None, (0, 54, -59))
    leg = clean(leg)
    x, y, z = leg[0].T
    y -= 57 * np.clip(np.minimum((-63 - z) / 160, (z + 401) / 173), 0, 1)
    x += 22 * np.clip((-51 - z) / 151, 0, 1)

    def rim(x, y):
        return -174 - np.clip((y + 17) * 1.55, 0, 52)

    shin, thigh = cut(leg, 2, 0, distance=lambda x, y, z: z - rim(x, y), curve=rim)
    foot, shin = cut(clean(shin), 2, -405)
    foot = clean(foot)
    _, foot = cut(foot, 2, -493.5)
    foot = clean(foot)
    # Restore the tread thickness below the yellow armour after removing
    # the noisy underside. Keep the contact patch flat for the gait solver.
    z = foot[0][:, 2]
    z -= 6.0 * np.clip((-z - 478) / 15.5, 0, 1)
    pair("Thigh", clean(thigh), "Pelvis", (70, 54, -59))
    pair("Shin", clean(shin), "Thigh", (149, -7, -227))
    pair("Foot", foot, "Shin", (160, 58, -405))
    return {
        side: {
            "upper": [i * 157, 112, -99],
            "lower": [i * 157, 130, -340],
            "radius": 10.5,
        }
        for side, i in [(".L", 1), (".R", -1)]
    }


def arms(arm):
    arm[0][:, 0] += 25

    def elbow(x, y):
        return 100 + np.clip((15 - y) * 0.62, 0, 45)

    pod, shoulder = cut(
        clean(arm), 2, 0, distance=lambda x, y, z: z - elbow(x, y), curve=elbow
    )
    pair("Shoulder", clean(shoulder), "Chassis", (217, 73, 201))
    tubes, pod = cut(clean(pod), 1, -172.5)
    low, high = sorted(components(tubes), key=lambda part: part[0][:, 2].mean())
    # The source upper barrel has a painted, nearly flush centre.
    # Recess its existing inner disc, keeping the silver rim and original UVs.
    x, y, z = high[0].T
    radius = np.hypot(x - 281, z - 74)
    y += np.clip((15.3 - radius) / 3.5, 0, 1) * np.clip((-y - 198) / 6, 0, 1) * 20
    for name, tube, z in [("MuzzleLow", low, -4), ("MuzzleHigh", high, 74)]:
        tube[0][:, 1] += 1.1
        pair(name, clean(tube), "Pod", (281, -172.5, z))
    pair("Pod", clean(pod), "Shoulder", (296, 80, 100))


def main():
    shell, *loose = components(surface(RAW, HASH))
    # Five isolated flecks on the rear grille do not attach to the main shell.
    assert len(shell[1]) == 1975762
    assert [len(m[1]) for m in loose] == [758, 602, 328, 18, 18]
    assert all(m[0][:, 1].min() > 225 for m in loose)
    shell, tower = cut(shell, 2, 290)
    front, tower = cut(clean(tower), 1, -61)
    front[0][:, 1] += 1.1
    tower[0][:, 2] -= 1.2
    front[0][:, 2] -= 1.2
    save("Tower", clean(tower), "Chassis", (-181, 129, 290))
    save("MuzzleTower", clean(front), "Tower", (-176, -61, 430))

    def edge(y, z):
        return (
            207
            - np.clip((126 - z) * 0.66, 0, 44)
            + np.clip((-54 - z) * 0.2, 0, 3)
            + np.clip((y - 137) * 1.1, 0, 86)
            + np.clip((-71 - z) * 2.1, 0, 220)
        )

    shell, arm = cut(clean(shell), 0, 0, distance=lambda x, y, z: x - edge(y, z))
    _, shell = cut(
        shell,
        0,
        0,
        distance=lambda x, y, z: x + edge(y, z) + np.clip((z - 237) * 1.9, 0, 98),
    )
    arms(arm)
    bottom, top = cut(clean(shell), 2, 7)
    pins = legs(bottom)
    top, roof = cut(
        top,
        2,
        0,
        distance=lambda x, y, z: (
            z
            - 232
            - np.clip((abs(x) - 66) * 1.25, 0, 92)
            - np.clip((y + 60) * 1.1, 0, 85)
        ),
    )
    roof[0][:, 2] -= 1.1
    save("Roof", clean(roof), "Chassis", (0, -91, 232))
    hull, engine = cut(clean(top), 1, 208)
    engine[0][:, 1] -= 1.2
    save("Engine", clean(engine), "Chassis", (0, 208, 142))
    save("Chassis", clean(hull), "Pelvis", (0, 54, 7))
    # Fit the angled ring in a plane normal to its measured bore.
    angle = np.deg2rad(16.2)
    sockets = {
        "MuzzleTower": {
            "parent": "MuzzleTower",
            "origin": [-0.17458, 0.47895, 0.14093],
            "axis": [0, float(np.sin(angle)), float(np.cos(angle))],
        }
    }
    out = BASE / "Mechanical"
    out.mkdir(exist_ok=True)
    ordered = {
        k: pivots[k]
        for k in ["Pelvis", "Chassis", "Roof", "Engine", "Tower", "MuzzleTower"]
    }
    for side in [".L", ".R"]:
        for name in [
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
