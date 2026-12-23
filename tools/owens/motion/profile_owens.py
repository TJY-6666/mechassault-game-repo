"""Dimensions and joint conventions for the Owens mechanical assembly, glTF axes."""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(1, str(Path(__file__).resolve().parents[1]))
from variant import MODEL, ROOT, SLUG

sys.path.insert(1, str(ROOT / "tools/mech-motion"))
ART = ROOT / "art" / MODEL
GAME = ART / "GameReady"
OUT = ART / "Motion"
CACHE = ROOT / f"tmp/{SLUG}-motion"
CACHE.mkdir(exist_ok=True, parents=True)
PARTS = json.loads((ART / "Mechanical/parts.json").read_text())
SIDES = (".L", ".R")
DIST = 0.356 if MODEL == "Hackman" else 0.365
FPS = 30
GAUSS_FRAME = 14


def world(name):
    name = name.replace("Ankle.", "Foot.")
    x, y, z = PARTS[name]["pivot"]
    return np.array([x, z, -y], float)


from assets import parts

mesh = {k: v[:, :3].astype("d") for k, v, _ in parts(sys.modules[__name__], 0)[0]}
GROUND = min(mesh["Foot" + s][:, 1].min() for s in SIDES)
SOCKETS = {}
for key, v in mesh.items():
    if key.startswith(("Hex", "Ring")):
        center = world(key)
        center[2] = v[:, 2].max()
        SOCKETS[key] = center
