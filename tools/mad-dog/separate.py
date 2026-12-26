"""Mad Dog 静态母版拆件，所有尺寸以 Blender 坐标乘 1000 表示。"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from hi3d.shells import components, cut, save_shell
from hi3d.surface import surface

BASE = ROOT / "art/Mad Dog"
CACHE = ROOT / "tmp/mad-dog-mechanical"
CACHE.mkdir(exist_ok=True, parents=True)
RAW = BASE / "Hi3D/Mad Dog-Hi3D.glb"
HASH = "8f59e7ade53c3917afe19c736e6f154df5e39bb1fcd276ceea92b2296fcbfb82"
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
        "Muzzle",
    }:
        s = (s[0].copy(), *s[1:])
        s[0][:, 2] += 28
        xyz = (xyz[0], xyz[1], xyz[2] + (14 if key == "Chassis" else 28))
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
    def edge(z):
        return 120 - np.clip(-z - 65, 0, 115)

    pel, donor = cut(bottom, 0, 0, distance=lambda x, y, z: x - edge(z))
    _, pel = cut(pel, 0, 0, distance=lambda x, y, z: x + edge(z))
    save("Pelvis", clean(pel), None, (0, 57, 82))
    shin, thigh = cut(donor, 2, -98)
    foot, shin = cut(shin, 2, -395)
    x, y, z = foot[0].T
    floor = z.min()
    for dist, start, end in [
        (x - 160, 86, 122),
        (160 - x, 86, 122),
        (y - 10, 99, 143),
        (10 - y, 99, 143),
    ]:
        dz = z[dist > end].min() - floor
        z -= (
            dz
            * np.clip((dist - start) / (end - start), 0, 1)
            * np.clip((-z - 447) / 32, 0, 1)
        )
    z[:] = np.maximum(floor, z)
    assert z.min() >= floor - 0.01
    pair("Thigh", clean(thigh), "Pelvis", (132, 57, 82))
    pair("Shin", clean(shin), "Thigh", (161, 185, -98))
    pair("Foot", clean(foot), "Shin", (159, 10, -395))
    return {
        side: {
            "upper": [sg * 166, 96, -37],
            "lower": [sg * 166, 39, -166],
            "radius": 9.4,
        }
        for side, sg in [(".L", 1), (".R", -1)]
    }


def arms(arm):
    # Leave lateral clearance for the pod under the swept triangular brace.
    arm[0][:, 0] += 7
    pod, link = cut(arm, 1, 187)
    tip, pod = cut(pod, 1, 42)
    pair("Shoulder", clean(link), "Chassis", (254, 261, 250))
    pair("Pod", clean(pod), "Shoulder", (280, 187, 252))
    pair("Muzzle", clean(tip), "Pod", (279.5, 42, 252.75))


def main():
    raw = surface(RAW, HASH)
    assert len(raw[1]) == 1977304
    shell, loose_l, loose_r = components(raw)
    # The two short tubes floating ahead of the two actual cannons share
    # neither a centerline nor a joint with them. Do not merge their UVs.
    assert [len(c[1]) for c in (loose_l, loose_r)] == [43646, 42626]
    bottom, top = cut(shell, 2, 148.6)
    pins = legs(bottom)

    def profile(x, y):
        return 296 + np.clip((191 - abs(x)) * 6, 0, 220)

    top, racks = cut(
        top, 2, 0, distance=lambda x, y, z: z - profile(x, y), curve=profile
    )
    left, right, *bits = components(racks)
    assert not bits and (len(left[1]), len(right[1])) == (158798, 130816)
    rack = left if left[0][:, 0].mean() > 0 else right
    # Cut underneath the domed shoulder joint. A rear gap just clears the
    # pivot. Relief increases towards the moving forward edge of the pod.
    x, y, z = rack[0].T
    relief = 7.3 + np.clip((196 - y) * 0.15, 0, 16)
    z += np.clip((x - 230) / 21, 0, 1) * relief * np.clip((408 - z) / 63, 0, 1) - 1.6
    x[:] = 215 + (x - 215) * 0.962
    pair("Rack", rack, "Chassis", (215, 212, 296))
    top, arm = cut(top, 0, 250.5)
    _, top = cut(top, 0, -250.5)
    arms(arm)
    core, roof = cut(top, 2, 407)
    core, engine = cut(core, 1, 268)
    aux, core = cut(
        core,
        1,
        0,
        distance=lambda x, y, z: (
            y + 302 + np.clip((np.hypot(x, z - 245) - 22) * 2.2, 0, 39)
        ),
    )
    roof[0][:, 0] *= 0.967
    roof[0][:, 2] -= 1.8
    engine[0][:, 0] *= 0.95
    engine[0][:, 1] -= 1.8
    engine[0][:, 2] -= 5.0
    aux[0][:, 1] += 1.2
    save("Chassis", clean(core), "Pelvis", (0, 40, 148.6))
    save("Roof", clean(roof), "Chassis", (0, 88, 407))
    save("Engine", clean(engine), "Chassis", (0, 268, 292))
    save("RingAux", clean(aux), "Chassis", (0, -302, 245))
    # Guidance only. These four painted caps do not identify firing order.
    sockets = {
        f"Cap{side}{row}": {
            "parent": "Chassis",
            "origin": [0.015 * sg, (z + 28) * 0.001, dep * 0.001],
            "axis": [0, 0, 1],
        }
        for side, sg in [("L", 1), ("R", -1)]
        for row, z, dep in [(1, 356, 233), (2, 320, 257)]
    }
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
