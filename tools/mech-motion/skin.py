"""Bake evaluated rigid poses into one indexed, single-material glTF skin per LOD."""

import json
import struct

import numpy as np


def quaternions(r):
    """Convert rotation matrices to glTF xyzw, choosing continuous signs in time."""
    # For a rotation R the following symmetric matrix is 4 q q^T. Taking
    # its longest row avoids a division by zero even at half-turns.
    trace = np.trace(r, axis1=-2, axis2=-1)
    qq = np.empty((*trace.shape, 4, 4))
    rt = r.swapaxes(-1, -2)
    qq[..., :3, :3] = r + rt + (1 - trace)[..., None, None] * np.eye(3)
    qq[..., 3, 3] = 1 + trace
    qq[..., 3, :3] = (r - rt)[..., [2, 0, 1], [1, 2, 0]]
    qq[..., :3, 3] = qq[..., 3, :3]
    row = np.argmax(qq.diagonal(axis1=-2, axis2=-1), axis=-1)
    q = np.take_along_axis(qq, row[..., None, None], axis=-2)[..., 0, :]
    q /= np.linalg.norm(q, axis=-1, keepdims=True)
    dot = (q[:-1] * q[1:]).sum(axis=-1)
    q[1:] *= np.where(dot < 0, -1, 1).cumprod(axis=0)[..., None]
    return q


def local_tracks(bind, poses, parents):
    """Convert global glTF matrices into rest and sampled parent-space poses."""
    world = np.concatenate([np.asarray(bind, dtype=float)[None], poses])
    local = world.copy()
    local[:, 1:] = np.linalg.inv(world[:, parents[1:]]) @ world[:, 1:]
    rot = local[..., :3, :3]
    assert np.isfinite(local).all()
    # Reject scaling, shearing or mirroring of metal parts.
    assert np.max(np.abs(rot.swapaxes(-1, -2) @ rot - np.eye(3))) < 2e-5
    assert np.min(np.linalg.det(rot)) > 0
    return {"translation": local[..., :3, 3], "rotation": quaternions(rot)}


def encode(store, names, parents, bind, clips, fps):
    # A single accessor for each shared time grid or repeated value stream.
    memo = {}

    def accessor(values):
        key = values.shape, values.astype("<f4").tobytes()
        if key not in memo:
            memo[key] = store(values)
        return memo[key]

    actions = []
    for name, pose in clips.items():
        times = accessor(np.arange(len(pose))[:, None] / fps)
        clip = {"name": name, "channels": [], "samplers": []}
        for path, d in local_tracks(bind, pose, parents).items():
            for j in range(len(names)):
                samples = d[1:, j]
                if np.max(abs(samples - d[0, j])) < (
                    2e-6 if path == "translation" else 1e-6
                ):
                    continue
                clip["channels"].append(
                    {
                        "sampler": len(clip["samplers"]),
                        "target": {"node": j, "path": path},
                    }
                )
                clip["samplers"].append(
                    {
                        "input": times,
                        "output": accessor(samples),
                        "interpolation": "LINEAR",
                    }
                )
        actions.append(clip)
    return actions


def write(filename, fps, blocks, doc, images, names, parents, bind, clips):
    label = filename.stem
    assert len(set(names)) == len(names) == len(parents) <= 256
    assert parents[0] == -1 and min(parents[1:]) >= 0
    binary = bytearray()
    views, accessors = [], []

    def view(raw, target=None):
        binary.extend(b"\0" * (-len(binary) % 4))
        record = {"buffer": 0, "byteOffset": len(binary), "byteLength": len(raw)}
        if target:
            record["target"] = target
        views.append(record)
        binary.extend(raw)
        return len(views) - 1

    def acc(data, target=None, component=5126, bounds=False):
        a = np.ascontiguousarray(
            data, {5126: "<f4", 5121: "u1", 5125: "<u4"}[component]
        )
        width = a.size // len(a)
        item = {
            "bufferView": view(a.tobytes(), target),
            "componentType": component,
            "type": {1: "SCALAR", 2: "VEC2", 3: "VEC3", 4: "VEC4", 16: "MAT4"}[width],
            "count": len(a),
        }
        if bounds:
            cols = a.reshape(-1, width)
            item.update(min=cols.min(0).tolist(), max=cols.max(0).tolist())
        accessors.append(item)
        return len(accessors) - 1

    ids = {name: i for i, name in enumerate(names)}
    vertices = np.vstack([v for _, v, _ in blocks])
    joints = np.zeros((len(vertices), 4), dtype="u1")
    weights = np.zeros_like(joints, dtype="<f4")
    weights[:, 0] = 1
    index_blocks = []
    offset = 0
    for name, v, f in blocks:
        assert 0 <= f.min() and f.max() < len(v)
        joints[offset : offset + len(v), 0] = ids[name]
        index_blocks.append(f + offset)
        offset += len(v)
    primitive = {
        "material": 0,
        "indices": acc(np.vstack(index_blocks).ravel(), 34963, component=5125),
        "attributes": {
            "POSITION": acc(vertices[:, :3], 34962, bounds=True),
            "NORMAL": acc(vertices[:, 3:6], 34962),
            "TEXCOORD_0": acc(vertices[:, 6:8], 34962),
            "TANGENT": acc(vertices[:, 8:12], 34962),
            "JOINTS_0": acc(joints, 34962, component=5121),
            "WEIGHTS_0": acc(weights, 34962),
        },
    }
    # glTF stores matrices column-major. Joint IDs are also node indices.
    skin = {
        "skeleton": 0,
        "joints": list(range(len(names))),
        "inverseBindMatrices": acc(np.linalg.inv(bind).swapaxes(1, 2)),
    }
    nodes = [{"name": name} for name in names]
    for i, parent in enumerate(parents[1:], 1):
        nodes[parent].setdefault("children", []).append(i)
    nodes.append({"name": label, "mesh": 0, "skin": 0})
    rest = local_tracks(bind, bind[None], parents)
    for path, d in rest.items():
        for i, node in enumerate(nodes[:-1]):
            node[path] = d[0, i].tolist()
    animations = encode(
        lambda a: acc(a, bounds=a.shape[1] == 1), names, parents, bind, clips, fps
    )
    gltf = {
        "asset": {"version": "2.0", "generator": "Mechanical rigid skin"},
        "scene": 0,
        "scenes": [{"name": label, "nodes": [0, len(names)]}],
        "nodes": nodes,
        "skins": [skin],
        "meshes": [{"name": label, "primitives": [primitive]}],
        "animations": animations,
        "materials": doc["materials"],
        "textures": doc["textures"],
        "images": [
            {**im, "bufferView": view(raw)}
            for im, raw in zip(doc["images"], images, strict=True)
        ],
        "bufferViews": views,
        "accessors": accessors,
        "buffers": [{"byteLength": len(binary)}],
    }
    binary.extend(b"\0" * (-len(binary) % 4))
    raw = json.dumps(gltf, separators=(",", ":"), allow_nan=False).encode()
    raw += b" " * (-len(raw) % 4)
    with filename.open("wb") as fp:
        fp.write(
            struct.pack(
                "<4sIII4s", b"glTF", 2, 28 + len(raw) + len(binary), len(raw), b"JSON"
            )
        )
        fp.write(raw)
        fp.write(struct.pack("<I4s", len(binary), b"BIN\0"))
        fp.write(binary)
    return filename
