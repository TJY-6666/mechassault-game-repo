"""Check whether any other housing blocks a muzzle or launcher axis in motion."""

import json
import sys
from pathlib import Path

import bpy  # noqa: F401
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "owens/motion"))
import profile_owens as cfg
from assets import parts


def candidates(lo, hi, origins, directions):
    """Vectorised half-line / box intersection for frame, xyz, aperture arrays."""
    epsilon = 1e-11
    safe = np.where(abs(directions) > epsilon, directions, epsilon)
    a = (lo[None, :, None] - origins) / safe
    b = (hi[None, :, None] - origins) / safe
    entry = np.maximum(np.minimum(a, b).max(1), 0)
    exit_distance = np.maximum(a, b).min(1)
    return np.where(entry <= exit_distance)


def scan(level, markers, transforms):
    meshes = {k: (v[:, :3].astype("d"), f.tolist()) for k, v, f in parts(cfg, level)[0]}
    trees = {
        key: BVHTree.FromPolygons(p.tolist(), f, all_triangles=True)
        for key, (p, f) in meshes.items()
    }
    inverses = {key: np.linalg.inv(transforms[key]) for key in trees}
    count = 0
    for host, marks in sorted(markers.items()):
        labels = list(marks)
        points = np.array(list(marks.values()))
        for key, tree in trees.items():
            # Self-recess depth is measured separately on the static meshes.
            if key == host:
                continue
            relative = inverses[key] @ transforms[host]
            origins = relative[:, :3, :3] @ points.T + relative[:, :3, 3:4]
            if host == "MuzzleTower":
                axis = np.array(cfg.EXTRA[host]["axis"])
                directions = relative[:, :3, :3] @ axis[:, None]
            else:
                directions = relative[:, :3, 2:3]
            v = meshes[key][0]
            frames, ports = candidates(v.min(0), v.max(0), origins, directions)
            for i, j in zip(frames, ports):
                hit = tree.ray_cast(
                    Vector(origins[i, :, j]), Vector(directions[i, :, 0])
                )
                if hit[0] is not None:
                    raise AssertionError((level, labels[j], key, int(i), hit[3]))
            count += len(points) * len(relative)
    return count


def main():
    markers = {k: {k: v} for k, v in cfg.SOCKETS.items()}
    for label, spec in cfg.EXTRA.items():
        if label == "MuzzleTower":
            assert spec["parent"] == label
            markers[label] = {label: spec["origin"]}
        elif label.startswith("Bank"):
            assert spec["axis"] == [0, 0, 1]
            markers.setdefault(spec["parent"], {})[label] = spec["origin"]
    count = sum(map(len, markers.values()))
    assert (
        count
        == {"Catapult": 36, "Bowman": 34, "Thor": 11, "Summoner": 12, "Mad Cat": 34, "Timber Wolf": 36, "Atlas": 6, "Prometheus": 6, "Ragnarok": 5, "Ymir": 5}[
            cfg.MODEL
        ]
    )
    with np.load(cfg.CACHE / "checked.npz") as data:
        # verify.py compared all four exported skeletons before writing this file.
        names, stack = list(data["names"]), data["transforms"]
    transforms = {name: stack[:, i] for i, name in enumerate(names)}
    tests = [scan(i, markers, transforms) for i in range(4)]
    result = {
        "poses": len(stack),
        "openings": count,
        "testsPerLevel": tests,
        "obstructions": 0,
    }
    print(result)
    (cfg.OUT / "paths.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
