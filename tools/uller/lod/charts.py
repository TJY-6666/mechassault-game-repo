"""Unwrap the four models independently; preserve the original vertex positions."""

import time

import numpy as np
import xatlas
from source import CACHE, RES, nodes


def unit(x):
    return x / np.maximum(1e-20, np.linalg.norm(x, axis=-1, keepdims=True))


def charts(level):
    t = time.time()
    meshes = {}
    atlas = xatlas.Atlas()
    for k in nodes:
        path = CACHE / f"{k}-{level}.npz"
        if k.startswith("Bolt") and level >= 2:
            continue
        src = np.load(path)
        p, f = src["p"], src["f"].astype("u4")
        kind = k.split(".")[0]
        # Retain markings and bores. Hidden pins use a smaller area of the atlas.
        weight = (
            1.12 if kind in ("Upper", "Lower", "Pod", "Tower", "Port", "Canopy") else 1
        )
        if "Axle" in k or kind in ("Rod", "PodPin", "FootMount", "Turntable"):
            weight = 0.55
        atlas.add_mesh(p * 1000 * weight, f)
        meshes[k] = (p, f)
    co = xatlas.ChartOptions()
    co.max_iterations = 2
    co.fix_winding = True
    po = xatlas.PackOptions()
    po.resolution = RES[level]
    po.padding = [6, 4, 2, 1][level]
    atlas.generate(co, po)
    print(
        "atlas",
        level,
        atlas.width,
        atlas.height,
        atlas.utilization,
        atlas.chart_count,
        time.time() - t,
        flush=True,
    )
    assert atlas.atlas_count == 1
    for i, (k, (p, f)) in enumerate(meshes.items()):
        ids, idx, uv = atlas[i]
        assert np.all(ids[idx] == f)
        q = p[f].astype(float)
        e = q[:, 1] - q[:, 0]
        h = q[:, 2] - q[:, 0]
        fn = unit(np.cross(e, h))
        # Angle-weighted normals don't jump across UV charts.
        normals = np.zeros_like(p, dtype=float)
        for j in range(3):
            a = unit(q[:, j - 1] - q[:, j])
            b = unit(q[:, (j + 1) % 3] - q[:, j])
            angles = np.arccos(np.clip(np.sum(a * b, axis=1), -1, 1))
            np.add.at(normals, f[:, j], fn * angles[:, None])
        normals = unit(normals)[ids]
        # Convert tangent-space Y to the +Y normal-map convention used by Blender/glTF.
        u = uv[idx].astype(float)
        a, b = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]
        det = a[:, 0] * b[:, 1] - b[:, 0] * a[:, 1]
        assert np.all(np.abs(det) > 1e-15)
        tang = np.zeros_like(normals)
        tan = unit(e * b[:, 1:] - h * a[:, 1:]) * np.sign(det[:, None])
        for j in range(3):
            a1 = unit(q[:, j - 1] - q[:, j])
            b1 = unit(q[:, (j + 1) % 3] - q[:, j])
            angles = np.arccos(np.clip(np.sum(a1 * b1, axis=1), -1, 1))
            np.add.at(tang, idx[:, j], tan * angles[:, None])
        tvec = unit(tang - (tang * normals).sum(1, keepdims=True) * normals)
        w = np.zeros(len(tang))
        w[idx] = -np.sign(det[:, None])
        assert (w[idx] == -np.sign(det[:, None])).all()
        v = np.column_stack([p[ids], normals, uv, tvec, w]).astype("f")
        assert (np.linalg.norm(v[:, 8:11], axis=1) > 0.9999).all() and np.min(
            abs(w)
        ) > 0
        np.savez(CACHE / f"uv{k}-{level}.npz", v=v, f=idx.astype("i"))


if __name__ == "__main__":
    for i in range(4):
        charts(i)
