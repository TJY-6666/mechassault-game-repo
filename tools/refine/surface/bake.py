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


def axial_depth(local):
    """Earlier Motion assets lack a per-opening depth report. Check five rays."""
    a, b, c = local.transpose(1, 0, 2)
    u, v = b - a, c - a
    det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    ok = abs(det) > 1e-8
    divisor = np.where(ok, det, 1)
    depths = []
    for x, y in ((0, 0), (1.5, 0), (-1.5, 0), (0, 1.5), (0, -1.5)):
        dx, dy = x - a[:, 0], y - a[:, 1]
        s = (dx * v[:, 1] - dy * v[:, 0]) / divisor
        t = (dy * u[:, 0] - dx * u[:, 1]) / divisor
        hit = ok & (s >= 0) & (t >= 0) & (s + t <= 1)
        if not hit.any():
            return None
        depths.append(-(a[:, 2] + s * u[:, 2] + t * v[:, 2])[hit].max())
    if min(depths) < 5 or max(depths) > 165 or max(depths) > 2 * min(depths):
        return None
    return min(depths)


def aperture(tri, world, depth, inset=0):
    """Measure the first wall on 24 radial rays, partway into a known socket."""
    origin = world[:3, 3] * 1000
    frame = world[:3, :3]
    frame = frame / np.linalg.norm(frame, axis=0)
    # Restrict the section to triangles near this assembly before projecting.
    local = (tri - origin) @ frame
    local = local[(abs(local[:, :, :2]).max(2).min(1) < 68)]
    if depth is None:
        depth = axial_depth(local)
        if depth is None:
            return None
    level = -inset - min(8, (depth - inset) * 0.34)
    section = local[(local[:, :, 2].min(1) <= level) & (local[:, :, 2].max(1) > level)]
    if not len(section):
        return None
    opposite = np.roll(section, 1, axis=1)
    crossing = (section[:, :, 2] > level) != (opposite[:, :, 2] > level)
    a, b = section[crossing], opposite[crossing]
    t = (level - a[:, 2]) / (b[:, 2] - a[:, 2])
    segments = (a[:, :2] + (b[:, :2] - a[:, :2]) * t[:, None]).reshape(-1, 2, 2)
    # For a complete rim, every ray must hit a wall and the socket has
    # to lie near the centre. Skip unverified or strongly asymmetric pockets.
    angles = (np.arange(24) + 0.5) * np.pi / 12
    directions = np.stack((np.cos(angles), np.sin(angles)))
    perp = np.stack((-directions[1], directions[0]))
    x, y = segments @ directions, segments @ perp
    hit = (y[:, 0] > 0) != (y[:, 1] > 0)
    frac = y[:, 0] / np.where(hit, y[:, 0] - y[:, 1], 1)
    r = x[:, 0] + frac * (x[:, 1] - x[:, 0])
    radii = np.where(hit & (r > 0), r, np.inf).min(0)
    if not np.all(np.isfinite(radii)):
        return None
    low, radius, high = np.percentile(radii, [5, 65, 95])
    if low < 2 or high > 48 or high > 1.8 * low:
        return None
    return [*origin, *frame[:, 2], radius, depth + max(4.5, 0.18 * depth)]


def waist_planes(tri, pivot):
    """Find broad opposing planar cuts above and below the waist bearing."""
    if pivot is None:
        return None
    p = tri - pivot
    a, b, c = p.transpose(1, 0, 2)
    normal = np.cross(b - a, c - a)
    area = abs(normal[:, 1]) * 0.5
    mid = p.mean(1)
    flat = (np.ptp(p[:, :, 1], axis=1) < 0.14) & (
        np.linalg.norm(mid[:, [0, 2]], axis=1) < 120
    )
    cuts = []
    for side in (-1, 1):
        sel = (
            flat
            & (mid[:, 1] * side > 4)
            & (mid[:, 1] * side < 30)
            & (normal[:, 1] * side < 0)
        )
        y = mid[sel, 1]
        if area[sel].sum() < 1000:
            return None
        labels = np.rint(y).astype(int) + 32
        best = np.bincount(labels, weights=area[sel]).argmax()
        if area[sel][labels == best].sum() < 1000:
            return None
        cuts.append(
            pivot[1] + np.average(y[labels == best], weights=area[sel][labels == best])
        )
    if abs(sum(cuts) - 2 * pivot[1]) > 1:
        return None
    return [*cuts, *pivot[[0, 2]]]


def sockets(doc, material, path, pos, faces):
    """Transform the port axes from socket space to the undeformed mesh."""
    spec, seats = RECESSES.get(material, ({}, None))
    bores = []
    depths = {}
    tri = None
    bearing = []
    if not spec:
        tri = pos[faces] * 1000
        measurements = path.parent.parent / "GameReady" / "apertures.json"
        if measurements.is_file():
            depths = json.loads(measurements.read_text()).get("LOD0", {})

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
        label = name.removeprefix("Socket.")
        if name == "Turntable":
            bearing.append(world[:3, 3] * 1000)
        # Ignore non-firing attachment markers such as cameras and thrusters.
        legacy = not depths and label.startswith(("Muzzle", "Ring", "Hex"))
        if not spec and name.startswith("Socket.") and (legacy or label in depths):
            depth = None if legacy else depths[label] * 1000
            # Belial's launcher sockets sit on the projecting bezel, 10 units
            # in front of the actual six holes in its recessed face.
            inset = 10 if material == "Belial LOD0" and label.startswith("Bank") else 0
            row = aperture(tri, world, depth, inset)
            if row is None:
                print(f"Uncertain rim {label}, kept original lining")
            else:
                # Mad Cat's launch tubes end in painted red inserts. Stop the
                # lining fade at the shallowest measured point on each face.
                if material == "Mad Cat LOD0" and label.startswith("Bank"):
                    row[-1] = depth
                print(f"{label} radius {row[-2]:.2f} coated length {row[-1]:.2f}")
                bores.append(row)
        elif name.startswith("Socket.") and kind in spec:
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
    if not spec:
        waist = waist_planes(tri, bearing[0]) if bearing else None
        if not bores and not waist:
            print("No verified seat or opening. Keeping only surface wear.")
            return None
        if waist:
            print("Measured waist planes", np.round(waist[:2], 2))
        seats = [*(waist or [0, 0, 0, 0]), 0, 0]
    if spec and len(bores) != 5:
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
    return (
        verts,
        faces,
        maps,
        ids,
        material,
        transform,
        sockets(doc, material, path, pos, faces),
    )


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
            n,
            {"Ymir LOD0": 0, "Ragnarok LOD0": 1}.get(material, 2),
            *raw(surface, mask, curvature, *maps),
        )
        if profile:
            ports, seats = profile
            native.recess.argtypes = [ct.c_int, ct.c_int, ct.c_int] + [ptr] * 7
            native.recess.restype = None
            native.recess(
                n,
                len(ports),
                material not in RECESSES,
                *raw(surface, mask, transform, ports, seats, *maps[:2]),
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
