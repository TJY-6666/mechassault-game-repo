"""Build compact stand-alone glTF 2.0 binaries; preserve local node transforms."""

import itertools
import json
import struct
import sys
from collections import defaultdict
from copy import deepcopy

import meshoptimizer as mo
from scipy.spatial import ConvexHull, HalfspaceIntersection
from source import CACHE, OUT, doc, nodes, np, parent, welded, world


def groups(collision=False):
    rigid = {
        "Bolt1",
        "Bolt2",
        "Bolt3",
        "Bolt4",
        "PodPin",
        "Rod",
        "Turntable",
        "HipAxle",
        "KneeAxle",
        "AnkleAxle",
        "ShoulderAxle",
        "FootMount",
        "Port",
    }
    if collision:
        rigid.add("Backplate")
    g = defaultdict(list)
    for name in nodes:
        key = name
        while key.split(".")[0] in rigid:
            key = parent[key]
        g[key].append(name)
    return g


def hull(points):
    # Intersect support planes along the axes, face diagonals and body diagonals.
    axes = np.asarray(
        [i for i in itertools.product(range(-1, 2), repeat=3) if any(i)], float
    )
    axes /= np.linalg.norm(axes, axis=1, keepdims=True)
    limits = (points @ axes.T).max(0) + 0.0001
    vs = HalfspaceIntersection(
        np.column_stack([axes, -limits]), points.mean(0)
    ).intersections
    vs = np.unique(vs.astype("f"), axis=0)
    ch = ConvexHull(vs)
    f = ch.simplices.copy()
    a, b, c = vs[f].transpose(1, 0, 2).astype(float)
    flip = (np.cross(b - a, c - a) * ch.equations[:, :3]).sum(1) < 0
    f[flip] = f[flip, ::-1]
    return vs, f


def assemble(key, parts, level):
    v = []
    f = []
    offset = 0
    for k in parts:
        if level < 0:
            if (
                k.split(".")[0] in ("Rod", "Turntable", "PodPin", "FootMount")
                or "Axle." in k
                or k.startswith("Bolt")
            ):
                continue
            p, _ = welded(k)
        else:
            if k.startswith("Bolt") and level >= 2:
                continue
            src = np.load(CACHE / f"uv{k}-{level}.npz")
            p, tri = src["v"], src["f"]
            f.append(tri + offset)
            offset += len(p)
        p[:, :3] += world(k) - world(key)
        v.append(p)
    if level < 0:
        return hull(np.vstack(v))
    vertices = np.ascontiguousarray(np.vstack(v), "f")
    indices = np.vstack(f).astype("u4").ravel()
    reordered = np.empty_like(indices)
    mo.optimize_vertex_cache(reordered, indices, vertex_count=len(vertices))
    # Remap in first-use order after triangle reordering.
    ids, first, rev = np.unique(reordered, return_index=True, return_inverse=True)
    order = np.argsort(first)
    return vertices[ids[order]], np.argsort(order)[rev].reshape(-1, 3)


def build(level, model="Uller", batches=None, adjust=None):
    collision = level < 0
    label = "Collision" if collision else "LOD" + str(level)
    folder = OUT / label
    folder.mkdir(parents=True, exist_ok=True)
    filename = folder / (model + "-" + label + ".glb")
    dst = {
        "asset": {"version": "2.0", "generator": model + " rigid LOD pipeline"},
        "scene": 0,
        "scenes": deepcopy(doc["scenes"]),
        "nodes": deepcopy(doc["nodes"]),
        "meshes": [],
        "accessors": [],
        "bufferViews": [],
    }
    dst["scenes"][0]["name"] = model + " " + label
    bin = bytearray()

    def view(raw, target=None):
        bin.extend(b"\0" * (-len(bin) % 4))
        info = {"buffer": 0, "byteOffset": len(bin), "byteLength": len(raw)}
        if target:
            info["target"] = target
        dst["bufferViews"].append(info)
        bin.extend(raw)
        return len(dst["bufferViews"]) - 1

    def acc(a, attr):
        idx = attr == "INDEX"
        a = np.ascontiguousarray(a, "<u2" if idx else "<f4")
        info = {
            "bufferView": view(a.tobytes(), 34963 if idx else 34962),
            "count": len(a),
            "componentType": 5123 if idx else 5126,
            "type": "SCALAR" if idx else "VEC" + str(a.shape[1]),
        }
        if attr == "POSITION":
            info.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        dst["accessors"].append(info)
        return len(dst["accessors"]) - 1

    if not collision:
        dst["textures"] = []
        dst["images"] = []
        for i, (name, ext) in enumerate(
            [("BaseColor", "jpg"), ("ORM", "png"), ("Normal", "png")]
        ):
            data = (CACHE / f"{name}{level}.{ext}").read_bytes()
            dst["images"].append(
                {
                    "name": label + "_" + name,
                    "mimeType": "image/jpeg" if i == 0 else "image/png",
                    "bufferView": view(data),
                }
            )
            dst["textures"].append({"source": i})
        dst["materials"] = [
            {
                "name": model + " " + label,
                "pbrMetallicRoughness": {
                    "baseColorTexture": {"index": 0},
                    "metallicRoughnessTexture": {"index": 1},
                },
                "occlusionTexture": {"index": 1, "strength": 0.42},
                "normalTexture": {"index": 2},
            }
        ]
    if batches is None:
        batches = groups(collision)
    verts = tris = 0
    for node in dst["nodes"]:
        key = node["name"]
        del node["mesh"]
        if key not in batches:
            continue
        v, f = assemble(key, batches[key], level)
        if adjust is not None:
            adjust(key, level, v)
        assert len(v) < 65536 and np.isfinite(v).all()
        attrs = {"POSITION": acc(v[:, :3], "POSITION")}
        prim = {"attributes": attrs, "indices": acc(f.ravel(), "INDEX")}
        if not collision:
            for name, sl in [
                ("NORMAL", slice(3, 6)),
                ("TEXCOORD_0", slice(6, 8)),
                ("TANGENT", slice(8, 12)),
            ]:
                attrs[name] = acc(v[:, sl], name)
            prim["material"] = 0
        node["mesh"] = len(dst["meshes"])
        dst["meshes"].append(
            {"name": ("UCX_" if collision else "") + key, "primitives": [prim]}
        )
        verts += len(v)
        tris += len(f)
    dst["buffers"] = [{"byteLength": len(bin)}]
    bin.extend(b"\0" * (-len(bin) % 4))
    raw = json.dumps(dst, separators=(",", ":")).encode()
    raw += b" " * (-len(raw) % 4)
    filename.write_bytes(
        struct.pack("<4sIII4s", b"glTF", 2, 28 + len(raw) + len(bin), len(raw), b"JSON")
        + raw
        + struct.pack("<I4s", len(bin), b"BIN\0")
        + bin
    )
    print(label, tris, verts, len(batches), filename.stat().st_size, flush=True)


if __name__ == "__main__":
    for i in list(map(int, sys.argv[1:])) or [-1, 0, 1, 2, 3]:
        build(i)
