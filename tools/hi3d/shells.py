"""在同一组位置切开机械外壳，接缝两面的 UV 各自插值。沿用 Uller 的切面与封口算法。"""

from functools import reduce

import numpy as np
import shapely as shp
import triangle
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree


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
    region = reduce(shp.symmetric_difference, rings)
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


def cut(s, axis, value, *, distance=None, curve=None, **kwargs):
    # 选取最接近目标的位置，并避免在原有顶点上生成极短的边。
    d = s[0][:, axis] - value if distance is None else distance(*s[0].T)
    values = np.sort(np.r_[d[abs(d) < 0.095], -0.095, 0.095])
    k = np.argmax(np.diff(values))
    offset = float((values[k] + values[k + 1]) / 2)
    return split(
        s,
        axis,
        value + offset,
        distance=lambda *args: d - offset,
        curve=(lambda a, b: curve(a, b) + offset) if curve else None,
        **kwargs,
    )


def save_shell(name, s, cache):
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
    return len(f)
