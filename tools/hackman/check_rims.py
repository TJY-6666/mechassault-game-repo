"""Measure how much of each ring retains yellow paint in exported GLB geometry."""

import io
import json
import sys
from pathlib import Path

import numpy as np
from check_paint import COORDINATES
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mech-motion"))
from assets import open_glb


def analyze(path):
    doc, buf, read = open_glb(path)
    color = doc["materials"][0]["pbrMetallicRoughness"]["baseColorTexture"]["index"]
    view = doc["images"][doc["textures"][color]["source"]]["bufferView"]
    image = np.asarray(Image.open(io.BytesIO(buf(view))).convert("RGB"))
    size = image.shape[0]
    values = {}
    for node in doc["nodes"]:
        if not node["name"].startswith("Ring"):
            continue
        (shape,) = doc["meshes"][node["mesh"]]["primitives"]
        corners = read(shape["indices"]).reshape(-1, 3)
        attr = shape["attributes"]
        vertices = read(attr["POSITION"])[corners].astype("d")
        uv = read(attr["TEXCOORD_0"])[corners]
        a, b, c = vertices.transpose(1, 0, 2)
        weight = np.linalg.norm(np.cross(b - a, c - a), axis=1)
        samples = np.einsum("ij,kjl->kil", COORDINATES, uv)
        x, y = (samples * size).astype(int).clip(0, size - 1).transpose(2, 0, 1)
        r, g, b = image[y, x].astype(int).transpose(2, 0, 1)
        yellow = (r > 125) & (g > 100) & (g - b > 53) & (r - b > 80)
        values[node["name"]] = round(
            float(np.average(yellow.mean(axis=1), weights=weight)), 5
        )
    assert len(values) == 6 and min(values.values()) > 0.10, values
    return values


if __name__ == "__main__":
    base = ROOT / "art/Hackman/GameReady"
    report = {
        key: analyze(base / key / f"Hackman-{key}.glb")
        for key in ("LOD0", "LOD1", "LOD2", "LOD3")
    }
    print(json.dumps(report, indent=2))
