"""Audit the downloaded Uller GLB. Exact positions are grouped only for topology statistics."""

import hashlib
import json
import struct
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

source = Path(__file__).resolve().parents[2] / "art/Uller/Hi3D/Uller-Hi3D.glb"
data = source.read_bytes()
assert (
    hashlib.sha256(data).hexdigest()
    == "c0b510efa9d31e61fdf568d88a2ceb88627a6c5f897eaa2e297b9565602f9a0c"
)
magic, version, length, n, kind = struct.unpack_from("<4sIII4s", data)
assert (magic, version, length, kind) == (b"glTF", 2, len(data), b"JSON")
doc = json.loads(data[20 : 20 + n])


def buf(i):
    v = doc["bufferViews"][i]
    off = 28 + n + v["byteOffset"]
    return memoryview(data)[off : off + v["byteLength"]]


(prim,) = doc["meshes"][0]["primitives"]


def read(i, dtype, k):
    a = doc["accessors"][i]
    return np.frombuffer(buf(a["bufferView"]), dtype=dtype).reshape(-1, k)


idx = read(prim["indices"], "<u4", 3)
xyz = read(prim["attributes"]["POSITION"], "<f4", 3)
uv = read(prim["attributes"]["TEXCOORD_0"], "<f4", 2)
assert (
    np.isfinite(xyz).all() and np.isfinite(uv).all() and idx.max() < len(xyz) == len(uv)
)
print(
    "raw vertices / triangles / unused",
    len(xyz),
    len(idx),
    len(xyz) - np.unique(idx).size,
)
points, unique, inv = np.unique(xyz, return_index=True, return_inverse=True, axis=0)
f = inv.ravel()[idx].astype("int64")
p = points[f].astype(float)
s = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
a = np.linalg.norm(s, axis=1)
print("exact positions / zero area faces", len(points), np.count_nonzero(a == 0))
print("duplicate faces", len(f) - len(np.unique(np.sort(f, axis=1), axis=0)))
print("bounds xyz", points.min(0), points.max(0))
print("signed volume", np.einsum("ij,ij->i", p[:, 0], s).sum() / 6)
for side, valid in [("right", points[:, 0] < 0), ("left", points[:, 0] > 0)]:
    print(
        side,
        "lowest foot Y / foremost arm XYZ",
        points[valid, 1].min(),
        points[valid][points[valid, 2].argmax()],
    )
e = f.ravel()
b = f[:, [1, 2, 0]].ravel()
keys = np.minimum(e, b) * len(points) + np.maximum(e, b)
order = keys.argsort()
starts = np.r_[0, np.flatnonzero(np.diff(keys[order])) + 1]
counts = np.diff(np.r_[starts, len(order)])
pairs = starts[counts == 2]
flip = e[order[pairs]] == e[order[pairs + 1]]
print(
    "edges / boundary / >2 / same direction",
    len(counts),
    sum(counts == 1),
    sum(counts > 2),
    sum(flip),
)


def comps(i, j, n):
    return connected_components(
        coo_matrix((np.ones(len(i), np.uint8), (i, j)), shape=(n, n)), directed=False
    )


nc, labels = comps(e, b, len(points))
print(
    "connected by position",
    nc,
    "face counts",
    np.sort(np.bincount(labels[f[:, 0]]))[::-1][:20],
)
print(
    "connected by paired edges",
    comps(order[pairs] // 3, order[pairs + 1] // 3, len(f))[0],
)
print("Euler", len(points) - len(counts) + len(f))
print("UV range", uv.min(0), uv.max(0))
tri = uv[idx].astype(float)
u, v = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
signed = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
print(
    "UV zero area, sign counts, area sum",
    sum(signed == 0),
    sum(signed < 0),
    sum(signed > 0),
    abs(signed).sum() / 2,
)
# Ratio of singular values of the UV-to-surface linear map, invariant to rotation/scale.
x, y = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]
jac = (x * v[:, 1, None] - y * u[:, 1, None]) ** 2 + (
    y * u[:, 0, None] - x * v[:, 0, None]
) ** 2
q = jac.sum(1) / np.maximum(2 * a * abs(signed), 1e-30)
ratio = q + np.sqrt(np.maximum(q * q - 1, 0))
print("UV anisotropy median/p95/p99/max", np.percentile(ratio, [50, 95, 99, 100]))
print(
    "fraction of surface above 2:1 / 4:1",
    a[ratio > 2].sum() / a.sum(),
    a[ratio > 4].sum() / a.sum(),
)
for image in doc["images"]:
    print("packed texture", hashlib.sha256(buf(image["bufferView"])).hexdigest())


# Count disconnected fans of triangles at coincident positions.
def next_corner(c):
    return c - c % 3 + (c + 1) % 3


i, j = order[pairs], order[pairs + 1]
fans, fan = comps(np.r_[i, j], np.r_[next_corner(j), next_corner(i)], len(e))
print("extra vertex fans", fans - len(points))
volumes = np.einsum("ij,ij->i", p[:, 0], s) / 6
for k in range(nc):
    part = points[labels == k]
    print(
        "component",
        k,
        "vertices",
        len(part),
        "bounds",
        part.min(0),
        part.max(0),
        "volume",
        volumes[labels[f[:, 0]] == k].sum(),
    )
# Cast horizontal rays from the two small shells against the main body.
# In a closed mesh an odd crossing count means the origin lies inside.
main = np.bincount(labels).argmax()
outer = labels[f[:, 0]] == main
tree = cKDTree(points[labels == main])
for k in range(nc):
    if k == main:
        continue
    part = points[labels == k]
    origin = part[0]
    candidates = outer.copy()
    for axis in [1, 2]:
        candidates &= (p[:, :, axis].min(1) <= origin[axis]) & (
            p[:, :, axis].max(1) >= origin[axis]
        )
    t = p[candidates] - origin
    q0, q1, q2 = t[:, 0], t[:, 1], t[:, 2]

    def yz(l, r):
        return l[:, 1] * r[:, 2] - l[:, 2] * r[:, 1]

    weights = np.column_stack((yz(q1, q2), yz(q2, q0), yz(q0, q1)))
    hits = (weights.min(1) > 0) | (weights.max(1) < 0)
    xhit = (t[hits, :, 0] * weights[hits]).sum(1) / weights[hits].sum(1)
    print(
        "shell",
        k,
        "inside main",
        bool(sum(xhit > 0) % 2),
        "nearest vertex gap",
        tree.query(part)[0].min(),
    )

# All UV triangles are consistently oriented. Shared triangle edges cancel,
# so a scan of the UV island boundaries counts coverage at texel centers.
assert (signed < 0).all()
resolution = 8192
corners = idx.ravel()
seam = (corners[i] != corners[next_corner(j)]) | (corners[j] != corners[next_corner(i)])
edge = np.r_[i[seam], j[seam]]
start = uv[corners[edge]].astype(float) * resolution
end = uv[corners[next_corner(edge)]].astype(float) * resolution
delta = np.zeros((resolution, resolution + 1), dtype=np.int16)
for (x0, y0), (x1, y1) in zip(start, end):
    lo, hi = sorted([int(np.ceil(y0 - 0.5)), int(np.ceil(y1 - 0.5))])
    if lo == hi:
        continue
    rows = np.arange(lo, hi)
    col = np.ceil(x0 + (rows + 0.5 - y0) * (x1 - x0) / (y1 - y0) - 0.5).astype(int)
    delta[rows, col] += 1 if y1 > y0 else -1
np.cumsum(delta, axis=1, out=delta)
assert not delta[:, -1].any() and delta.min() >= 0
print(
    "UV texels covered / overlapped / max layers",
    np.count_nonzero(delta),
    np.count_nonzero(delta > 1),
    delta.max(),
)
