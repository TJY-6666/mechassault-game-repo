"""Check both raised covers at the inboard end of Bowman's lowest launcher row."""

import json
import sys
from pathlib import Path

import numpy as np

TOOLS = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TOOLS / "owens/lod"), str(TOOLS / "cougar")]
from apertures import first_surface
from source import BASE, MASTER, MODEL, OUT, open_glb, world


def scan(path, sockets):
    doc, _, read = open_glb(path)
    values = {}
    for side in ("L", "R"):
        key = "Pod." + side
        cap = sockets["Cap." + side]
        x, y, z = cap["origin"]
        assert cap["parent"] == key
        assert f"Bank{side}13" not in sockets
        adjacent = sockets[f"Bank{side}14"]["origin"]
        assert abs(adjacent[0]) > abs(x) and abs(adjacent[1] - y) < 1e-6
        node = next(n for n in doc["nodes"] if n["name"] == key)
        chunks = []
        for prim in doc["meshes"][node["mesh"]]["primitives"]:
            v = read(prim["attributes"]["POSITION"]) + world(key)
            chunks.append(v[read(prim["indices"]).reshape(-1, 3)])
        tri = np.concatenate(chunks)
        near = ((tri[:, :, 0] - x) ** 2 + (tri[:, :, 1] - y) ** 2).min(1) < 0.06**2
        offsets = [(0, 0), (0.008, 0), (-0.008, 0), (0, 0.008), (0, -0.008)]
        depths = [z - first_surface(tri[near], x + dx, y + dy) for dx, dy in offsets]
        # Compare to the cap face. A recessed port here would be about 0.05 deep.
        values[side] = round(max(abs(d) for d in depths), 7)
    return values


def main():
    assert MODEL == "Bowman"
    sockets = json.loads((BASE / "Mechanical/sockets.json").read_text())
    paths = {"Master": MASTER}
    paths.update({f"LOD{i}": OUT / f"LOD{i}/Bowman-LOD{i}.glb" for i in range(4)})
    results = {key: scan(path, sockets) for key, path in paths.items()}
    print("Bowman cover offsets", results)
    assert max(max(v.values()) for v in results.values()) < 0.006
    (OUT / "covers.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
