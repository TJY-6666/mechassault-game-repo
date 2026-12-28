"""Check both 4×4 launchers in Motion or Refined GLBs in their bind pose."""

import argparse
import io
from pathlib import Path

import numpy as np
from PIL import Image

from verify import load


# Parent, clear radius, rim radius, acceptable bore floor depths, maximum rim
# setback. Units are 1/1000 of a model unit. Allow for the coarsest motion LOD.
LIMITS = {
    "Bowman": ("Pod", 10, 21.7, 41, 52, 5),
    "Catapult": ("Pod", 9, 18.8, 32, 43, 8),
    "Mad Cat": ("Rack", 4, 13.25, 8, 17, 5),
    "Timber Wolf": ("Rack", 6, 14, 32, 41, 9),
}


def check(path):
    doc, blocks, _ = load(path)
    model = doc["materials"][0]["name"].split(" LOD")[0]
    parent, radius, rim, shallow, deep, setback = LIMITS[model]

    def read(index):
        a = doc["accessors"][index]
        view = a["bufferView"]
        dtype = np.dtype({5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]])
        width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
        stride = doc["bufferViews"][view].get("byteStride", dtype.itemsize * width)
        return np.ndarray((a["count"], width), dtype, blocks[view],
                          a.get("byteOffset", 0), strides=(stride, dtype.itemsize))

    nodes = doc["nodes"]
    skin = doc["skins"][0]
    matrices = read(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
    poses = dict(zip(skin["joints"], np.linalg.inv(matrices)))
    banks = {i: n["name"] for i, n in enumerate(nodes) if n.get("name", "").startswith("Socket.Bank")}
    expected = {f"Socket.Bank{s}{i:02}" for s in "LR" for i in range(1, 17)}
    assert len(banks) == 32 and set(banks.values()) == expected, (path, expected ^ set(banks.values()))
    assert banks.keys() <= poses.keys(), (path, "unbound socket")

    parts = [p for m in doc["meshes"] for p in m["primitives"]]
    assert [p["material"] for p in parts].count(0) == 1 and parts[0]["material"] == 0
    faces = [read(p["indices"]).reshape(-1, 3) for p in parts]
    xyz = np.concatenate([read(p["attributes"]["POSITION"])[f] for p, f in zip(parts, faces)])
    xyz = xyz.astype(float) * 1000
    owners = read(parts[0]["attributes"]["JOINTS_0"])[faces[0], 0]
    lo, hi = xyz.min(axis=1), xyz.max(axis=1)
    if model == "Mad Cat":
        uv = read(parts[0]["attributes"]["TEXCOORD_0"])[faces[0]]
        texture = doc["materials"][0]["pbrMetallicRoughness"]["baseColorTexture"]["index"]
        image = doc["images"][doc["textures"][texture]["source"]]["bufferView"]
        paint = Image.open(io.BytesIO(blocks[image])).convert("RGB")

    angles = np.arange(12) * np.pi / 6
    ring = np.stack([np.cos(angles), np.sin(angles)], axis=1)
    offsets = np.vstack(([0, 0], ring * radius / 2, ring * radius, ring * rim))
    centers, depths = [], []
    for i, name in banks.items():
        side = name[-3]
        joint, = [j for j in poses if i in nodes[j].get("children", [])]
        assert nodes[joint]["name"] == f"{parent}.{side}", (path, name)
        origin = poses[joint] @ [*nodes[i]["translation"], 1]
        assert np.allclose(poses[i][:, 3], origin, atol=1e-6), (name, "bind mismatch")
        assert np.allclose(poses[i][:3, 2], [0, 0, 1], atol=1e-6), (name, "unexpected axis")
        x, y, z = origin[:3] * 1000
        assert x * (1 if side == "L" else -1) > 0, name
        assert all(np.hypot(x - u, y - v) > 30 for u, v in centers), (path, name, "duplicate position")
        centers.append((x, y))

        # In bind pose all ports face +Z. Cast through every mesh, including
        # fittings, selecting the foremost intersection by barycentric depth.
        nearby = np.flatnonzero((lo[:, 0] <= x + rim) & (hi[:, 0] >= x - rim)
                                & (lo[:, 1] <= y + rim) & (hi[:, 1] >= y - rim))
        projected = xyz[nearby].copy()
        projected[:, :, 2] = 1
        valid = abs(np.linalg.det(projected)) > 1e-10
        ids = nearby[valid]
        w = np.c_[offsets + [x, y], np.ones(len(offsets))] @ np.linalg.inv(projected[valid])
        hit = np.where((w >= -1e-7).all(axis=2), (w * xyz[ids, None, :, 2]).sum(axis=2), -np.inf)
        depth = z - hit.max(axis=0)
        assert np.all((depth[:25] >= shallow) & (depth[:25] <= deep)), (path, name, "bore", depth[:25])
        front = ids[hit[:, :25].argmax(axis=0)]
        assert (front < len(owners)).all(), (path, name, "fitting obstructs bore")
        assert (owners[front] == skin["joints"].index(joint)).all(), (name, "wrong bore parent")
        # Timber Wolf's old plate sits at floor depth. Check the raised lip
        # beneath any added collar too. Allow two misses at the coarsest LOD.
        bare = z - hit[ids < len(owners), 25:].max(axis=0)
        for lip in (bare, depth[25:]):
            assert (abs(lip) < setback).sum() >= 10, (path, name, "rim", lip)
        depths.extend(depth[:25])
        if model == "Mad Cat":
            first = hit[:, 0].argmax()
            point = w[first, 0] @ uv[front[0]]
            rgb = paint.getpixel(tuple((point * paint.size).astype(int)))
            r, g, b = rgb
            assert r >= max(100, g * 2, b * 2), (path, name, rgb)

    extra = ", 32 red centers" if model == "Mad Cat" else ""
    print(f"{path.name}: 32 sockets and rims, 800 bore rays, depth {min(depths):.2f}–{max(depths):.2f}{extra}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("models", type=Path, nargs="+")
    for model_path in parser.parse_args().models:
        check(model_path)
