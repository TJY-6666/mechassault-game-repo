"""Read tightly packed local game GLBs without changing the stored UV or texture data."""

import json
import struct
from pathlib import Path

import numpy as np


def open_glb(path):
    raw = Path(path).read_bytes()
    sig, version, size, length, kind = struct.unpack_from("<4sIII4s", raw)
    assert (sig, version, size, kind) == (b"glTF", 2, len(raw), b"JSON")
    data = json.loads(raw[20 : 20 + length])
    binary = memoryview(raw)[28 + length :]

    def buf(i):
        v = data["bufferViews"][i]
        begin = v.get("byteOffset", 0)
        assert not v.get("byteStride") and not v.get("buffer")
        return binary[begin : begin + v["byteLength"]]

    def read(i):
        v = data["accessors"][i]
        a = np.frombuffer(
            buf(v["bufferView"]),
            {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1"}[v["componentType"]],
            offset=v.get("byteOffset", 0),
        )
        return a.reshape(v["count"], -1)

    return data, buf, read


def parts(cfg, level):
    doc, buf, read = open_glb(cfg.GAME / f"LOD{level}" / f"{cfg.MODEL}-LOD{level}.glb")
    blocks = []
    for node in doc["nodes"]:
        if "mesh" not in node:
            continue
        key = node["name"]
        (pr,) = doc["meshes"][node["mesh"]]["primitives"]
        a = pr["attributes"]
        v = np.column_stack(
            [read(a[role]) for role in ("POSITION", "NORMAL", "TEXCOORD_0", "TANGENT")]
        )
        v[:, :3] += cfg.world(key)
        blocks.append((key, v, read(pr["indices"]).reshape(-1, 3).astype(int)))
    return blocks, doc, [buf(i["bufferView"]) for i in doc["images"]]
