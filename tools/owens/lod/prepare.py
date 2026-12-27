"""Build the simplified shells from the repaired mechanical master."""

import os
import subprocess
from concurrent.futures import ProcessPoolExecutor

import numpy as np

# isort: split
from source import CACHE, SHARED, nodes

# isort: split
import charts
import reduce
from variant import BUDGETS, PROFILE

TARGETS = {
    "Chassis": 16500,
    "Roof": 3200,
    "Pelvis": 6500,
    "Turntable": 160,
    "Shoulder": 1550,
    "Pod": 6480,
    "RingLow": 640,
    "RingHigh": 640,
    "RingMiddle": 640,
    "HexLow": 840,
    "HexHigh": 840,
    "Thigh": 7400,
    "Shin": 8420,
    "Foot": 6650,
    "Cylinder": 420,
    "Piston": 305,
    "UpperPin": 84,
    "LowerPin": 84,
    "HipAxle": 135,
    "KneeAxle": 160,
    "AnkleAxle": 124,
    "ShoulderAxle": 130,
}


def budget(name, level):
    kind = name.split(".")[0]
    size = (BUDGETS or TARGETS)[kind]
    if kind in (PROFILE or {}).get("detailBudget", {}):
        return PROFILE["detailBudget"][kind][level]
    if size <= 160:
        return (size, 60, 36, 24)[level]
    if kind.startswith(("Hex", "Ring", "Muzzle")) or kind.endswith(
        ("Cylinder", "Piston")
    ):
        return int(size * (1, 0.56, 0.28, 0.14)[level]) // 2 * 2
    return int(size * (1, 0.5, 0.2, 0.084)[level]) // 2 * 2


def part(name):
    reduce.simplify(name, budget)


def coarse_solids(level=3):
    """Close small reconstruction tunnels only on explicitly solid shells."""
    key = "mediumSolidShells" if level == 2 else "coarseSolidShells"
    for name in (PROFILE or {}).get(key, []):
        # Use LOD1 as the reference before the thin tunnels start to distort the
        # surrounding plates. Constrain collapses to existing surface vertices.
        with np.load(CACHE / f"{name}-1.npz") as base:
            points, faces = base["p"].astype(float), base["f"]
        target = budget(name, level)
        for threshold in (0.32, 0.25, 0.4, 0.19, 0.34, 0.52, 0.65, 0.1, 0.05):
            ms = reduce.ml.MeshSet()
            ms.add_mesh(reduce.ml.Mesh(points * 1000, faces))
            ms.meshing_decimation_quadric_edge_collapse(
                targetfacenum=target,
                preservetopology=False,
                preservenormal=True,
                qualitythr=threshold,
                optimalplacement=False,
                autoclean=True,
            )
            mesh = ms.current_mesh()
            p = (mesh.vertex_matrix() * 0.001).astype("f")
            f = mesh.face_matrix().astype("i")
            if len(f) != target or len(p) * 2 != len(f) + 4:
                continue
            if reduce.quality(p.astype(float), f):
                topology = ms.get_topological_measures()
                if (
                    topology["connected_components_number"] == 1
                    and topology["is_mesh_two_manifold"]
                ):
                    np.savez(CACHE / f"{name}-{level}.npz", p=p, f=f)
                    print(name, f"solid LOD{level}", len(f), flush=True)
                    break
        else:
            raise ValueError(f"Cannot build closed solid LOD{level} for {name}")


def paired_lod():
    """Use one collapse order for the two sides of identical perforated shells."""
    for kind in (PROFILE or {}).get("mirrorLowest", []):
        left, right = kind + ".L", kind + ".R"
        assert budget(left, 3) == budget(right, 3)
        with np.load(CACHE / f"{left}-3.npz") as mesh:
            p, f = mesh["p"].copy(), mesh["f"][:, ::-1].copy()
        p[:, 0] *= -1
        assert reduce.quality(p.astype(float), f)
        np.savez(CACHE / f"{right}-3.npz", p=p, f=f)


def targets():
    """Check game budgets before atlas generation and high-resolution baking."""
    counts = [sum(budget(k, i) for k in nodes) for i in range(4)]
    if not 60_000 <= counts[0] <= 100_000:
        raise ValueError(f"LOD0 target {counts[0]} outside 60,000–100,000 triangles")
    for level, (low, high) in enumerate(((45, 55), (17, 23), (5, 10)), 1):
        if not low * counts[0] <= counts[level] * 100 <= high * counts[0]:
            raise ValueError(
                f"LOD{level} target {counts[level]}/{counts[0]} outside {low}–{high}%"
            )
    return counts


def main():
    print("LOD 目标面数", targets(), flush=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "g++",
            "-O3",
            "-ffast-math",
            "-fopenmp",
            "-std=c++17",
            "-fPIC",
            "-shared",
            str(SHARED / "transfer.cpp"),
            "-o",
            str(CACHE / "bake.so"),
        ],
        check=True,
    )
    ordered = sorted(nodes, key=lambda k: -budget(k, 0))
    with ProcessPoolExecutor(max_workers=int(os.getenv("LOD_WORKERS", "2"))) as pool:
        list(pool.map(part, ordered))
    coarse_solids(2)
    coarse_solids()
    paired_lod()
    for i in range(4):
        charts.charts(i)


if __name__ == "__main__":
    main()
