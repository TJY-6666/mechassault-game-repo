"""Bake geometry-aware wear onto the RGB PBR maps of an existing Motion GLB.

Usage: python tools/refine/surface/bake.py art/Ymir/Motion/Ymir-Motion-LOD0.glb OUTPUT
Requires C++17 with OpenMP, NumPy, SciPy and Pillow. No source files are modified.
"""

import argparse
import ctypes as ct
import io
import json
import struct
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

# Measured bore radius and maximum coated length. Plane pairs correspond to
# the rotating waist and tower seats. All sizes are thousandths of a GLB unit.
RECESSES = {
    "Ymir LOD0": (
        {"MuzzleHigh": (16.6, 33), "MuzzleLow": (27.4, 196), "MuzzleTower": (36, 154)},
        (7.08, 34.08, 315.85, 317, -181, -90),
    ),
    "Ragnarok LOD0": (
        {
            "MuzzleHigh": (15.45, 92),
            "MuzzleLow": (24.25, 154),
            "MuzzleTower": (36, 121),
        },
        (7.0, 34.0, 315.88, 317.08, -185, -96),
    ),
}


def sockets(doc, material):
    """Transform the port axes from socket space to the undeformed mesh."""
    if material not in RECESSES:
        return None
    spec, seats = RECESSES[material]
    bores = []

    def walk(index, parent):
        n = doc["nodes"][index]
        if "matrix" in n:
            local = np.array(n["matrix"]).reshape(4, 4).T
        else:
            local = np.eye(4)
            q = Rotation.from_quat(n.get("rotation", [0, 0, 0, 1]))
            local[:3, :3] = q.as_matrix() * n.get("scale", [1, 1, 1])
            local[:3, 3] = n.get("translation", [0, 0, 0])
        world = parent @ local
        name = n.get("name", "")
        kind = name.removeprefix("Socket.").split(".")[0]
        if name.startswith("Socket.") and kind in spec:
            # The two rigs use axial forward offsets and a tilted shoulder port.
            # Quantize the measured frames to remove exporter float jitter.
            centre = np.round(1000 * world[:3, 3], 2)
            axis = world[:3, 2]
            if abs(axis[0]) > 1e-5 or axis[2] < 0.9:
                raise ValueError(f"Check socket direction on {name}")
            pitch = np.deg2rad(round(np.rad2deg(np.arctan2(axis[1], axis[2])), 1))
            bores.append([*centre, 0, np.sin(pitch), np.cos(pitch), *spec[kind]])
        for child in n.get("children", []):
            walk(child, world)

    for node in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        walk(node, np.eye(4))
    if len(bores) != 5:
        raise ValueError(f"Expected five socket transforms for {material}")
    return np.array(bores, dtype="f"), np.array(seats, dtype="f")


def load(path):
    glb = path.read_bytes()
    magic, version, size, length, tag = struct.unpack_from("<4sIII4s", glb)
    if (magic, version, size, tag) != (b"glTF", 2, len(glb), b"JSON"):
        raise ValueError("Expected a GLB 2.0 file")
    doc = json.loads(glb[20 : 20 + length])

    def view(i):
        info = doc["bufferViews"][i]
        offset = 28 + length + info.get("byteOffset", 0)
        return memoryview(glb)[offset : offset + info["byteLength"]]

    def get(index):
        acc = doc["accessors"][index]
        bv = doc["bufferViews"][acc["bufferView"]]
        kind = {5125: "<u4", 5123: "<u2", 5126: "<f4"}[acc["componentType"]]
        n = {"SCALAR": 1, "VEC3": 3, "VEC2": 2, "VEC4": 4}[acc["type"]]
        unit = np.dtype(kind).itemsize
        return np.ndarray(
            (acc["count"], n),
            dtype=kind,
            buffer=view(acc["bufferView"]),
            offset=acc.get("byteOffset", 0),
            strides=(bv.get("byteStride", unit * n), unit),
        )

    (mesh,) = doc["meshes"]
    (prim,) = mesh["primitives"]
    mat = doc["materials"][prim["material"]]
    pbr = mat["pbrMetallicRoughness"]
    ids, maps = [], []
    for t in (
        pbr["baseColorTexture"],
        pbr["metallicRoughnessTexture"],
        mat["normalTexture"],
    ):
        src = doc["textures"][t["index"]]["source"]
        im = Image.open(io.BytesIO(view(doc["images"][src]["bufferView"])))
        if im.mode != "RGB" or im.size != (4096, 4096) or t.get("texCoord", 0):
            raise ValueError("Requires the 4096 RGB atlas on UV0")
        maps.append(np.array(im))
        ids.append(src)
    attrs = prim["attributes"]
    pos, norm, uv, tan = (
        get(attrs[k]) for k in ("POSITION", "NORMAL", "TEXCOORD_0", "TANGENT")
    )
    if np.ptp(pos[:, 1]) < 1e-6 or len(ids) != len(set(ids)):
        raise ValueError("Missing object height or aliased PBR images")
    # Normalized bind space. One unit is one thousandth of the hull height.
    points = (pos - (pos.max(0) + pos.min(0)) / 2) * (1000 / np.ptp(pos[:, 1]))
    faces = np.ascontiguousarray(get(prim["indices"]).reshape(-1, 3), dtype="i")
    verts = np.ascontiguousarray(np.column_stack((points, norm, uv, tan)), dtype="f")
    if verts.shape[1] != 12 or not np.isfinite(verts).all():
        raise ValueError("Invalid vertex format or coordinates")
    if faces.min() < 0 or faces.max() >= len(verts) or prim.get("mode", 4) != 4:
        raise ValueError("Invalid triangle indices")
    if uv.min() < -0.001 or uv.max() > 1.001:
        raise ValueError("UVs must be packed in one tile")
    # Keep the origin and scale so model-specific contact planes are evaluated
    # in the exact same bind frame as the added rigid parts.
    transform = np.array(
        [*((pos.max(0) + pos.min(0)) * 500), np.ptp(pos[:, 1])], dtype="f"
    )
    material = mat.get("name")
    return verts, faces, maps, ids, material, transform, sockets(doc, material)


def creases(verts, faces):
    """Sample signed dihedral edges after welding splits caused by UVs/tangents."""
    p, inverse = np.unique(verts[:, :3], axis=0, return_inverse=True)
    tri = inverse.ravel()[faces]
    sides = np.concatenate([np.roll(tri, i, axis=1) for i in range(3)])
    keys = np.sort(sides[:, :2], axis=1)
    _, first, reverse, count = np.unique(
        keys, axis=0, return_index=True, return_inverse=True, return_counts=True
    )
    twin = np.zeros_like(first)
    np.maximum.at(twin, reverse.ravel(), np.arange(len(sides)))
    valid = count == 2
    a, b, c = p[sides[first[valid]]].transpose(1, 0, 2)
    d = p[sides[twin[valid], 2]]

    def unit(v):
        return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-8)

    n1 = unit(np.cross(b - a, c - a))
    n2 = unit(np.cross(a - b, d - b))
    cosine = np.einsum("ij,ij->i", n1, n2)
    angle = np.arccos(np.clip(cosine, -1, 1))
    sign = np.sign(np.einsum("ij,ij->i", a - d, n1))
    keep = (angle > np.deg2rad(18)) & (angle < np.deg2rad(167))
    a, b = a[keep], b[keep]
    strength = np.clip((angle[keep] - np.deg2rad(18)) / 0.84, 0, 1) ** 0.7 * sign[keep]
    steps = np.maximum(np.ceil(np.linalg.norm(b - a, axis=1) * 2).astype(int), 1)
    which = np.repeat(np.arange(len(a)), steps)
    start = np.cumsum(steps) - steps
    u = ((np.arange(len(which)) - start[which] + 0.5) / steps[which])[:, None]
    return (a[which] * (1 - u) + b[which] * u).astype("f"), strength[which]


def edges(verts, faces, surface, mask):
    # Object-space queries cross UV seams, including at hard normal splits.
    points, bend = creases(verts, faces)
    fields = np.zeros((*mask.shape, 2), dtype="f")
    for sign, width, target in ((1, 2.3, 0), (-1, 4.5, 1)):
        sel = sign * bend > 0
        strength = np.append(np.abs(bend[sel]), 0)
        tree = cKDTree(points[sel])
        for i in range(0, len(mask), 128):
            s = slice(i, i + 128)
            valid = mask[s] != 0
            dist, idx = tree.query(
                surface[s, :, :3][valid], distance_upper_bound=width, workers=2
            )
            fields[s, :, target][valid] = (
                np.maximum(0, 1 - dist / width) * strength[idx]
            )
    return fields


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    dest = args.output
    dest.mkdir(parents=True, exist_ok=True)
    verts, faces, maps, ids, material, transform, profile = load(args.source)
    paths = [dest / f"{i}{ext}" for i, ext in zip(ids, (".jpg", ".png", ".png"))]
    if any(path.exists() for path in paths):
        raise FileExistsError("Choose an empty output directory for this bake")
    n = len(maps[0])
    surface = np.empty((n, n, 10), dtype="f")
    mask = np.zeros((n, n), dtype="B")
    with TemporaryDirectory(dir=dest) as tmp:
        lib = Path(tmp) / "pass.so"
        subprocess.run(
            [
                "g++",
                "-O3",
                "-std=c++17",
                "-shared",
                "-fPIC",
                "-fopenmp",
                str(Path(__file__).with_name("finish.cpp")),
                "-o",
                str(lib),
            ],
            check=True,
        )
        native = ct.CDLL(str(lib))
        ptr = ct.c_void_p

        def raw(*arrays):
            for x in arrays:
                assert x.flags.c_contiguous
                yield ptr(x.ctypes.data)

        native.raster.argtypes = [ct.c_int, ct.c_int, ptr, ptr, ptr, ptr]
        native.shade.argtypes = [ct.c_int, ct.c_int] + [ptr] * 6
        native.raster.restype = native.shade.restype = None
        native.raster(n, len(faces), *raw(verts, faces, surface, mask))
        print(f"{mask.mean():.2%} of texels covered", flush=True)
        if mask.mean() < 0.25:
            raise ValueError("Insufficient UV coverage")
        curvature = edges(verts, faces, surface, mask)
        print("Edge fields baked", flush=True)
        native.shade(
            n, material == "Ragnarok LOD0", *raw(surface, mask, curvature, *maps)
        )
        if profile:
            ports, seats = profile
            native.recess.argtypes = [ct.c_int, ct.c_int] + [ptr] * 7
            native.recess.restype = None
            native.recess(
                n, len(ports), *raw(surface, mask, transform, ports, seats, *maps[:2])
            )
            print(f"{material} bore and contact masks baked", flush=True)
        del surface, curvature
        # Duplicate the nearest occupied texel into padding, as in the LOD bake.
        nearest = distance_transform_edt(
            mask == 0, return_distances=False, return_indices=True
        )
        for j, path in enumerate(paths):
            result = Image.fromarray(maps[j][nearest[0], nearest[1]])
            if j:
                result.save(path, compress_level=3)
            else:
                result.save(path, quality=97, subsampling=0)
            print(path, path.stat().st_size, flush=True)


if __name__ == "__main__":
    main()
