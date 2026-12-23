"""Progressive quadric simplification with per-part budgets and topology guards."""

import time

import numpy as np
import pymeshlab as ml
from source import CACHE, nodes, welded

# Counts are per side. Don't sell the small bores short to fund flat armor.
targets = {
    "Chassis": 16000,
    "Canopy": 4300,
    "Pelvis": 6100,
    "Tower": 3380,
    "Shoulder": 3260,
    "Link": 480,
    "Pod": 3020,
    "Upper": 540,
    "Lower": 670,
    "Port": 490,
    "Thigh": 7280,
    "Shin": 6210,
    "Ankle": 2230,
    "Foot": 5710,
    "Rod": 104,
    "PodPin": 72,
    "HipAxle": 100,
    "ShoulderAxle": 100,
    "KneeAxle": 112,
    "AnkleAxle": 100,
    "FootMount": 76,
    "Turntable": 180,
    "Backplate": 124,
}


def budget(name, i):
    k = name.split(".")[0]
    if k.startswith("Bolt"):
        return [32, 16, 0, 0][i]
    size = targets[k]
    if name == "Lower.R":
        size = 1540
    if name == "Lower.L":
        size = 306
    if k in ["Upper", "Lower", "Port"]:
        return max(50, int(size * [1, 0.51, 0.23, 0.122][i]))
    if k == "Backplate":
        return [124, 90, 48, 32][i]
    if size < 200:
        return [size, 50, 26, 16][i]
    return int(size * [1, 0.5, 0.2, 0.084][i])


def quality(p, f):
    a = f.ravel().astype("i8")
    b = f[:, [1, 2, 0]].ravel().astype("i8")
    edges = a * len(p) + b
    q = p[f]
    n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    return (
        np.array_equal(np.sort(edges), np.sort(b * len(p) + a))
        and len(edges) == len(np.unique(edges))
        and np.min(np.linalg.norm(n, axis=1)) > 0
        and np.einsum("ij,ij->", n, q[:, 0]) > 0
    )


def simplify(name, allocation=budget):
    p, f = welded(name)
    ms = ml.MeshSet()
    ms.add_mesh(ml.Mesh(p * 1000.0, f))
    counts = []
    for i in range(4):
        target = allocation(name, i)
        if target == 0:
            continue
        if len(f) > target:
            ms.meshing_decimation_quadric_edge_collapse(
                targetfacenum=target,
                preservetopology=True,
                preservenormal=True,
                qualitythr=0.34,
                optimalplacement=True,
                autoclean=True,
            )
        p = (ms.current_mesh().vertex_matrix() * 0.001).astype("f")
        f = ms.current_mesh().face_matrix().astype("i")
        assert quality(p.astype(float), f), (name, i)
        counts.append(len(f))
        np.savez(CACHE / f"{name}-{i}.npz", p=p, f=f)
    print(name, counts, flush=True)


if __name__ == "__main__":
    start = time.time()
    print("goals", [sum(budget(k, i) for k in nodes) for i in range(4)], flush=True)
    for k in sorted(nodes, key=lambda k: -budget(k, 0)):
        simplify(k)
    print("time", time.time() - start)
