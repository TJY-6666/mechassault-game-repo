"""Check all 20 chest recesses independently of the six round sockets."""

import json
import sys
from pathlib import Path

import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root / "owens/lod"), str(root / "cougar")]
from apertures import first_surface
from source import MASTER, MODEL, OUT, open_glb, world


def depths(path):
    doc, _, read = open_glb(path)
    values = {}
    for side, sign in (("L", 1), ("R", -1)):
        key = "ChestPod." + side
        node = next(n for n in doc["nodes"] if n["name"] == key)
        chunks = []
        for prim in doc["meshes"][node["mesh"]]["primitives"]:
            v = read(prim["attributes"]["POSITION"]) + world(key)
            chunks.append(v[read(prim["indices"]).reshape(-1, 3)])
        tri = np.concatenate(chunks)
        # Surveyed centers, measured before the torso was raised 0.025 units.
        values[side] = []
        for x, rows in [
            (102, (305, 290, 275, 259, 242)),
            (78, (300, 285, 269, 254, 239)),
        ]:
            for z in rows:
                mid, upper, lower = [
                    first_surface(tri, sign * x * 0.001, (25 + z + d) * 0.001)
                    for d in (0, 7.5, -7.5)
                ]
                values[side].append(round((upper + lower) * 0.5 - mid, 7))
    return values


if __name__ == "__main__":
    assert MODEL == "Prometheus"
    report = {"Master": depths(MASTER)}
    for i in range(4):
        label = f"LOD{i}"
        report[label] = depths(OUT / label / f"{MODEL}-{label}.glb")
    for label, depth in report.items():
        minimum = min(min(values) for values in depth.values())
        print(label, minimum)
        assert minimum > 0.005, (label, depth)
    (OUT / "slots.json").write_text(json.dumps(report, indent=2) + "\n")
