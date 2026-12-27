"""Atlas 静态母版拆件，所有尺寸以 Blender 坐标乘 1000 表示。"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from hi3d.shells import components, cut, save_shell
from hi3d.surface import surface

BASE = ROOT / "art/Atlas"
CACHE = ROOT / "tmp/atlas-mechanical"
CACHE.mkdir(exist_ok=True, parents=True)
RAW = BASE / "Hi3D/Atlas-Hi3D.glb"
HASH = "672181bb5c92bfa6f0176c6b0912741b6be13141370603d406525c17f1f8b371"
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
        return 55 - np.clip((z - 89) * 0.32, 0, 23) - np.clip((14 - z) * 0.66, 0, 53)

    pel, donor = cut(bottom, 0, 0, distance=lambda x, y, z: x - inner(z))
    _, pel = cut(pel, 0, 0, distance=lambda x, y, z: x + inner(z))
    save("Pelvis", clean(pel), None, (0, 43, 75))
    donor = clean(donor)
    # Put the gold knee ahead of the hip and ankle for a load-bearing stance.
    x, y, z = donor[0].T
    y -= 44 * np.clip(np.minimum((68 - z) / 172, (z + 386) / 245), 0, 1)
    x += np.clip((60 - z) / 163, 0, 1) * 15

    def knee(x, y):
        return -98 + np.clip((-y - 67) * 0.69, 0, 51)

    shin, thigh = cut(donor, 2, 0, distance=lambda x, y, z: z - knee(x, y), curve=knee)
    foot, shin = cut(clean(shin), 2, -382)
    foot = clean(foot)
    x, y, z = foot[0].T
    z[:] = np.maximum(z, z.min() + 0.9)
    pair("Thigh", clean(thigh), "Pelvis", (65, 42, 74))
    pair("Shin", clean(shin), "Thigh", (155, -33, -126))
    pair("Foot", foot, "Shin", (170, 22, -382))
    return {
        side: {
            "upper": [i * 155, 74, -15],
            "lower": [i * 155, 103, -258],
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
    arm[0][:, 0] += 34
    fist, shoulder = cut(clean(arm), 2, 211)
    pair("Shoulder", clean(shoulder), "Chassis", (198, 80, 347))
    tubes, fist = face_cut(
        clean(fist), lambda z, x: -119 - np.clip((330 - x) * 4.5, 0, 100)
    )
    low, high = cut(clean(tubes), 2, 124.5)
    pair("Pod", clean(fist), "Shoulder", (298, 47, 211))
    for k, t, z, direction in [
        ("MuzzleHigh", high, 154, 1),
        ("MuzzleLow", low, 98.5, -1),
    ]:
        t[0][:, 1] += 1.2
        t[0][:, 2] += direction * np.clip((9 - np.abs(t[0][:, 2] - 124.5)) / 9, 0, 1)
        pair(k, clean(t), "Pod", (349.5, -119, z))


def torso(top):
    top, head = cut(
        top,
        2,
        0,
        distance=lambda x, y, z: (
            z
            - 359
            - np.clip((abs(x) - 78) * 5, 0, 160)
            - np.clip((y - 100) * 4, 0, 150)
        ),
    )
    head[0][:, 2] -= 1.3
    save("Roof", clean(head), "Chassis", (0, 16, 359))
    top, grille = cut(
        clean(top),
        1,
        0,
        distance=lambda x, y, z: (
            y
            - 145
            - np.clip((abs(x) - 130) * 4, 0, 100)
            - np.clip((229 - z) * 2, 0, 100)
        ),
    )
    grille[0][:, 1] -= 1.2
    save("Engine", clean(grille), "Chassis", (0, 145, 305))
    panel, hull = face_cut(
        clean(top), lambda z, x: -39 - np.clip((64 - abs(x)) * 2.5, 0, 180)
    )
    pod = next(c for c in components(panel) if c[0][:, 0].mean() > 0)
    tip, pod = face_cut(
        pod,
        lambda z, x: (
            -76 - np.clip((z - 256) * 2.8, 0, 120) - np.clip((82 - x) * 2, 0, 65)
        ),
    )
    pod[0][:, 1] += 1.25
    tip[0][:, 1] += 2.5
    pair("ChestPod", clean(pod), "Chassis", (108, -39, 265))
    pair("MuzzleChest", clean(tip), "ChestPod", (109, -75, 236))
    save("Chassis", clean(hull), "Pelvis", (0, 43, 153))


def main():
    shell, *loose = components(surface(RAW, HASH))
    assert len(shell[1]) == 1980814 and not loose

    def edge(y, z):
        return (
            167
            - np.clip((-y - 26) * 0.3, 0, 11)
            + np.clip((z - 171) * 0.29, 0, 21)
            + np.clip((118 - z) * 0.23, 0, 12)
            + np.clip((42 - z) * 3, 0, 220)
        )

    shell, arm = cut(shell, 0, 0, distance=lambda x, y, z: x - edge(y, z))
    _, shell = cut(shell, 0, 0, distance=lambda x, y, z: x + edge(y, z))
    arms(arm)
    bottom, top = cut(clean(shell), 2, 153)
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
