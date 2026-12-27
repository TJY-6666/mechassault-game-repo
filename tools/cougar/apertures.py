"""Measure each recessed opening on the exported geometry, independent of color."""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "owens/lod"))
from source import BASE, MASTER, MODEL, OUT, open_glb, world


def first_surface(triangles, x, y):
    """Frontmost point on a ray parallel to the glTF Z axis."""
    a, b, c = triangles.transpose(1, 0, 2)
    u = b - a
    v = c - a
    dx, dy = x - a[:, 0], y - a[:, 1]
    det = u[:, 0] * v[:, 1] - v[:, 0] * u[:, 1]
    ok = abs(det) > 1e-15
    den = np.where(ok, det, 1)
    s = (dx * v[:, 1] - dy * v[:, 0]) / den
    t = (dy * u[:, 0] - dx * u[:, 1]) / den
    keep = ok & (s >= 0) & (t >= 0) & (s + t <= 1)
    assert keep.any(), (x, y)
    return float((a[:, 2] + u[:, 2] * s + v[:, 2] * t)[keep].max())


def scan(path, sockets):
    doc, _, read = open_glb(path)
    result = {}
    # Each bank is measured against its own moving part in assembly coordinates.
    banks = {}
    for label, socket in sockets.items():
        if label.startswith("Bank"):
            banks.setdefault(socket["parent"], {})[label] = socket["origin"]
    for node in doc["nodes"]:
        key = node["name"]
        if not (key.startswith(("Muzzle", "RingBrow", "RingAux")) or key in banks):
            continue
        chunks = []
        for prim in doc["meshes"][node["mesh"]]["primitives"]:
            v = read(prim["attributes"]["POSITION"]) + world(key)
            chunks.append(v[read(prim["indices"]).reshape(-1, 3)])
        tri = np.concatenate(chunks)
        if key in banks:
            points = banks[key]
        else:
            x, y, z = world(key)
            points = {key: [x, y, tri[:, :, 2].max()]}
        for label, (x, y, z) in points.items():
            near = ((tri[:, :, 0] - x) ** 2 + (tri[:, :, 1] - y) ** 2).min(1) < 0.061**2
            offsets = [(0, 0), (0.003, 0), (-0.003, 0), (0, 0.003), (0, -0.003)]
            depth = min(
                z - first_surface(tri[near], x + dx, y + dy) for dx, dy in offsets
            )
            result[label] = round(float(depth), 7)
    return result


def main():
    expected = {
        "Cougar": 12,
        "Puma": 16,
        "Uziel": 13,
        "Belial": 11,
        "Vulture": 29,
        "Mad Dog": 3,
        "Catapult": 36,
        "Bowman": 34,
        "Thor": 11,
        "Summoner": 12,
        "Mad Cat": 34, "Timber Wolf": 36, "Atlas": 6, "Prometheus": 6,
    }[MODEL]
    sockets = json.loads((BASE / "Mechanical/sockets.json").read_text())
    results = {"Master": scan(MASTER, sockets)}
    for i in range(4):
        results[f"LOD{i}"] = scan(OUT / f"LOD{i}" / f"{MODEL}-LOD{i}.glb", sockets)
    for label in results["Master"]:
        print(label, *[entry[label] for entry in results.values()])
    assert all(len(entry) == expected for entry in results.values())
    assert min(v for entry in results.values() for v in entry.values()) > 0.006
    (OUT / "apertures.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
