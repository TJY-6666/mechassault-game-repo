"""Uziel 静态母版拆件，所有尺寸以 Blender 坐标乘 1000 表示。"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from hi3d.shells import compact, components, cut, save_shell
from hi3d.surface import surface

BASE = ROOT / "art/Uziel"
CACHE = ROOT / "tmp/uziel-mechanical"
CACHE.mkdir(exist_ok=True, parents=True)
RAW = BASE / "Hi3D/Uziel-Hi3D.glb"
HASH = "f369c60940ad64c7dae13e3601858fcc4334597655494b77d17dc548f2115dc8"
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


def symmetric(s, sign):
    h = cut(s, 0, -3.45, cap=9)[(1 + sign) // 2]
    p, f, u, m = h
    seam = np.unique(f[m == 9])
    p[:, 0] -= p[seam[0], 0]
    p[seam, 0] = 0
    v = np.arange(len(p), dtype=np.int32) + len(p)
    v[seam] = seam
    q, rev, rev_uv, _ = mirror(h)
    keep = m != 9
    return compact(
        np.vstack([p, q]),
        np.vstack([f[keep], v[rev[keep]]]),
        np.concatenate([u[keep], rev_uv[keep]]),
        np.tile(m[keep], 2),
    )


def roofline(x, y):
    return (
        314
        + np.clip((y + 211) * 0.42, -10, 35)
        + np.clip((abs(x) - 58) * 2.3, 0, 132)
        + np.clip((y + 168) * 3.0, 0, 130)
    )


def pair(label, shell, parent, center):
    for side, sign in [(".L", 1), (".R", -1)]:
        owner = parent if parent in ("Chassis", "Pelvis") else parent + side
        save(
            label + side,
            shell if sign == 1 else mirror(shell),
            owner,
            (sign * center[0], *center[1:]),
        )


def turn_leg(shell):
    shell = mirror(shell, 1)
    shell[0][:, 1] -= 90
    shell[0][:, 0] += 3.45
    return shell


def legs(bottom):
    # The source combined a forward-bending left leg and a stretched right leg.
    # Keep the complete left linkage and the three-claw sole of the right foot.
    rest, donor = cut(bottom, 0, 126.6)
    right, rest = cut(rest, 0, -155.5)
    pel = symmetric(rest, 1)
    pel = mirror(pel, 1)
    pel[0][:, 1] -= 90
    save("Pelvis", pel, None, (0, -45, 18))

    def knee(x, y):
        return -77 - 44 * np.exp(-(((y + 214) / 51) ** 2))

    shin, thigh = cut(donor, 2, 0, distance=lambda x, y, z: z - knee(x, y), curve=knee)

    def ankle(x, y):
        return -340 + 46 * np.exp(-(((y - 10) / 52) ** 2))

    _, shin = cut(shin, 2, 0, distance=lambda x, y, z: z - ankle(x, y), curve=ankle)
    shin, chip = components(shin)
    assert len(chip[1]) == 162
    # Clear both fused piston channels. Each will receive its own moving pair.
    shin, _ = cut(
        shin,
        1,
        0,
        distance=lambda x, y, z: (
            y + 253 + 0.779 * z - np.clip((-z - 158) * 1.55, 0, 200)
        ),
    )
    shin, _ = cut(
        shin,
        1,
        0,
        distance=lambda x, y, z: y + 249 + 0.81 * z - np.clip((z + 260) * 1.4, 0, 320),
    )
    pair("Thigh", turn_leg(thigh), "Pelvis", (161, -45, 18))
    pair("Shin", turn_leg(shin), "Thigh", (262, 115, -84))
    foot, _ = cut(next(components(right)), 2, -314.2)
    p = foot[0]
    x, y, z = p.T.copy()
    # The three toe cluster was turned sideways. Centre the heel below the ankle.
    p[:, 0] = 363 - (y - 276)
    p[:, 1] = -100 + (x + 365) * 1.12
    p[:, 2] = z + np.clip((z + 398) * 0.12, 0, 10)
    # The larger plate on Prima p.55 resolves two forward claws and a rear heel.
    # Reflect in the ankle plane and preserve winding, UVs and the contact patch.
    foot = mirror(foot, 1)
    q = foot[0]
    q[:, 0] = 363 + (q[:, 0] - 363) * 0.79
    fore = q[:, 1] - 90
    q[:, 1] = -90 + np.where(fore < 0, fore * 1.44, fore * 0.82)
    pair("Foot", foot, "Shin", (363, -90, -327))
    return {
        side: {
            "upper": [i * 267, 71, -86],
            "lower": [i * 312, -26, -186],
            "radius": 11.8,
            "ankle": {
                "upper": [i * 325, -63, -232],
                "lower": [i * 371, -135, -309],
                "radius": 9.6,
            },
        }
        for side, i in [(".L", 1), (".R", -1)]
    }


def arms(arm):
    link, gun = cut(arm, 0, 358)
    # Discard the extra fore-aft bellows and keep the stepped, textured PPC.
    _, gun = cut(gun, 1, -149)
    pod, tip = cut(gun, 1, 140)
    link[0][:, 0] -= 3.4
    pair("Shoulder", link, "Chassis", (263.4, -59, 233))

    def orient(piece):
        piece = mirror(piece, 1)
        piece[0][:, 0] -= 3.4
        piece[0][:, 1] = -59 + 0.90 * (piece[0][:, 1] - 59)
        return piece

    pair("Pod", orient(pod), "Shoulder", (354.6, -59, 233))
    pair("Muzzle", orient(tip), "Pod", (434.1, -238.1, 242))


def main():
    main, *debris = components(surface(RAW, HASH))
    assert [len(m[1]) for m in [main, *debris]] == [1864440, 76768, 20096, 14296, 8074]
    bottom, top = cut(main, 2, 89.3)
    top, arm = cut(top, 0, 266.8)
    _, top = cut(top, 0, -266.8)
    top = symmetric(top, -1)
    top, _ = cut(
        top,
        1,
        0,
        distance=lambda x, y, z: y - 109 - np.clip((abs(x) - 76) * 0.83, 0, 75),
    )
    core, roof = cut(
        top, 2, 0, distance=lambda x, y, z: z - roofline(x, y), curve=roofline
    )
    save("Chassis", core, "Pelvis", (0, -45, 89.3))
    save("Roof", roof, "Chassis", (0, -200, 326))
    sockets = {}
    for side, i in [("L", 1), ("R", -1)]:
        sockets["Thruster." + side] = {
            "parent": "Jet." + side,
            "origin": [0.143 * i, 0.110, -0.094],
            "axis": [0, -1, 0],
        }
    # Survey the top drum by the apertures visible in front elevation.
    for n, (x, z, y) in enumerate(
        [
            (0, 394, 230),
            (-24, 380, 233),
            (24, 380, 233),
            (0, 368, 236),
            (-25, 362, 238),
            (25, 362, 238),
            (-12, 343, 243),
            (12, 343, 243),
        ],
        1,
    ):
        sockets[f"Bank{n}"] = {
            "parent": "Roof",
            "origin": [x * 0.001, z * 0.001, y * 0.001],
            "axis": [0, 0, 1],
        }
    arms(arm)
    pins = legs(bottom)
    out = BASE / "Mechanical"
    out.mkdir(exist_ok=True)
    (out / "sockets.json").write_text(json.dumps(sockets, indent=2) + "\n")
    (CACHE / "pins.json").write_text(json.dumps(pins, indent=2) + "\n")
    (CACHE / "pivots.json").write_text(
        json.dumps(
            dict(Pelvis=pivots.pop("Pelvis"), Chassis=pivots.pop("Chassis"), **pivots),
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
