"""Check refined GLB attachments against independently moving triangle surfaces.

Run with Python, bpy 4.5 and NumPy from the repository root:
    python tools/refine/clearance.py Ymir

Checks the bind pose and every exported animation key, not interpolated times.
Same-joint seats and the chrome rod entering the sealed original cylinder are
intentional. The new wiper is checked separately against the new chrome rod.
"""

import json
import struct
import sys
from itertools import product
from pathlib import Path

import bpy  # noqa: F401 -- loads the Blender mathutils extension
import numpy as np
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree


def load(path):
    blob = path.read_bytes()
    assert struct.unpack_from("<4sII", blob) == (b"glTF", 2, len(blob))
    end = 20 + struct.unpack_from("<I", blob, 12)[0]
    doc = json.loads(blob[20:end])
    binary = memoryview(blob)[end + 8 :]

    def read(i):
        a = doc["accessors"][i]
        view = doc["bufferViews"][a["bufferView"]]
        offset = a.get("byteOffset", 0) + view.get("byteOffset", 0)
        dtype = np.dtype(
            {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1"}[a["componentType"]]
        )
        width = {"SCALAR": 1, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
        stride = view.get("byteStride", width * dtype.itemsize)
        return np.ndarray(
            (a["count"], width),
            dtype,
            buffer=binary,
            offset=offset,
            strides=(stride, dtype.itemsize),
        )

    return doc, read


def tracks(doc, read):
    skin = doc.get("skins", [None])[0]
    joints = skin["joints"] if skin else list(range(len(doc["nodes"])))
    # Motion exports list joint parents before children and use no scale keys.
    assert joints == list(range(len(joints)))
    nodes = doc["nodes"][: len(joints)]
    local = np.tile(np.eye(4), (len(nodes), 1, 1))
    for i, node in enumerate(nodes):
        assert "matrix" not in node and node.get("scale", [1] * 3) == [1] * 3
        x, y, z, w = node["rotation"]
        local[i, :3, :3] = Quaternion((w, x, y, z)).to_matrix()
        local[i, :3, 3] = node["translation"]
    samples = [local[None, ...].copy()]
    labels = ["bind"]
    for clip in doc["animations"]:
        samplers = clip["samplers"]
        times = read(samplers[0]["input"])
        assert np.isfinite(times).all() and np.all(np.diff(times[:, 0]) > 0)
        key = np.repeat(local[None, ...], len(times), axis=0)
        for ch in clip["channels"]:
            slot = samplers[ch["sampler"]]
            assert np.array_equal(times, read(slot["input"]))
            values = read(slot["output"])
            target = ch["target"]
            i = target["node"]
            if target["path"] == "rotation":
                key[:, i, :3, :3] = [
                    Quaternion((w, x, y, z)).normalized().to_matrix()
                    for x, y, z, w in values
                ]
            else:
                assert target["path"] == "translation"
                key[:, i, :3, 3] = values
        samples.append(key)
        labels.extend(f"{clip['name']} frame {j}" for j in range(len(times)))
    poses = np.concatenate(samples)
    for i, node in enumerate(nodes):
        for child in node.get("children", []):
            assert i < child < len(nodes)
            poses[:, child] = poses[:, i] @ poses[:, child]
    if not skin:
        # All triangles in this variant are already local to their node.
        assert np.isfinite(poses).all()
        return labels, [n["name"] for n in nodes], poses, poses[:, :, :3, 3]
    bind = read(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
    motion = poses @ bind
    assert np.isfinite(motion).all()
    assert np.allclose(motion[0], np.eye(4), atol=5e-6)
    return labels, [n["name"] for n in nodes], motion, poses[:, :, :3, 3]


def parts(mesh, read):
    out = {}
    for p in mesh["primitives"]:
        attributes = p["attributes"]
        v = read(attributes["POSITION"]).astype(float)
        ids = read(attributes["JOINTS_0"])[:, 0]
        assert np.isfinite(v).all()
        assert np.all(read(attributes["WEIGHTS_0"]) == [1, 0, 0, 0])
        faces = read(p["indices"]).reshape(-1, 3)
        assert np.all(ids[faces] == ids[faces[:, :1]])
        for joint in np.unique(ids):
            keep = ids[faces[:, 0]] == joint
            out.setdefault(int(joint), []).append(v[faces[keep]])
    return {k: np.concatenate(v) for k, v in out.items()}


def rigid_parts(doc, read, source):
    """Separate local fittings from the exact source primitives on each node."""
    layers = ({}, {})
    for i, node in enumerate(doc["nodes"]):
        if "mesh" not in node:
            continue
        j = node["mesh"]
        base = source["meshes"][j]["primitives"]
        primitives = doc["meshes"][j]["primitives"]
        assert len(primitives) >= len(base)
        for old, new in zip(base, primitives):
            assert old["indices"] == new["indices"]
            assert old["attributes"]["POSITION"] == new["attributes"]["POSITION"]
        for group, subset in zip(layers, (base, primitives[len(base):])):
            if not subset:
                continue
            group[i] = np.concatenate([
                read(p["attributes"]["POSITION"])[read(p["indices"]).reshape(-1, 3)]
                for p in subset
            ]).astype(float)
            assert np.isfinite(group[i]).all()
    return layers


def bounds(tri):
    p = tri.reshape(-1, 3)
    return p.min(0), p.max(0)


def sweep(tri, transforms):
    corners = np.array(list(product(*zip(*bounds(tri)))))
    points = (
        corners @ transforms[:, :3, :3].transpose(0, 2, 1) + transforms[:, None, :3, 3]
    )
    return points.min(1), points.max(1)


def narrow(moving, fixed, transforms, frames):
    low, high = sweep(moving, transforms[frames])
    a, b = bounds(fixed)
    keep = ((low <= b) & (high >= a)).all(1)
    if not keep.any():
        return fixed[:0], frames[:0]
    region = (
        (fixed.min(1) <= high[keep].max(0)) & (fixed.max(1) >= low[keep].min(0))
    ).all(1)
    return fixed[region], frames[keep]


def intersection(a, b, ab, ba):
    # Test both local-space bounding boxes, conservatively retaining whole
    # triangles that could touch the opposing swept box at any remaining key.
    frames = np.arange(len(ab))
    for _ in range(3):
        before = len(a), len(b), len(frames)
        b, frames = narrow(a, b, ab, frames)
        if not len(b):
            return None
        a, frames = narrow(b, a, ba, frames)
        if not len(a):
            return None
        if before == (len(a), len(b), len(frames)):
            break
    if len(a) > len(b):
        a, b, ab = b, a, ba
    fixed = BVHTree.FromPolygons(
        b.reshape(-1, 3).tolist(),
        np.arange(b.size // 3).reshape(-1, 3).tolist(),
        all_triangles=True,
    )
    faces = np.arange(a.size // 3).reshape(-1, 3).tolist()
    for i in frames:
        matrix = ab[i]
        v = a.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3]
        moving = BVHTree.FromPolygons(v.tolist(), faces, all_triangles=True)
        if moving.overlap(fixed):
            return i
    return None


def sliding_joints(names, motion, pins, base, extra):
    """Verify rod seating independent of the initial cylinder/rod overlap."""
    pairs = {}
    for i, rod in extra.items():
        if not names[i].startswith(("Piston.", "AnklePiston.")):
            continue
        j = names.index(names[i].replace("Piston.", "Cylinder."))
        # Local stroke axis comes from the opposite pin in the bind pose.
        delta = pins[:, j] - pins[:, i]
        travel = np.linalg.norm(delta, axis=1)
        assert travel.min() > 0
        axis = delta / travel[:, None]
        rod_length = ((rod.reshape(-1, 3) - pins[0, i]) @ axis[0]).max()
        barrel_length = ((pins[0, j] - base[j].reshape(-1, 3)) @ axis[0]).max()
        overlap = rod_length + barrel_length - travel.max()
        # Both shafts must follow the measured pin axis in every sample.
        miss = max(
            np.linalg.norm(motion[:, k, :3, :3] @ axis[0] - axis, axis=1).max() * length
            for k, length in [(i, rod_length), (j, barrel_length)]
        )
        if overlap <= 0 or miss > 3e-6:
            raise ValueError((names[i], "unseated or misaligned rod", overlap, miss))
        pairs[i, j] = {"rod": names[i], "minOverlap": overlap, "maxTipError": miss}
    return pairs


def rigid_strokes(names, motion, pins, base):
    """KitFox exports its barrel and slide in independent, pin-local frames."""
    measurements = []
    for side in ("L", "R"):
        ram, slide = (names.index(prefix + side) for prefix in ("Ram_", "Slide_"))
        delta = pins[:, slide] - pins[:, ram]
        travel = np.linalg.norm(delta, axis=1)
        assert travel.min() > 0
        axis = delta / travel[:, None]
        reach = 0.0
        miss = 0.0
        for joint, sign in ((ram, 1), (slide, -1)):
            # Transform the initial pin direction to the node's local space.
            rotations = motion[:, joint, :3, :3]
            local = rotations[0].T @ axis[0]
            length = float((base[joint].reshape(-1, 3) @ (sign * local)).max())
            assert length > 0
            reach += length
            miss = max(miss, np.linalg.norm(rotations @ local - axis, axis=1).max() * length)
        overlap = reach - travel.max()
        if overlap <= 0 or miss > 3e-6:
            raise ValueError((names[slide], "unseated or misaligned slide", overlap, miss))
        measurements.append({"rod": names[slide], "minOverlap": overlap, "maxTipError": miss})
    return measurements


def check_seats(original, added, joint):
    """Every added assembly must touch its own moving support in bind space."""
    def tree(g):
        return BVHTree.FromPolygons(
            g.reshape(-1, 3).tolist(),
            np.arange(g.size // 3).reshape(-1, 3).tolist(),
            all_triangles=True,
        )

    parent = list(range(len(added)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(i, j):
        parent[root(i)] = root(j)

    points = {}
    for i, tri in enumerate(np.round(added, 7)):
        for point in tri:
            union(i, points.setdefault(tuple(point), i))
    detail = tree(added)
    for i, j in detail.overlap(detail):
        union(i, j)
    mounted = {root(i) for i, _ in detail.overlap(tree(original))}
    loose = {root(i) for i in range(len(added))} - mounted
    if loose:
        raise ValueError((joint, "Unseated components", len(loose),
                          added[min(loose)].mean(axis=0).tolist()))
    return len(mounted)


def check(name, path=None):
    path = path or (
        Path(__file__).resolve().parents[2]
        / "art"
        / name
        / "Refined"
        / f"{name}-Refined.glb"
    )
    doc, read = load(path)
    labels, names, motion, pins = tracks(doc, read)
    inverse = np.linalg.inv(motion)
    if name == "KitFox":
        source, _ = load(path.parents[1] / "Walk/KitFox-Walk.glb")
        base, extra = rigid_parts(doc, read, source)
    else:
        base, extra = [parts(mesh, read) for mesh in doc["meshes"]]
    assert extra and base and len(labels) > 1
    mounted = sum(check_seats(base[i], a, names[i]) for i, a in extra.items())
    sliding = sliding_joints(names, motion, pins, base, extra)
    measures = list(sliding.values())
    if name == "KitFox":
        # The new rings never enter the opposing shell. Keep every pair
        # in the triangle sweep in addition to checking the original stroke.
        measures.extend(rigid_strokes(names, motion, pins, base))
    failures, count = [], 0
    for i, a in extra.items():
        for layer, group in [("original", base), ("added", extra)]:
            for j, b in group.items():
                if i == j or (group is extra and i > j):
                    continue
                if group is base and (i, j) in sliding:
                    continue
                ab = inverse[:, j] @ motion[:, i]
                ba = inverse[:, i] @ motion[:, j]
                count += 1
                hit = intersection(a, b, ab, ba)
                if hit is not None:
                    failures.append((names[i], layer, names[j], labels[hit]))
                    print("Surface intersection", failures[-1], flush=True)
    print(
        json.dumps(
            {
                "asset": name,
                "clips": len(doc["animations"]),
                "bind": 1,
                "frames": len(labels) - 1,
                "pairs": count,
                "mounted": mounted,
                "sliding": measures,
                "failures": failures,
            }
        )
    )
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    check(sys.argv[1], Path(sys.argv[2]) if len(sys.argv) > 2 else None)
