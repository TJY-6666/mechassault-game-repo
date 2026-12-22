"""Coordinate system follows the approved GLB (+Y up, +Z forward)."""

import hashlib
import json
import struct
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "art/Uller/GameReady"
CACHE = ROOT / "tmp/uller-lod"
CACHE.mkdir(parents=True, exist_ok=True)
MASTER = ROOT / "art/Uller/Mechanical/Uller-Mechanical.glb"
RES = [4096, 2048, 1024, 512]


def open_glb(path):
    data = path.read_bytes()
    if path == MASTER:
        assert (
            hashlib.sha256(data).hexdigest()
            == "6671611218eeaeb546e2d1db4d8e086f54472d9737c51683b323829fbe0b5a73"
        )
    n = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20 : 20 + n])

    def buf(i):
        v = doc["bufferViews"][i]
        offset = n + 28 + v.get("byteOffset", 0)
        return memoryview(data)[offset : offset + v["byteLength"]]

    def accessor(i):
        a = doc["accessors"][i]
        return np.frombuffer(
            buf(a["bufferView"]),
            {5126: "<f4", 5123: "<u2", 5125: "<u4", 5121: "u1"}[a["componentType"]],
            offset=a.get("byteOffset", 0),
        ).reshape(a["count"], -1)

    return doc, buf, accessor


doc, buf, accessor = open_glb(MASTER)
nodes = {n["name"]: n for n in doc["nodes"]}
parent = {
    doc["nodes"][c]["name"]: k for k, n in nodes.items() for c in n.get("children", [])
}


def world(k):
    return np.array(nodes[k].get("translation", [0] * 3)) + (
        world(parent[k]) if k in parent else 0
    )


def load(k):
    v = []
    f = []
    tags = []
    start = 0
    for pr in doc["meshes"][nodes[k]["mesh"]]["primitives"]:
        a = pr["attributes"]
        p = accessor(a["POSITION"])
        uv = (
            accessor(a["TEXCOORD_0"])
            if "TEXCOORD_0" in a
            else np.zeros((len(p), 2), "f")
        )
        v.append(np.column_stack([p, accessor(a["NORMAL"]), uv]))
        ids = accessor(pr["indices"]).astype("i").reshape(-1, 3)
        f.append(ids + start)
        start += len(p)
        tags.append(np.full(len(ids), pr["material"], "i"))
    return np.vstack(v), np.vstack(f), np.concatenate(tags)


def welded(k):
    v, f, _ = load(k)
    p, ix = np.unique(v[:, :3], axis=0, return_inverse=True)
    return p, ix.ravel()[f].astype("i")


if __name__ == "__main__":
    for k in nodes:
        p, f = welded(k)
        print(k, len(f), len(p), np.round(np.ptp(p, axis=0) * 1000, 1))
    print(doc["materials"])
