"""Cut the approved Uller surface into watertight, UV-preserving rigid shells."""

import hashlib
import json
import os
import struct
from pathlib import Path

import numpy as np
import shapely as shp
import triangle
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

root = Path(__file__).resolve().parents[2] / "art/Uller"
cache = Path(os.environ.get("ULLER_CACHE", root / "Mechanical" / "cache"))
cache.mkdir(exist_ok=True, parents=True)
src = root / "Hi3D/Uller-Hi3D.glb"
data = src.read_bytes()
assert (
    hashlib.sha256(data).hexdigest()
    == "c0b510efa9d31e61fdf568d88a2ceb88627a6c5f897eaa2e297b9565602f9a0c"
)
n = struct.unpack_from("<I", data, 12)[0]
doc = json.loads(data[20 : 20 + n])


def read(i, dtype, dim):
    b = doc["bufferViews"][i]
    return np.frombuffer(
        data, dtype, b["byteLength"] // 4, 28 + n + b["byteOffset"]
    ).reshape(-1, dim)


# Blender axes, 1000 working units per normalized master unit. Preserve per-loop seams.
p = read(1, "f", 3)[:, [0, 2, 1]] * [1000, -1000, 1000]
f = read(0, "I", 3)
uv = read(4, "f", 2)[f]
points, inv = np.unique(p, axis=0, return_inverse=True)
faces = inv.reshape(-1)[f].astype("i")


def compact(p, f, u, m):
    indices, inv = np.unique(f, return_inverse=True)
    return p[indices], inv.reshape(-1, 3).astype("i"), u, m


def components(s):
    p, f, u, m = s
    a, b = f.ravel(), f[:, [1, 2, 0]].ravel()
    _, ids = connected_components(
        coo_matrix((np.ones(len(a), "B"), (a, b)), shape=(len(p),) * 2), directed=False
    )
    k = ids[f[:, 0]]
    for i in np.bincount(k).argsort()[::-1]:
        if (k == i).any():
            yield compact(p, f[k == i], u[k == i], m[k == i])


def lid(segments, xyz, axis, curve):
    # Ring winding comes from the clipped triangles. Odd nesting retains through-bores.
    links = dict(segments)
    assert len(links) == len(segments)
    flat = xyz[:, [(axis + 1) % 3, (axis + 2) % 3]]
    rings = []
    while links:
        j = next(iter(links))
        ring = [j]
        i = links.pop(j)
        while i != j:
            ring.append(i)
            i = links.pop(i)
        rings.append(shp.Polygon(flat[ring]))
    region = shp.symmetric_difference_all(rings)
    assert region.is_valid
    if curve:
        lo, hi = flat.min(0), flat.max(0)
        grid = np.mgrid[lo[0] : hi[0] : 3, lo[1] : hi[1] : 3].reshape(2, -1).T
        pts = grid[shp.contains_xy(region.buffer(-0.45), *grid.T)]
        flat = np.vstack([flat, pts])
        xyz = np.vstack([xyz, np.column_stack([pts, curve(*pts.T)])])
    result = triangle.triangulate({"vertices": flat, "segments": segments}, "pQYS0")
    assert len(result["vertices"]) == len(flat)
    tr = result["triangles"]
    tr = tr[shp.contains_xy(region, *flat[tr].mean(1).T)]
    return xyz, tr


def split(s, axis, value, *, distance=None, curve=None, cap=1):
    # Negative half first. Each original edge is interpolated once in space,
    # but separately on both sides of a UV seam in texture space.
    p, f, u, m = s
    d = p[:, axis] - value if distance is None else distance(*p.T)
    flags = d[f] > 0
    cross = flags.any(1) & ~flags.all(1)
    additions = [[], []]
    tex = [[], []]
    mats = [[], []]
    edge_ids = {}
    new = []
    segs = []
    for face, coords, mat in zip(f[cross], u[cross], m[cross]):
        ids = [[], []]
        uvs = [[], []]
        for k, i in enumerate(face):
            h = (k + 1) % 3
            j = face[h]
            a = int(d[i] > 0)
            ids[a].append(i)
            uvs[a].append(coords[k])
            if (d[i] > 0) == (d[j] > 0):
                continue
            key = (min(i, j), max(i, j))
            t = d[i] / (d[i] - d[j])
            if key not in edge_ids:
                edge_ids[key] = len(new)
                new.append((1 - t) * p[i] + t * p[j])
            ed = edge_ids[key]
            if a == 0:
                start = ed
            else:
                end = ed
            q = (1 - t) * coords[k] + t * coords[h]
            for side in range(2):
                ids[side].append(len(p) + ed)
                uvs[side].append(q)
        segs.append((start, end))
        for side in range(2):
            for k in range(1, len(ids[side]) - 1):
                additions[side].append([ids[side][j] for j in (0, k, k + 1)])
                tex[side].append([uvs[side][j] for j in (0, k, k + 1)])
                mats[side].append(mat)
    new, tr = lid(segs, np.asarray(new), axis, curve)
    v = np.vstack([p, new])
    out = []
    for side in range(2):
        keep = (~cross) & (flags[:, 0] == side)
        tris = np.vstack(
            [f[keep], additions[side], len(p) + (tr if side == 0 else tr[:, ::-1])]
        )
        texcoords = np.concatenate([u[keep], tex[side], np.zeros((len(tr), 3, 2), "f")])
        materials = np.r_[m[keep], mats[side], np.full(len(tr), cap)].astype("B")
        out.append(compact(v, tris, texcoords, materials))
    return out


parts = {}


def save(name, s):
    p, f, u, m = s
    # Successive plane cuts can leave nearly coincident points on an internal
    # cap. Collapse only these sub-float seams before conversion to Blender.
    pairs = cKDTree(p).query_pairs(0.0001)
    if pairs:
        idx = np.arange(len(p))
        for a, b in sorted(pairs):
            idx[idx == idx[b]] = idx[a]
        f = idx[f]
        keep = (np.diff(np.sort(f, axis=1), axis=1) > 0).all(1)
        assert np.all(m[~keep] > 0)
        p, f, u, m = compact(p, f[keep], u[keep], m[keep])
    a, b = f.ravel().astype("int64"), f[:, [1, 2, 0]].ravel().astype("int64")
    assert np.array_equal(np.sort(a * len(p) + b), np.sort(b * len(p) + a)), name
    assert len(np.unique(a * len(p) + b)) == len(a)
    vol = np.einsum("ij,ij->", p[f[:, 0]], np.cross(p[f[:, 1]], p[f[:, 2]])) / 6
    assert vol > 0
    print(
        name,
        len(f),
        "caps",
        int((m > 0).sum()),
        p.min(0).round(1),
        p.max(0).round(1),
        flush=True,
    )
    np.savez(cache / (name + ".npz"), p=p, f=f, u=u, m=m)
    parts[name] = len(f)


def main():
    original = (points, faces, uv, np.zeros(len(f), "B"))
    body, *loose = components(original)
    assert sorted(len(s[1]) for s in loose) == [218, 442]
    # Isolate the two arm chains at their shoulder grooves without cutting the hips or toes.
    arms = {}
    for side, sgn, ax in [("L", 1, 290.21), ("R", -1, 270.47)]:

        def shoulder(x, y, z, sgn=sgn, ax=ax):
            return x - sgn * np.interp(z, [-165, -72, 118, 166], [445, 258, 258, ax])

        left, right = split(body, 0, 0, distance=shoulder)
        body, arms[side] = (left, right) if sgn == 1 else (right, left)
    # Shorten only the erroneous lower barrel, preserving the cast socket.
    short, arm = split(
        arms["L"],
        1,
        0,
        distance=lambda x, y, z: y + np.interp(z, [15, 38], [97.63, 129.0]),
    )
    print("Trim", short[0].min(0), short[0].max(0))
    arms["L"] = arm
    lower, top = split(body, 2, 99.65)
    base, roof = split(top, 2, 322.09)
    towerR, roof = split(
        roof,
        0,
        0,
        distance=lambda x, y, z: x + (132.65 - 0.128 * (y - 110) - 0.309 * (z - 322)),
    )
    cabin, towerL = split(
        roof,
        0,
        0,
        distance=lambda x, y, z: x - (151.59 - 0.128 * (y - 110) - 0.309 * (z - 322)),
    )
    for side, tower in [("L", towerL), ("R", towerR)]:
        tower, grille = split(tower, 1, 242.43, cap=2)
        print("Remove back", side, grille[0].min(0), grille[0].max(0))
        save("Tower." + side, tower)
    save("Canopy", cabin)
    save("Chassis", base)
    for side, arm in arms.items():
        L = side == "L"
        pod, link = split(arm, 2, 121.36 if L else 106.36)
        stem, shoulder = split(link, 2, 157.43 if L else 150.33)
        tubes, pod = split(pod, 1, -73.42 if L else -101.57)
        barrels = sorted(components(tubes), key=lambda s: s[0][:, 2].mean())
        assert len(barrels) == 2
        for key, s in [
            ("Shoulder", shoulder),
            ("Link", stem),
            ("Pod", pod),
            ("Lower", barrels[0]),
            ("Upper", barrels[1]),
        ]:
            save(key + "." + side, s)
    # Planar bearing at waist, mirrored hip cuts, curved knee and ankle seams.
    legR, lower = split(
        lower, 0, 0, distance=lambda x, y, z: x + np.interp(z, [-118, -74], [3, 119.38])
    )
    pelvis, legL = split(
        lower,
        0,
        0,
        distance=lambda x, y, z: x - np.interp(z, [-118, -74], [14, 138.71]),
    )
    save("Pelvis", pelvis)
    for side, leg, cx in [("L", legL, 180), ("R", legR, -162)]:

        def knee(x, y):
            return -171.32 - 30.1 * np.exp(-(((y - 196) / 38) ** 2))

        shin, thigh = split(
            leg, 2, 0, distance=lambda x, y, z: z - knee(x, y), curve=knee
        )

        def ankle(x, y, cx=cx):
            return -364.93 + 29.3 * np.exp(-(((y - 96) / 38) ** 2)) * np.clip(
                (67 - abs(x - cx)) / 15, 0, 1
            )

        heel, shin = split(
            shin, 2, 0, distance=lambda x, y, z: z - ankle(x, y), curve=ankle
        )
        foot, anklepart = split(heel, 2, -399.87)
        for key, s in [
            ("Thigh", thigh),
            ("Shin", shin),
            ("Ankle", anklepart),
            ("Foot", foot),
        ]:
            save(key + "." + side, s)
    print("total", sum(parts.values()), len(parts))


if __name__ == "__main__":
    main()
