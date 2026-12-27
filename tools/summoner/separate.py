"""Summoner 静态母版拆件，所有尺寸以 Blender 坐标乘 1000 表示。"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from hi3d.shells import components, cut, save_shell
from hi3d.surface import surface
from ports import BANK, machine

BASE = ROOT / "art/Summoner"
CACHE = ROOT / "tmp/summoner-mechanical"
CACHE.mkdir(exist_ok=True, parents=True)
RAW = BASE / "Hi3D/Summoner-Hi3D.glb"
HASH = "6a07d4ec37642d2997ca87e195b2ed1552e64d97856feef3701f33547f41bf3b"

LIFT = 18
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
        return 331 + np.clip((3 - x) * 2.3, 0, 76)

    shell, drum = cut(
        shell, 2, 0, distance=lambda x, y, z: z - saddle(x, y), curve=saddle
    )
    drum = machine(clean(drum))
    drum[0][:, 2] += 12
    save("Tower", drum, "Chassis", (82, 65, 338))
    for i, (x, z) in enumerate(BANK, 1):
        sockets[f"Bank{i:02}"] = {
            "parent": "Tower",
            "origin": [x * 0.001, (z + 12 + LIFT) * 0.001, 0.1022],
            "axis": [0, 0, 1],
        }
    return clean(shell)


def arms(shell):
    for side, i in [(".L", 1), (".R", -1)]:

        def seam(x, y, z, i=i):
            return x - i * (182.5 + np.clip((28 - z) * 2.8, 0, 204))

        low, high = cut(shell, 0, 0, distance=seam)
        shell, arm = (low, high) if i == 1 else (high, low)
        arm = clean(arm)
        pod, shoulder = cut(arm, 2, 165.5)

        def shifted(key, mesh, parent, pivot, i=i, side=side):
            mesh = clean(mesh)
            mesh[0][:, 0] += i * 8
            save(key + side, mesh, parent, (i * (pivot[0] + 8), *pivot[1:]))

        shifted("Shoulder", shoulder, "Chassis", (178, 65, 253))
        if side == ".L":
            tip, pod = cut(clean(pod), 1, -169.5)
            tip[0][:, 1] += 1.25
            shifted("MuzzleHigh", tip, "Pod.L", (252, -169.5, 110))
        else:
            for label, x, z, r in [
                ("High", 296.3, 115.5, 20.9),
                ("Low", 293, 74.8, 10.3),
            ]:

                def barrel(xp, yp, zp, x=x, z=z, r=r):
                    return yp + 191 + np.clip((np.hypot(xp + x, zp - z) - r) * 4, 0, 55)

                tip, pod = cut(clean(pod), 1, 0, distance=barrel)
                tip[0][:, 1] += 1.25
                shifted(
                    "Muzzle" + label,
                    tip,
                    "Pod.R",
                    (
                        x if label == "High" else 292,
                        -191,
                        z if label == "High" else 74.4,
                    ),
                )
        shifted("Pod", pod, "Shoulder" + side, (226, 62, 165.5))
        shell = clean(shell)
    return shell


def chest(top, sockets):
    top, roof = cut(
        top, 2, 0, distance=lambda x, y, z: z - 309 - np.clip((x + 37) * 2, 0, 65)
    )
    roof[0][:, 2] -= 1.1
    save("Roof", clean(roof), "Chassis", (-110, 5, 309))

    def nozzle(x, y, z):
        return y - 155 - np.clip((np.hypot(abs(x) - 99, z - 115) - 28) * 3.2, 0, 145)

    top, exhausts = cut(clean(top), 1, 0, distance=nozzle)
    for jet in list(components(exhausts))[:2]:
        sign = 1 if jet[0][:, 0].mean() > 0 else -1
        side = ".L" if sign > 0 else ".R"
        jet[0][:, 1] -= 1.25
        save("Jet" + side, jet, "Chassis", (sign * 99, 155, 115))
        sockets["Thruster" + side] = {
            "parent": "Jet" + side,
            "origin": [sign * 0.104, (95 + LIFT) * 0.001, -0.175],
            "axis": [0, -0.8, -0.6],
        }
    core, engine = cut(
        clean(top),
        1,
        0,
        distance=lambda x, y, z: y - 160 - np.clip((175 - z) * 1.6, 0, 90),
    )
    engine[0][:, 1] -= 1.4
    save("Engine", clean(engine), "Chassis", (0, 160, 230))
    save("Chassis", clean(core), "Pelvis", (0, 36, 87))


def legs(bottom):
    def seam(z):
        return 76 - np.clip((-z + 6) * 0.58, 0, 67) + np.clip((z - 32) * 5, 0, 84)

    pel, donor = cut(bottom, 0, 0, distance=lambda x, y, z: x - seam(z))
    _, pel = cut(pel, 0, 0, distance=lambda x, y, z: x + seam(z))
    save("Pelvis", clean(pel), None, (0, 35, 17))

    def pad(x, y):
        return -169 + np.clip((-y - 46) * 0.82, 0, 33)

    shin, thigh = cut(
        clean(donor, 2600), 2, 0, distance=lambda x, y, z: z - pad(x, y), curve=pad
    )
    foot, shin = cut(clean(shin), 2, -407)
    foot = clean(foot)
    x, y, z = foot[0].T
    floor = z.min()
    for d in (-y, y - 15, x - 139, 145 - x):
        dz = z[d > 78].min() - floor
        z -= dz * np.clip((d - 28) / 50, 0, 1) * np.clip((-z - 460) / 29, 0, 1)
    z[:] = np.maximum(z, floor)
    pair("Thigh", clean(thigh), "Pelvis", (105, 40, 7))
    pair("Shin", clean(shin), "Thigh", (140, -45, -180))
    pair("Foot", foot, "Shin", (144, 36, -407))
    return {
        s: {"upper": [i * 226, 48, -91], "lower": [i * 258, 68, -316], "radius": 10.8}
        for s, i in [(".L", 1), (".R", -1)]
    }


def main():
    shell, *loose = components(surface(RAW, HASH))
    assert len(shell[1]) == 1975150 and not loose
    sockets = {}
    shell = tower(shell, sockets)
    shell = arms(shell)
    bottom, top = cut(shell, 2, 87)
    chest(top, sockets)
    pins = legs(bottom)
    assert len(sockets) == 11
    out = BASE / "Mechanical"
    out.mkdir(exist_ok=True)
    ordered = {k: pivots[k] for k in ["Pelvis", "Chassis", "Roof", "Engine", "Tower"]}
    for side in [".L", ".R"]:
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
            if name == "MuzzleLow" and side == ".L":
                continue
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
