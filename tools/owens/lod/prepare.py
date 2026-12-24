"""Build the simplified shells from the repaired mechanical master."""

import os
import subprocess
from concurrent.futures import ProcessPoolExecutor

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


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    print(
        "LOD 目标面数", [sum(budget(k, i) for k in nodes) for i in range(4)], flush=True
    )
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
    for i in range(4):
        charts.charts(i)


if __name__ == "__main__":
    main()
