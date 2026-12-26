"""Check the two facing shells separately from the intentional turntable overlap."""

import hashlib
import json
import sys
from pathlib import Path

import bpy  # noqa: F401
import numpy as np
from mathutils.bvhtree import BVHTree

common = Path(__file__).resolve().parents[1] / "owens"
sys.path.insert(0, str(common / "motion"))
import profile_owens as cfg

master = cfg.ART / "Mechanical" / f"{cfg.MODEL}-Mechanical.glb"
CACHE = (
    cfg.ROOT
    / f"tmp/{cfg.SLUG}-lod"
    / hashlib.sha256(master.read_bytes()).hexdigest()[:16]
)


def shell(level, name):
    # The exported groups include bearings. Use their original pre-merge triangles
    # so the actual skirt is tested against the nose, without masking either one.
    with np.load(CACHE / f"{name}-{level}.npz") as a:
        return a["p"] + cfg.world(name), a["f"].tolist()


def inspect(level, relative):
    v, f = shell(level, "Chassis")
    a, b = shell(level, "Engine")
    upper = BVHTree.FromPolygons(
        np.vstack((v, a)).tolist(),
        f + (np.array(b) + len(v)).tolist(),
        all_triangles=True,
    )
    points, faces = shell(level, "Pelvis")
    for i, matrix in enumerate(relative):
        p = points @ matrix[:3, :3].T + matrix[:3, 3]
        lower = BVHTree.FromPolygons(p.tolist(), faces, all_triangles=True)
        overlap = upper.overlap(lower)
        if overlap:
            raise AssertionError((level, i, len(overlap)))
    print(f"LOD{level}: {len(relative)} poses clear", flush=True)


def main():
    with np.load(cfg.CACHE / "checked.npz") as data:
        names = list(data["names"])
        transforms = data["transforms"]
    upper = transforms[:, names.index("Chassis")]
    assert np.max(abs(upper - transforms[:, names.index("Engine")])) < 1e-5
    relative = np.linalg.inv(upper) @ transforms[:, names.index("Pelvis")]
    for level in range(4):
        inspect(level, relative)
    angle = np.degrees(np.arctan2(relative[:, 2, 0], relative[:, 2, 2]))
    report = {
        "poses": len(relative),
        "levels": 4,
        "intersections": 0,
        "relativeYawDegrees": [float(angle.min()), float(angle.max())],
    }
    (cfg.OUT / "waist.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
