"""Triangle intersection among independently moving shells at every LOD at each exported sample."""

from itertools import combinations

import bpy  # noqa: F401
import numpy as np
import profile_owens as cfg
from mathutils.bvhtree import BVHTree

# isort: split
from assets import parts


def inspect(level):
    data = np.load(cfg.CACHE / "checked.npz")
    ids = list(data["names"])
    transforms = data["transforms"]
    pairs = []
    shells = {n: (v[:, :3].astype("d"), f.tolist()) for n, v, f in parts(cfg, level)[0]}
    for n, k in combinations(shells, 2):
        # Direct parent joints include their own sealed cut faces and axle seats.
        attached = cfg.PARTS[n]["parent"] == k or cfg.PARTS[k]["parent"] == n
        # A sliding barrel runs in a real pocket. Test its inner seat even
        # though this pair is directly connected in the animation tree.
        sliding = (cfg.PROFILE or {}).get("barrelTravel") and {
            k.split(".")[0],
            n.split(".")[0],
        } == {"Muzzle", "Pod"}
        if attached and not sliding:
            continue
        a, b = sorted([n, k])
        # Each telescoping pair intentionally overlaps, as do the two bearing mounts.
        if a[-2:] == b[-2:] and (a[:-2], b[:-2]) in {
            ("Cylinder", "Piston"),
            ("AnkleCylinder", "AnklePiston"),
        }:
            continue
        pairs.append((n, k))
    result = {}
    print(len(pairs), "non-bearing pairs", len(transforms), "poses", flush=True)
    for i, frame in enumerate(transforms):
        bounds = {}
        trees = {}

        def tree(n, trees=trees, bounds=bounds):
            if n not in trees:
                trees[n] = BVHTree.FromPolygons(
                    bounds[n][2].tolist(), shells[n][1], all_triangles=True
                )
            return trees[n]

        for n, (v, _) in shells.items():
            mat = frame[ids.index(n)]
            p = v @ mat[:3, :3].T + mat[:3, 3]
            bounds[n] = (p.min(0), p.max(0), p)
        for n, k in pairs:
            if (bounds[n][0] > bounds[k][1]).any() or (
                bounds[k][0] > bounds[n][1]
            ).any():
                continue
            cross = tree(n).overlap(tree(k))
            if cross:
                key = n + " " + k
                if key not in result:
                    print("overlap", key, i, len(cross), flush=True)
                result.setdefault(key, []).append(i)
        if i % 200 == 0:
            print(i, flush=True)
    for k, frames in result.items():
        print(k, len(frames), min(frames), max(frames))
    assert not result


if __name__ == "__main__":
    for level in range(4):
        print("LOD", level, flush=True)
        inspect(level)
