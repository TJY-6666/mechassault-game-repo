"""Prometheus 静态母版拆件，所有尺寸以 Blender 坐标乘 1000 表示。"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from hi3d.shells import components, cut, save_shell
from hi3d.surface import surface

BASE = ROOT / "art/Prometheus"
CACHE = ROOT / "tmp/prometheus-mechanical"
CACHE.mkdir(exist_ok=True, parents=True)
RAW = BASE / "Hi3D/Prometheus-Hi3D.glb"
HASH = "221e5c1fb04fb28cdbbf06eac5073451652547cd110fd852b4cab022731ce6c9"
pivots = {}


def save(key, s, parent, xyz):
    if key.split(".")[0] in {
        "Chassis",
        "Roof",
        "Engine",
        "Pod",
        "Shoulder",
        "ChestPod",
        "MuzzleLow",
        "MuzzleChest",
        "MuzzleHigh",
    }:
        s = (s[0].copy(), *s[1:])
        s[0][:, 2] += 25
        xyz = (xyz[0], xyz[1], xyz[2] + (12.5 if key == "Chassis" else 25))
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
        return 50 - np.clip((z - 80) * 0.53, 0, 43) - np.clip((32 - z) * 0.57, 0, 48)

    pel, donor = cut(bottom, 0, 0, distance=lambda x, y, z: x - inner(z))
    _, pel = cut(pel, 0, 0, distance=lambda x, y, z: x + inner(z))
    save("Pelvis", clean(pel), None, (0, 44, 55))
    donor = clean(donor)
    # Put the AA knee plate ahead of the hip and ankle for a load-bearing stance.
    x, y, z = donor[0].T
    y -= 43 * np.clip(np.minimum((46 - z) / 181, (z + 395) / 230), 0, 1)
    x += np.clip((52 - z) / 182, 0, 1) * 22

    def knee(x, y):
        return -128 + np.clip((-y - 69) * 0.71, 0, 40)

    shin, thigh = cut(donor, 2, 0, distance=lambda x, y, z: z - knee(x, y), curve=knee)
    foot, shin = cut(clean(shin), 2, -395)
    foot = clean(foot)
    x, y, z = foot[0].T
    z[:] = np.maximum(z, z.min() + 0.9)
    pair("Thigh", clean(thigh), "Pelvis", (55, 44, 55))
    pair("Shin", clean(shin), "Thigh", (128, -56, -154))
    pair("Foot", foot, "Shin", (135, 12, -395))
    return {
        side: {
            "upper": [i * 133, 62, -42],
            "lower": [i * 133, 77, -310],
            "radius": 11.5,
        }
        for side, i in [(".L", 1), (".R", -1)]
    }


def face_cut(mesh, profile):
    # Cycle XYZ for a gridded cap normal to the front. Restore Blender axes.
    local = (mesh[0][:, [2, 0, 1]], *mesh[1:])
    return tuple(
        (part[0][:, [1, 2, 0]], *part[1:])
        for part in cut(
            local, 2, 0, distance=lambda z, x, y: y - profile(z, x), curve=profile
        )
    )


def arms(arm):
    arm[0][:, 0] += 24
    fist, shoulder = cut(
        clean(arm),
        2,
        0,
        distance=lambda x, y, z: z - 168 - np.clip((14 - y) * 0.5, 0, 44),
    )
    pair("Shoulder", clean(shoulder), "Chassis", (160, 67, 305))
    tubes, fist = face_cut(
        clean(fist), lambda z, x: -141 - np.clip((286 - x) * 4.5, 0, 100)
    )
    low, high = cut(clean(tubes), 2, 108)
    pair("Pod", clean(fist), "Shoulder", (276, 73, 168))
    for k, t, z, direction in [
        ("MuzzleHigh", high, 134, 1),
        ("MuzzleLow", low, 82, -1),
    ]:
        t[0][:, 1] += 1.2
        t[0][:, 2] += direction * np.clip((9 - np.abs(t[0][:, 2] - 108)) / 9, 0, 1)
        pair(k, clean(t), "Pod", (308.5, -141, z))


def torso(top):
    top, head = cut(
        top,
        2,
        0,
        distance=lambda x, y, z: (
            z
            - 368
            - np.clip((abs(x) - 96) * 5, 0, 160)
            - np.clip((y - 106) * 4, 0, 150)
        ),
    )
    head[0][:, 2] -= 1.3
    save("Roof", clean(head), "Chassis", (0, 16, 368))
    top, grille = face_cut(
        clean(top),
        lambda z, x: (
            152.35
            + np.clip((abs(x) - 88) * 1.17, 0, 100)
            + np.clip((201 - z) * 0.7, 0, 100)
        ),
    )
    grille[0][:, 1] -= 1.2
    save("Engine", clean(grille), "Chassis", (0, 152, 305))
    panel, hull = face_cut(
        clean(top),
        lambda z, x: (
            -13 - np.clip((62 - abs(x)) * 4.5, 0, 180) - np.clip((z - 337) * 3, 0, 130)
        ),
    )
    pod = next(c for c in components(panel) if c[0][:, 0].mean() > 0)
    tip, pod = face_cut(
        pod,
        lambda z, x: (
            -38.2
            - np.clip((z - 210.5) * 1.6, 0, 120)
            - np.clip((79.2 - x) * 1.5, 0, 65)
        ),
    )
    pod[0][:, 1] += 1.25
    tip[0][:, 1] += 2.5
    pair("ChestPod", clean(pod), "Chassis", (95, -13, 264))
    pair("MuzzleChest", clean(tip), "ChestPod", (97, -37, 193))
    save("Chassis", clean(hull), "Pelvis", (0, 44, 124))


def main():
    shell, *loose = components(surface(RAW, HASH))
    assert len(shell[1]) == 1983962 and [len(c[1]) for c in loose] == [248]

    def edge(y, z):
        return (
            132
            + np.clip((z - 179) * 0.18, 0, 22)
            - np.clip((-y - 26) * 0.2, 0, 6)
            + np.clip((87 - z) * 0.32, 0, 9)
            + np.clip((42 - z) * 3, 0, 220)
        )

    shell, arm = cut(shell, 0, 0, distance=lambda x, y, z: x - edge(y, z))
    _, shell = cut(shell, 0, 0, distance=lambda x, y, z: x + edge(y, z))
    arms(arm)
    bottom, top = cut(clean(shell), 2, 124)
    pins = legs(bottom)
    torso(top)
    sockets = {}
    out = BASE / "Mechanical"
    out.mkdir(exist_ok=True)
    ordered = {k: pivots[k] for k in ["Pelvis", "Chassis", "Roof", "Engine"]}
    for side in [".L", ".R"]:
        for name in [
            "ChestPod",
            "Shoulder",
            "Pod",
            "MuzzleHigh",
            "MuzzleLow",
            "MuzzleChest",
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
