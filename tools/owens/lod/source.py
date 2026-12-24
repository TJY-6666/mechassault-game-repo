"""Load the static Owens master for the shared Uller LOD kernels, in GLB space."""

import json
import sys
from functools import cache
from hashlib import sha256
from pathlib import Path

import numpy as np

sys.path.insert(1, str(Path(__file__).resolve().parents[1]))
from variant import MODEL, MOUNTED, PARENTS, ROOT, SLUG

SHARED = ROOT / "tools/uller/lod"
# Shared kernels import their model adapter as 'source'. Keep this directory first.
sys.path[1:1] = [str(SHARED), str(ROOT / "tools")]
sys.dont_write_bytecode = True
from hi3d.inspect_glb import accessor, textures, unpack

BASE = ROOT / "art" / MODEL
MASTER = BASE / "Mechanical" / f"{MODEL}-Mechanical.glb"
OUT = BASE / "GameReady"
RES = (4096, 2048, 1024, 512)
FIXED = {
    "ShoulderAxle",
    "HipAxle",
    "KneeAxle",
    "AnkleAxle",
    "UpperPin",
    "LowerPin",
    "Turntable",
}
MOVING = {
    "Shoulder",
    "Pod",
    "RingLow",
    "RingMiddle",
    "RingHigh",
    "HexLow",
    "HexHigh",
    "Thigh",
    "Shin",
    "Foot",
    "Cylinder",
    "Piston",
}
EXPECTED = {"Pelvis", "Chassis", "Roof", "Turntable"} | {
    k + side for side in (".L", ".R") for k in (FIXED | MOVING) - {"Turntable"}
}


if PARENTS:
    FIXED = MOUNTED
    EXPECTED = set(PARENTS)


def open_glb(path):
    raw = path.read_bytes()
    data, views = unpack(raw)

    def read(index):
        a = data["accessors"][index]
        if a["type"] != "VEC4":
            return accessor(data, views, index, a["type"])
        # Only our tightly packed tangent accessors use VEC4.
        view = views[a["bufferView"]]
        assert a["componentType"] == 5126 and not a.get("byteOffset")
        assert not a.get("normalized") and len(view) == 16 * a["count"]
        return np.frombuffer(view, dtype="<f4").reshape(-1, 4)

    return data, views.__getitem__, read


doc, buf, read = open_glb(MASTER)
SHA = sha256(MASTER.read_bytes()).hexdigest()
# A rebuilt master must never reuse the previous source's vertex AO samples.
CACHE = ROOT / f"tmp/{SLUG}-lod" / SHA[:16]
STAGING = CACHE / "output"
nodes = {n["name"]: n for n in doc["nodes"]}
parent = {
    doc["nodes"][c]["name"]: k for k, n in nodes.items() for c in n.get("children", [])
}


@cache
def world(name):
    n = nodes[name]
    assert "matrix" not in n and n.get("rotation", [0, 0, 0, 1]) == [0, 0, 0, 1]
    assert n.get("scale", [1, 1, 1]) == [1, 1, 1]
    return np.array(n.get("translation", [0, 0, 0]), float) + (
        world(parent[name]) if name in parent else 0
    )


def check_layout():
    assert set(nodes) == EXPECTED and len(nodes) == len(doc["nodes"])
    assert set(nodes) - parent.keys() == {"Pelvis"}
    assert sum(len(n.get("children", [])) for n in nodes.values()) == len(nodes) - 1
    assert all("mesh" in n for n in nodes.values())
    if PARENTS:
        assert parent == {k: v for k, v in PARENTS.items() if v is not None}
    for side in (".L", ".R"):
        for child, owner in [
            ("Cylinder", "Thigh"),
            ("Piston", "Shin"),
            ("Shin", "Thigh"),
            ("Foot", "Shin"),
            ("Pod", "Shoulder"),
            ("UpperPin", "Thigh"),
            ("LowerPin", "Shin"),
        ]:
            assert parent[child + side] == owner + side
        for child in (
            ()
            if PARENTS
            else ("RingLow", "RingMiddle", "RingHigh", "HexLow", "HexHigh")
        ):
            assert parent[child + side] == "Pod" + side
        for prefix in ("", "Ankle"):
            if prefix + "Cylinder" + side not in nodes:
                continue
            for part, pin in (("Cylinder", "UpperPin"), ("Piston", "LowerPin")):
                assert np.allclose(
                    world(prefix + part + side), world(prefix + pin + side), atol=1e-7
                )
    parts = MASTER.with_name("parts.json")
    if parts.exists():
        records = json.loads(parts.read_text())
        assert set(records) == set(nodes)
        for key, record in records.items():
            x, y, z = record["pivot"]
            assert np.allclose(world(key), [x, z, -y], atol=1e-7), key
            assert record["parent"] == parent.get(key)


def bind_textures():
    """Map by texture role, never by the order chosen by Blender's exporter."""
    images, roles = textures(doc, [buf(i) for i in range(len(doc["bufferViews"]))])
    origin = json.loads((BASE / "Hi3D/geometry.json").read_text())
    assert len(images) == 2 and all(x["size"] == [8192, 8192] for x in images)
    (index,) = [i for i, r in enumerate(roles) if "baseColorTexture" in r]
    assert sum(bool(r) for r in roles) == 1
    props = doc["materials"][index]["pbrMetallicRoughness"]
    assert props.get("baseColorFactor", [1] * 4) == [1] * 4
    assert props.get("roughnessFactor", 1) == props.get("metallicFactor", 1) == 1
    # transfer.cpp samples material 0 and expects albedo, metallic/roughness in order.
    channels = ["baseColorTexture", "metallicRoughnessTexture"]
    order = [roles[index][k] for k in channels]
    for key, i in zip(channels, order):
        source = origin["material_textures"][0][key]
        assert images[i]["sha256"] == origin["images"][source]["sha256"]
    doc["images"] = [doc["images"][i] for i in order]
    for t in doc["textures"]:
        t["source"] = order.index(t["source"])
    mats = doc["materials"]
    mats[0], mats[index] = mats[index], mats[0]
    for mesh in doc["meshes"]:
        for pr in mesh["primitives"]:
            pr["material"] = {0: index, index: 0}.get(pr["material"], pr["material"])


def load(name):
    vertices, faces, tags = [], [], []
    offset = 0
    for pr in doc["meshes"][nodes[name]["mesh"]]["primitives"]:
        assert pr.get("mode", 4) == 4
        a = pr["attributes"]
        p, n = read(a["POSITION"]), read(a["NORMAL"])
        if pr["material"] == 0:
            uv = read(a["TEXCOORD_0"])
            assert uv.min() >= 0 and uv.max() <= 1
        else:
            uv = np.zeros((len(p), 2), "f")
        f = read(pr["indices"]).reshape(-1, 3)
        assert f.max() < len(p)
        vertices.append(np.column_stack([p, n, uv]))
        faces.append(f.astype("i") + offset)
        tags.append(np.full(len(f), pr["material"], "i"))
        offset += len(p)
    return (
        np.ascontiguousarray(np.vstack(vertices), "f"),
        np.ascontiguousarray(np.vstack(faces), "i"),
        np.concatenate(tags),
    )


def welded(name):
    v, f, _ = load(name)
    p, inverse = np.unique(v[:, :3], axis=0, return_inverse=True)
    return p, inverse.ravel()[f].astype("i")


def groups():
    keep = {k: [k] for k in nodes if k.split(".")[0] not in FIXED}
    for name in nodes:
        if name not in keep:
            keep[parent[name]].append(name)
    return keep


check_layout()
bind_textures()
