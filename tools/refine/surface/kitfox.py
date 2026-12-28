"""Bake the rigid KitFox Walk asset without changing its geometry, UVs or clips.

python tools/refine/surface/kitfox.py art/KitFox/Walk/KitFox-Walk.glb OUTPUT
Material 0 uses UV0 for 0.jpg (sRGB), 1.png (linear ORM), and 2.png
(linear tangent-space normal). The other six materials have no UVs.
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
from PIL import Image, ImageChops
from scipy.ndimage import distance_transform_edt, gaussian_filter

SIZE = 4096


def load(source):
    glb = source.read_bytes()
    magic, version, size, length, tag = struct.unpack_from("<4sIII4s", glb)
    if (magic, version, size, tag) != (b"glTF", 2, len(glb), b"JSON"):
        raise ValueError("Expected a GLB 2.0 file")
    doc = json.loads(glb[20 : 20 + length])

    def view(i):
        info = doc["bufferViews"][i]
        offset = 28 + length + info.get("byteOffset", 0)
        return memoryview(glb)[offset : offset + info["byteLength"]]

    def read(index):
        acc = doc["accessors"][index]
        dtype = {5125: "<u4", 5123: "<u2", 5126: "<f4"}[acc["componentType"]]
        width = {"SCALAR": 1, "VEC3": 3, "VEC2": 2}[acc["type"]]
        if "byteStride" in doc["bufferViews"][acc["bufferView"]]:
            raise ValueError("Expected the original tightly packed KitFox geometry")
        return np.frombuffer(
            view(acc["bufferView"]),
            dtype=dtype,
            offset=acc.get("byteOffset", 0),
            count=acc["count"] * width,
        ).reshape(-1, width)

    pbr = doc["materials"][0]["pbrMetallicRoughness"]
    images = []
    for key in ("baseColorTexture", "metallicRoughnessTexture"):
        t = pbr[key]
        src = doc["textures"][t["index"]]["source"]
        im = Image.open(io.BytesIO(view(doc["images"][src]["bufferView"])))
        if im.mode != "RGB" or im.size != (8192, 8192) or t.get("texCoord", 0):
            raise ValueError("Expected original 8K KitFox maps on UV0")
        images.append(im)

    # Each limb is rigid. The hierarchy's pivot offsets alone recover the
    # straight, unposed machine. The initial rotations belong to the walk.
    vertices, triangles = [], []

    def visit(index, parent):
        node = doc["nodes"][index]
        pivot = parent + np.array(node.get("translation", [0, 0, 0]), dtype="f")
        if "mesh" in node:
            for prim in doc["meshes"][node["mesh"]]["primitives"]:
                if prim["material"] != 0:
                    continue
                attr = prim["attributes"]
                if set(attr) != {"POSITION", "NORMAL", "TEXCOORD_0"}:
                    raise ValueError("Unexpected attributes on the coated surface")
                v = np.zeros((doc["accessors"][attr["POSITION"]]["count"], 12), "f")
                v[:, :3] = read(attr["POSITION"]) + pivot
                v[:, 3:6] = read(attr["NORMAL"])
                v[:, 6:8] = read(attr["TEXCOORD_0"])
                f = read(prim["indices"]).reshape(-1, 3).astype("i")
                if f.min() < 0 or f.max() >= len(v) or prim.get("mode", 4) != 4:
                    raise ValueError("Expected indexed triangles")
                triangles.append(f + sum(map(len, vertices)))
                vertices.append(v)
        for child in node.get("children", []):
            visit(child, pivot)

    for root in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        visit(root, np.zeros(3, "f"))
    verts = np.concatenate(vertices)
    faces = np.concatenate(triangles)
    uv = verts[:, 6:8]
    if (
        len(vertices) != 12
        or uv.min() < 0
        or uv.max() > 1
        or not np.isfinite(verts).all()
    ):
        raise ValueError("Expected twelve textured primitives packed in one tile")
    p = verts[:, :3]
    p -= (p.max(0) + p.min(0)) * 0.5
    p *= 1000 / np.ptp(p[:, 1])
    # Bake-only UV frames for the shared procedural grain. The renderer
    # derives its tangents from UV0, so no new vertex stream is needed.
    a, b, c = faces.T
    u, v = (uv[b] - uv[a]).T
    s, t = (uv[c] - uv[a]).T
    hand = np.sign(u * t - v * s)
    tangent = ((p[b] - p[a]) * t[:, None] - (p[c] - p[a]) * v[:, None]) * hand[:, None]
    for i in (a, b, c):
        np.add.at(verts[:, 8:11], i, tangent)
        np.add.at(verts[:, 11], i, hand)
    verts[:, 8:11] /= np.maximum(
        np.linalg.norm(verts[:, 8:11], axis=1, keepdims=True), 1e-12
    )
    verts[:, 11] = np.sign(verts[:, 11])
    return verts, faces, images


def curvature(surface, mask):
    """Measure outward and inward bending across neighbouring normal samples."""
    field = np.zeros((*mask.shape, 2), "f")
    for dy, dx in ((2, 0), (0, 2), (2, 2), (2, -2)):
        for row in range(0, SIZE - dy, 128):
            end = min(row + 128, SIZE - dy)
            a = np.s_[row:end, max(0, -dx) : SIZE - max(0, dx)]
            b = np.s_[row + dy : end + dy, max(0, dx) : SIZE - max(0, -dx)]
            diff = surface[b][:, :, :6] - surface[a][:, :, :6]
            dp, dn = diff[:, :, :3], diff[:, :, 3:]
            length = np.sqrt(np.einsum("ijk,ijk->ij", dp, dp))
            bend = np.einsum("ijk,ijk->ij", dp, dn) / np.maximum(length, 0.001)
            # Reject cross-chart pairs and stretched UV slivers.
            bend *= (length < 9) & (mask[a] > 0) & (mask[b] > 0)
            for region in (a, b):
                part = field[region]
                np.maximum(part[:, :, 0], bend, out=part[:, :, 0])
                np.maximum(part[:, :, 1], -bend, out=part[:, :, 1])
    return np.clip((field - 0.09) * 1.45, 0, 1)


def finish(base, color, orm, normal, bend, mask):
    """Fine relief follows existing panel scores, exposed edges and paint losses."""
    light = np.asarray(base.convert("L"), dtype="f")
    panel = np.clip((light - gaussian_filter(light, 2)) / 56, -1, 1)
    rise, cut = bend.transpose(2, 0, 1)
    exposure = np.clip((light - 18) / 54, 0, 1) * mask
    contrast = 1 + exposure * (0.16 * rise - 0.21 * cut + 0.13 * panel)
    color[:] = np.clip(color * contrast[:, :, None], 0, 255)
    orm[:, :, 0] = np.clip(255 - 52 * cut + 19 * np.minimum(panel, 0), 0, 255)
    orm[:, :, 1] = np.clip(orm[:, :, 1] - exposure * (22 * rise + 7 * panel), 38, 239)
    # Convert a shallow height field to positive-U/V tangent space. Keep
    # directional grain from shade and the relief of chipped edges separate.
    height = exposure * (0.22 * panel + 0.10 * rise - 0.17 * cut)
    dv, du = np.gradient(gaussian_filter(height, 0.62))
    ts = normal.astype("f") / 127.5 - 1
    ts[:, :, 0] -= du
    ts[:, :, 1] -= dv
    ts /= np.linalg.norm(ts, axis=2, keepdims=True)
    normal[:] = np.rint(127.5 * (1 + ts))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    dest = args.output
    dest.mkdir(parents=True, exist_ok=True)
    if any(dest.iterdir()):
        raise FileExistsError("Choose an empty output directory")
    verts, faces, images = load(args.source)
    base, metal = (im.reduce(2) for im in images)
    color, orm = np.array(base), np.array(metal)
    normal = np.empty_like(color)
    normal[:] = (128, 128, 255)
    mask = np.zeros((SIZE, SIZE), "B")
    surface = np.zeros((SIZE, SIZE, 10), "f")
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

        native.raster.argtypes = [ct.c_int, ct.c_int] + [ptr] * 4
        native.shade.argtypes = [ct.c_int, ct.c_int] + [ptr] * 6
        native.raster.restype = native.shade.restype = None
        native.raster(SIZE, len(faces), *raw(verts, faces, surface, mask))
        print(f"{mask.mean():.2%} of texels covered", flush=True)
        if mask.mean() < 0.25:
            raise ValueError("Insufficient UV coverage")
        bend = curvature(surface, mask)
        print("Mean curvature", bend.mean(axis=(0, 1)), flush=True)
        native.shade(SIZE, 2, *raw(surface, mask, bend, color, orm, normal))
        del surface
        finish(base, color, orm, normal, bend, mask)
        # Repeat border texels into the gutter for mipmap sampling. Transfer
        # only the delta so the 8K source keeps its original fine engraving.
        y, x = distance_transform_edt(
            mask == 0, return_distances=False, return_indices=True
        )
        delta = ImageChops.subtract(Image.fromarray(color), base, offset=128)
        delta = Image.fromarray(np.asarray(delta)[y, x])
        result = ImageChops.add(
            images[0],
            delta.resize(images[0].size, Image.Resampling.BILINEAR),
            offset=-128,
        )
        result.save(dest / "0.jpg", quality=95, subsampling=0)
        # A palette keeps both data textures at 4K without JPEG artifacts.
        material = Image.fromarray(orm[y, x]).quantize(
            256, method=Image.Quantize.MEDIANCUT
        )
        material.save(dest / "1.png", compress_level=4)
        # Use a nonuniform XY grid for normals. Preserve single code-value
        # changes around flat surfaces and reconstruct Z at each grid point.
        levels = np.array(
            [
                104,
                112,
                117,
                120,
                122,
                124,
                126,
                127,
                128,
                129,
                131,
                133,
                135,
                138,
                143,
                151,
            ]
        )
        lut = np.abs(np.arange(256)[:, None] - levels).argmin(axis=1).astype("B")
        indices = lut[normal[:, :, 0]] * 16 + lut[normal[:, :, 1]]
        nx, ny = np.meshgrid(levels, levels, indexing="ij")
        nz = 127.5 + np.sqrt(127.5**2 - (nx - 127.5) ** 2 - (ny - 127.5) ** 2)
        palette = np.stack((nx, ny, np.rint(nz)), axis=2).astype("B")
        detail = Image.fromarray(indices[y, x])
        detail.putpalette(palette.tobytes())
        detail.save(dest / "2.png", compress_level=4)
        print([p.stat().st_size for p in sorted(dest.glob("[012].*"))])


if __name__ == "__main__":
    main()
