"""Belial 静态母版拆件，所有尺寸以 Blender 坐标乘 1000 表示。"""

import json
import sys
from pathlib import Path

import numpy as np
from sleeve import faceplate, sliding_pair

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from hi3d.shells import components, cut, save_shell
from hi3d.surface import surface

BASE = ROOT / "art/Belial"
CACHE = ROOT / "tmp/belial-mechanical"
CACHE.mkdir(exist_ok=True, parents=True)
RAW = BASE / "Hi3D/Belial-Hi3D.glb"
HASH = "d1364b250b1b179e80c33aa81307f101efed8faabb673ac4436fcc808dd19faf"
pivots = {}


def save(key, s, parent, xyz):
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


def legs(bottom):
    # Mirror the complete left chain and discard the duplicate right joint.
    pel, donor = cut(bottom, 0, 134)
    _, pel = cut(pel, 0, -134)
    save("Pelvis", pel, None, (0, 25, 22))

    def knee(x, y):
        return -66 - 29 * np.exp(-(((y - 194) / 53) ** 2))

    def ankle(x, y):
        return -362 + 30 * np.exp(-(((y + 34) / 51) ** 2))

    shin, thigh = cut(donor, 2, 0, distance=lambda x, y, z: z - knee(x, y), curve=knee)
    foot, shin = cut(shin, 2, 0, distance=lambda x, y, z: z - ankle(x, y), curve=ankle)
    # The original has a spurious middle front claw. Keep the two lateral
    # toes and straighten the fourth, aft-facing foot pad under the ankle.
    _, foot = cut(
        foot,
        1,
        0,
        distance=lambda x, y, z: y + 127 + np.clip((abs(x - 333) - 38) * 4, 0, 216),
    )
    x, y, z = foot[0].T
    y += np.clip((x - 388) * 0.82, 0, 85) * np.clip((y + 54) / 42, 0, 1)
    x -= np.clip((y - 28) * 0.97, 0, 133)
    x[:] = 337 + (x - 337) * 0.75
    y[:] = -35 + np.where(y < -35, (y + 35) * 1.31, (y + 35) * 0.81)
    # Level all three original pads without flattening their tread or the instep.
    pads = [(x < 297) & (y < -155), (x > 377) & (y < -155), y > 47]
    floor = z.min()
    sole = np.clip((-z - 433) / 37, 0, 1)

    def ramp(coord, lo, hi):
        t = np.clip((coord - lo) / (hi - lo), 0, 1)
        return t * t * (3 - 2 * t)

    lift = np.array([z[region].min() - floor for region in pads])
    z -= sole * (
        lift[1] * ramp(x, 304, 371) * ramp(-y, 85, 152) + lift[2] * ramp(y, 1, 44)
    )
    assert max(abs(z[region].min() - floor) for region in pads) < 1e-5
    assert z.min() > floor - 1e-5
    # Open two channels for the separate piston rods on the inner knee and ankle.
    _, shin = cut(
        shin,
        1,
        0,
        distance=lambda x, y, z: y - 222 - 0.85 * z + np.clip((-z - 150) * 1.6, 0, 260),
    )
    _, shin = cut(
        shin,
        1,
        0,
        distance=lambda x, y, z: y - 195 - 0.72 * z + np.clip((z + 256) * 1.6, 0, 260),
    )
    pair("Thigh", thigh, "Pelvis", (169, 25, 22))
    shin, *chips = components(shin)
    assert sum(len(c[1]) for c in chips) < 600
    pair("Shin", shin, "Thigh", (288, 190, -64))
    pair("Foot", foot, "Shin", (337, -35, -363))
    return {
        side: {
            "upper": [i * 277, 134, -72],
            "lower": [i * 319, 41, -181],
            "radius": 11.5,
            "ankle": {
                "upper": [i * 330, 14, -231],
                "lower": [i * 347, -92, -354],
                "radius": 9.8,
            },
        }
        for side, i in [(".L", 1), (".R", -1)]
    }


def arms(arm):
    link, gun = cut(arm, 0, 359)
    muzzle, pod = cut(gun, 1, -135, cap=8)
    muzzle, pod = sliding_pair(muzzle, pod, [426, 249], radius=12, travel=13)
    pair("Shoulder", link, "Chassis", (310, 56, 253))
    pair("Pod", pod, "Shoulder", (359, 56, 253))
    pair("Muzzle", muzzle, "Pod", (426, -152, 249))


def main():
    raw = surface(RAW, HASH)
    assert len(raw[1]) == 1981034
    bottom, top = cut(raw, 2, 93)
    pins = legs(bottom)
    top, arm = cut(top, 0, 310)
    _, top = cut(top, 0, -310)
    arms(arm)

    def roofline(x, y):
        return (
            360 + np.clip((abs(x) - 42) * 2.65, 0, 152) + np.clip((y + 76) * 2, 0, 155)
        )

    core, roof = cut(
        top, 2, 0, distance=lambda x, y, z: z - roofline(x, y), curve=roofline
    )
    _, roof = cut(roof, 1, -86, cap=8)
    roof, bank = faceplate(roof)
    # The central exhaust hangs off the underside of the aft engine cowling.
    core, engine = cut(
        core,
        1,
        0,
        distance=lambda x, y, z: (
            y
            - 229
            + np.clip((233 - z) * 0.69, 0, 73)
            - np.clip((abs(x) - 44) * 1.8, 0, 95)
        ),
    )
    jet, engine = cut(engine, 2, 132)
    jet, *slivers = components(jet)
    assert sum(len(c[1]) for c in slivers) < 500
    core, *chips = components(core)
    assert sum(len(c[1]) for c in chips) < 1300
    save("Chassis", core, "Pelvis", (0, 25, 93))
    save("Roof", roof, "Chassis", (0, -90, 417))
    save("Engine", engine, "Chassis", (0, 236, 262))
    save("Jet", jet, "Engine", (0, 201, 132))
    sockets = {
        "Thruster": {"parent": "Jet", "origin": [0, 0.098, -0.201], "axis": [0, -1, 0]}
    }
    for n, (x, z) in enumerate(bank, 1):
        sockets[f"Bank{n}"] = {
            "parent": "Roof",
            "origin": [x * 0.001, z * 0.001, 0.128],
            "axis": [0, 0, 1],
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
