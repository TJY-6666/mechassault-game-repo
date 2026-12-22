"""Offline surface audit on evaluated LOD0 poses, using Blender's triangle BVH."""

import itertools
import sys
from pathlib import Path

import bpy  # noqa: F401 - initializes mathutils in the bpy Python distribution
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parts import CACHE, SIDES, components, parts


def bodies():
    # Keep each individual shell. Label only the small interfaces that are
    # intentionally nested, so contacts with unrelated moving parts still count.
    result = {}
    for name, v, f in parts(0)[0]:
        kind = name.split(".")[0]
        s = name[-2:]
        if kind == "Chassis" and len(f) < 10000:
            continue  # fixed cab and towers
        if kind in ("Thigh", "Shin") and len(f) < 150:
            label = ("KneeAxle" if kind == "Thigh" else "AnkleAxle") + s
        elif kind in ("Cylinder", "Piston", "Rod") and len(f) == 72:
            label = {"Cylinder": "UpperEye", "Piston": "LowerEye", "Rod": "Pin"}[
                kind
            ] + s
        else:
            label = name
        sort_key = (
            (lambda c: c[0][:, 2].min()) if kind == "Lower" else (lambda c: -len(c[1]))
        )
        for idx, (verts, faces) in enumerate(sorted(components(v, f), key=sort_key)):
            # Internal axles of the waist, shoulder, hip, foot follow their parent.
            if idx and kind not in ("Lower",):
                continue
            if idx:
                label = "Rim" + s
            assert label not in result
            result[label] = name, verts[:, :3], faces.tolist()
    return result


def allowed():
    joins = {frozenset(("Chassis", "Pelvis"))}
    # These pairs rotate on a common bearing, share a mount, or telescope.
    for s in SIDES:
        for n, k in [("Chassis", "Shoulder"), ("Pelvis", "Thigh")]:
            joins.add(frozenset([n, k + s]))
        for pair in [
            "Shoulder Link",
            "Rod Shoulder",
            "Rod Link",
            "Rod Pin",
            "Rod Pod",
            "Pin Pod",
            "Link Pod",
            "Pin Link",
            "Upper Pod",
            "Lower Pod",
            "Lower Rim",
            "Foot Ankle",
            "KneeAxle Thigh",
            "KneeAxle Shin",
            "AnkleAxle Shin",
            "AnkleAxle Ankle",
            "Cylinder UpperEye",
            "Cylinder Piston",
            "Piston LowerEye",
            "UpperEye Thigh",
            "Piston Ankle",
            "LowerEye Ankle",
            "Cylinder Thigh",
            # The upper eye is seated in the rear of the knee bearing.
            "UpperEye KneeAxle",
            "Cylinder KneeAxle",
        ]:
            joins.add(frozenset(k + s for k in pair.split()))
    return joins


def end_stops(shells):
    # Check the moving armor separately from intentionally seated axle inserts.
    from math import radians

    from mathutils import Matrix
    from parts import world

    for s in SIDES:
        for upper, lower, lo, hi in [
            ("Thigh", "Shin", -16, 12),
            ("Shin", "Ankle", -5, 16),
        ]:
            _, a, fa = shells[upper + s]
            _, b, fb = shells[lower + s]
            pivot = world(lower + s)
            fixed = BVHTree.FromPolygons(a.tolist(), fa, all_triangles=True)
            for degrees in np.arange(lo, hi + 0.01, 0.5):
                rotation = np.array(Matrix.Rotation(radians(degrees), 3, "X"))
                rotated = (b - pivot) @ rotation.T + pivot
                moving = BVHTree.FromPolygons(rotated.tolist(), fb, all_triangles=True)
                assert not fixed.overlap(moving), (s, lower, degrees)
    print("Passed knee and ankle hinge sweeps", flush=True)


def sweep():
    data = np.load(CACHE / "motion.npz")
    names = list(data["names"])
    transforms = data["poses"] @ np.linalg.inv(data["bind"])
    shells = bodies()
    end_stops(shells)
    contacts = {}
    skip = allowed()
    for frame, matrices in enumerate(transforms):
        trees = {}
        for label, (bone, p, q) in shells.items():
            m = matrices[names.index(bone)]
            points = p @ m[:3, :3].T + m[:3, 3]
            trees[label] = (
                points.min(0),
                points.max(0),
                BVHTree.FromPolygons(points.tolist(), q, all_triangles=True),
            )
        for a, b in itertools.combinations(trees, 2):
            l, u, t = trees[a]
            l2, u2, t2 = trees[b]
            if (l > u2).any() or (l2 > u).any():
                continue
            n = len(t.overlap(t2))
            if n:
                contacts.setdefault(frozenset((a, b)), []).append(frame + 1)
        if frame % 90 == 0:
            print("Frame", frame + 1, flush=True)
    for pair, t in contacts.items():
        if pair not in skip:
            print("Unexpected", sorted(pair), len(t), min(t), max(t))
    for s in SIDES:
        for pair in [
            "KneeAxle Shin",
            "AnkleAxle Ankle",
            "Rod Link",
            "UpperEye Thigh",
            "LowerEye Ankle",
            "Cylinder Piston",
        ]:
            k = frozenset(a + s for a in pair.split())
            print(s, pair, len(contacts.get(k, [])), flush=True)
            assert len(contacts.get(k, [])) == len(transforms), pair
    assert contacts.keys() <= skip
    print("PASS", len(shells), "bodies", len(transforms), "samples")


if __name__ == "__main__":
    sweep()
