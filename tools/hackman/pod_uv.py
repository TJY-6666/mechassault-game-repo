"""Repair duplicated yellow projections above the Hackman side pods, with the original PBR atlas."""

import numpy as np


def clean_pod(side, p, f, uv, materials):
    x, _y, z = p.T
    sign = 1 if side == "L" else -1
    # Six projected rings occur on the flat upper plates, at z = 406..407.4.
    # Exclude bevels, the metal collars and the real front sockets at y < -55.
    panel = (z > 405.75) & (z < 407.8) & (x * sign > 278) & (x * sign < 419)
    ids = np.flatnonzero((materials == 0) & panel[f].all(1))
    xy = p[f[ids], :2] * [sign, 1]
    # Preserve all four perimeter fasteners. Test the triangle against the three
    # measured disks rather than replacing a rectangular patch across the plate.
    edge = np.roll(xy, -1, axis=1) - xy
    length2 = (edge * edge).sum(axis=2)
    hit = np.zeros(len(ids), bool)
    for center in ((338.0, 8.0), (338.5, 77.5), (379.4, 43.0)):
        offset = center - xy
        t = np.clip((edge * offset).sum(2) / np.maximum(length2, 1e-12), 0, 1)
        near = ((offset - t[:, :, None] * edge) ** 2).sum(2)
        cross = edge[:, :, 0] * offset[:, :, 1] - edge[:, :, 1] * offset[:, :, 0]
        inside = (cross > 0).all(1) | (cross < 0).all(1)
        hit |= inside | (near < 23.4**2).any(1)
    assert hit.sum() > 100
    # Sample clean metal at the measured top-plate texel density. Keep
    # the same coordinates for color, roughness and metalness. Wrap only
    # between faces, never within a face or across the edge of the atlas.
    corners = xy[hit]
    center = corners.mean(axis=1, keepdims=True)
    delta = (corners - center) * [3.65, 3.65 * sign]
    span = abs(delta).max(axis=(1, 2), keepdims=True)
    delta *= np.minimum(1.0, 65 / np.maximum(span, 1e-9))
    origins = np.array([[6864, 1200], [7856, 6704]])
    index = (center[:, 0, 0] > 361).astype(int)
    drift = np.minimum(65, span)
    phase = np.mod((center - [355, 42]) * [3.65, 3.65 * sign], 68) / 34 - 1
    patch = origins[index, None, :] + phase * (72 - drift) + delta
    assert (abs(patch - origins[index, None, :]) < 79).all()
    uv[ids[hit]] = patch / 8192
    print("Pod", side, "top remap", hit.sum(), flush=True)
