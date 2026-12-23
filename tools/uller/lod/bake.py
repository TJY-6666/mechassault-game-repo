"""Transfer the mechanical source material and normals onto each LOD independently."""

import ctypes
import io
import sys
import time

from PIL import Image
from scipy.ndimage import distance_transform_edt
from source import CACHE, RES, buf, doc, load, nodes, np

lib = ctypes.CDLL(str(CACHE / "bake.so"))
ptr = ctypes.c_void_p
integer = ctypes.c_int
lib.bake.argtypes = [
    ptr,
    integer,
    ptr,
    integer,
    ptr,
    ptr,
    ptr,
    ptr,
    ptr,
    integer,
    ptr,
    ptr,
    integer,
    integer,
    ptr,
]
lib.bake.restype = None
tex = [
    np.asarray(Image.open(io.BytesIO(buf(im["bufferView"]))).convert("RGB"))
    for im in doc["images"]
]
assert all(t.shape == (8192, 8192, 3) for t in tex)


def color(m):
    p = m["pbrMetallicRoughness"]
    c = np.array(p.get("baseColorFactor", [1] * 4)[:3])
    return [
        *np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055),
        p.get("roughnessFactor", 1),
        p.get("metallicFactor", 1),
    ]


materials = (np.array([color(m) for m in doc["materials"]]) * 255).astype("f")


def addr(a):
    assert a.flags.c_contiguous
    return a.ctypes.data


def bake(level):
    start = time.time()
    res = RES[level]
    scale = 2 if level < 3 else 4
    size = res * scale
    pixels = np.zeros((size, size, 10), "f")
    for name in nodes:
        if level >= 2 and name.startswith("Bolt"):
            continue
        v, f, tag = load(name)
        mesh = np.load(CACHE / f"uv{name}-{level}.npz")
        low, tri = mesh["v"], mesh["f"]
        file = CACHE / f"ao-{name}.npy"
        rays = 0 if file.exists() else 16
        ao = np.empty(len(v), "f") if rays else np.load(file)
        lib.bake(
            addr(v),
            len(v),
            addr(f),
            len(f),
            addr(tag),
            addr(materials),
            addr(tex[0]),
            addr(tex[1]),
            addr(ao),
            rays,
            addr(low),
            addr(tri),
            len(tri),
            size,
            addr(pixels),
        )
        if rays:
            np.save(file, ao)
        print(level, name, round(time.time() - start, 1), flush=True)
    raw = pixels.reshape(res, scale, res, scale, 10).sum(3).sum(1)
    del pixels
    mask = raw[:, :, 9] > 0
    print("coverage", level, mask.mean(), flush=True)
    raw /= np.maximum(raw[:, :, 9:], 1)
    raw[:, :, 6:9] /= np.maximum(
        1.0e-8, np.linalg.norm(raw[:, :, 6:9], axis=-1, keepdims=True)
    )
    raw[:, :, 6:9] = 127.5 * (1 + raw[:, :, 6:9])
    # Fill the whole gutter with the closest covered texel, including UV island corners.
    nearest = distance_transform_edt(~mask, return_distances=False, return_indices=True)
    raw = np.clip(np.rint(raw), 0, 255).astype("B")
    raw = raw[nearest[0], nearest[1]]
    for i, name in enumerate(["BaseColor", "ORM", "Normal"]):
        image = Image.fromarray(raw[:, :, i * 3 : i * 3 + 3])
        if i == 0:
            image.save(CACHE / f"{name}{level}.jpg", quality=96, subsampling=0)
        else:
            image.save(CACHE / f"{name}{level}.png", compress_level=3)
    print("baked", level, round(time.time() - start, 1), flush=True)


if __name__ == "__main__":
    for level in map(int, sys.argv[1:]):
        bake(level)
