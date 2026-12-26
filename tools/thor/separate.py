"""Thor 静态母版拆件，所有尺寸以 Blender 坐标乘 1000 表示。"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from hi3d.shells import components, cut, save_shell
from hi3d.surface import surface

BASE = ROOT / "art/Thor"
CACHE = ROOT / "tmp/thor-mechanical"
CACHE.mkdir(exist_ok=True, parents=True)
RAW = BASE / "Hi3D/Thor-Hi3D.glb"
HASH = "506cb629bb1fc7eab5743e23d96c713a9e85b6aa9001af12b52f2f9337b068a7"
LIFT = 22
pivots = {}


def save(key, s, parent, xyz):
    if key.split(".")[0] in {
        "Chassis",
        "Engine",
        "Jet",
        "Tower",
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


def tower(shell, sockets):
    def saddle(x, y):
        return 346 + np.clip((65 - x) * 1.3, 0, 90)

    shell, drum = cut(
        shell, 2, 0, distance=lambda x, y, z: z - saddle(x, y), curve=saddle
    )
    drum = clean(drum)
    drum[0][:, 2] += 14
    save("Tower", drum, "Chassis", (164, 26, 353))
    for i, (x, z) in enumerate(
        [
            (176.9, 456.9),
            (148.5, 440.3),
            (203.1, 439.1),
            (175.1, 421.9),
            (147.6, 407.3),
            (201.8, 406.3),
            (174.3, 388.3),
        ],
        1,
    ):
        sockets[f"Bank{i:02d}"] = {
            "parent": "Tower",
            "origin": [x * 0.001, (z + 14 + LIFT) * 0.001, 0.193],
            "axis": [0, 0, 1],
        }
    return clean(shell)


def arms(shell):
    # Follow the shoulder collar and ease away from the upper thigh.
    for side, i in [(".L", 1), (".R", -1)]:

        def plane(x, y, z, i=i):
            return x - i * (202 + np.clip((14 - z) * 3, 0, 181))

        low, high = cut(shell, 0, 0, distance=plane)
        shell, arm = (low, high) if i == 1 else (high, low)
        arm = clean(arm)

        def elbow(x, y):
            return 135 + np.clip((5 - y) * 1.15, -2, 22)

        pod, shoulder = cut(
            arm, 2, 0, distance=lambda x, y, z: z - elbow(x, y), curve=elbow
        )

        def shifted(key, s, parent, xyz, i=i, side=side):
            s = clean(s)
            s[0][:, 0] += i * 7
            save(key + side, s, parent, (i * (xyz[0] + 7), *xyz[1:]))

        shifted("Shoulder", shoulder, "Chassis", (199, 33, 263))
        for label, x, z, r in [("High", 264, 90.7, 22.7), ("Low", 263, 41.4, 15.4)]:

            def barrel(xp, yp, zp, i=i, x=x, z=z, r=r):
                return (
                    yp
                    + 191.8
                    + np.clip((np.hypot(i * xp - x, zp - z) - r) * 3.9, 0, 60)
                )

            tip, pod = cut(clean(pod), 1, 0, distance=barrel)
            tip[0][:, 1] += 1.15
            shifted("Muzzle" + label, tip, "Pod" + side, (x, -191.8, z))
        shifted("Pod", pod, "Shoulder" + side, (275, 34, 135))
        shell = clean(shell)
    return shell


def chest(top, sockets):
    top, roof = cut(
        top, 2, 0, distance=lambda x, y, z: z - 343.5 - np.clip((x + 31) * 1.8, 0, 81)
    )
    roof[0][:, 2] -= 1.3
    save("Roof", clean(roof), "Chassis", (-95, 0, 344))

    def nozzle(x, y, z):
        return y - 137 - np.clip((np.hypot(abs(x) - 75, z - 118) - 30) * 2.5, 0, 120)

    top, exhausts = cut(clean(top), 1, 0, distance=nozzle)
    for jet in list(components(exhausts))[:2]:
        sign = 1 if jet[0][:, 0].mean() > 0 else -1
        side = ".L" if sign > 0 else ".R"
        jet[0][:, 1] -= 1.2
        save("Jet" + side, jet, "Chassis", (sign * 75, 137, 118))
        sockets["Thruster" + side] = {
            "parent": "Jet" + side,
            "origin": [sign * 0.075, (103 + LIFT) * 0.001, -0.18],
            "axis": [0, -0.96, -0.28],
        }
    core, engine = cut(
        clean(top),
        1,
        0,
        distance=lambda x, y, z: y - 179 - np.clip((197 - z) * 1.23, 0, 68),
    )
    engine[0][:, 1] -= 1.4
    save("Engine", clean(engine), "Chassis", (0, 179, 243))
    save("Chassis", clean(core), "Pelvis", (0, 20, 94))


def legs(bottom):
    def seam(z):
        return 86 - np.clip((-z + 7) * 0.69, 0, 72) + np.clip((z - 30) * 1.94, 0, 66)

    pel, donor = cut(bottom, 0, 0, distance=lambda x, y, z: x - seam(z))
    _, pel = cut(pel, 0, 0, distance=lambda x, y, z: x + seam(z))
    save("Pelvis", clean(pel), None, (0, 21, 20))

    def pad(x, y):
        return -154 + np.clip((-y - 27) * 0.77, 0, 39)

    shin, thigh = cut(
        clean(donor), 2, 0, distance=lambda x, y, z: z - pad(x, y), curve=pad
    )
    foot, shin = cut(clean(shin), 2, -397)
    foot = clean(foot)
    floor = foot[0][:, 2].min()
    x, y, z = foot[0].T
    for d in (y - 21, -y - 20, x - 158, 182 - x):
        dz = z[d > 80].min() - floor
        z -= dz * np.clip((d - 32) / 48, 0, 1) * np.clip((-z - 450) / 32, 0, 1)
    z[:] = np.maximum(z, floor)
    pair("Thigh", clean(thigh), "Pelvis", (122, 22, 7))
    pair("Shin", clean(shin), "Thigh", (160, -46, -180))
    pair("Foot", foot, "Shin", (170, 37, -397))
    return {
        side: {
            "upper": [i * 228, 55, -75],
            "lower": [i * 268, 65, -315],
            "radius": 10.8,
        }
        for side, i in [(".L", 1), (".R", -1)]
    }


def main():
    shell, *loose = components(surface(RAW, HASH))
    assert len(shell[1]) == 1974068 and [len(c[1]) for c in loose] == [130, 68, 46, 2]
    sockets = {}
    shell = tower(shell, sockets)
    shell = arms(shell)
    bottom, top = cut(shell, 2, 94)
    chest(top, sockets)
    pins = legs(bottom)
    assert len(sockets) == 9
    out = BASE / "Mechanical"
    out.mkdir(exist_ok=True)
    ordered = {k: pivots[k] for k in ["Pelvis", "Chassis", "Roof", "Engine", "Tower"]}
    for s in [".L", ".R"]:
        for name in [
            "Shoulder",
            "Pod",
            "MuzzleHigh",
            "MuzzleLow",
            "Jet",
            "Thigh",
            "Shin",
            "Foot",
        ]:
            ordered[name + s] = pivots[name + s]
    assert ordered == pivots
    for path, data in [
        (out / "sockets.json", sockets),
        (CACHE / "pins.json", pins),
        (CACHE / "pivots.json", ordered),
    ]:
        path.write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    main()
