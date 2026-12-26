"""Serialize the four game meshes and moving convex proxies in the original node hierarchy."""

import sys

import numpy as np

# isort: split
from source import MODEL, OUT, groups, world

# isort: split
import audit
import export
from variant import GROUP_COUNT, PROFILE


def fit_motion(batches):
    # Capture the full-detail contact envelope once, before adjusting coarser soles.
    angles = np.linspace(-0.102, 0.077, 171)
    slope = np.tan(angles)
    soles = {}
    for name in ("Foot.L", "Foot.R"):
        foot, _ = export.assemble(name, batches[name], 0)
        soles[name] = (foot[:, 1, None] - foot[:, 2, None] * slope).min(0)

    def adjust(key, level, v):
        if key in soles and level > 0:
            y = (soles[key] + slope * v[:, 2, None]).max(1)
            # Coarse toe caps can lose the original contact vertex.
            band = (PROFILE or {}).get("coarseSoleBand", 0.0013) if level == 3 else 0.0013
            contact = v[:, 1] - y < band
            v[contact, 1] = y[contact]
        if not key[:-2].endswith("Cylinder"):
            return
        # Leave both pins in place. Allow space between the raised collar and shin rails.
        axis = world(key.replace("Cylinder", "Piston")) - world(key)
        axis /= np.linalg.norm(axis)
        transform = 0.9 * np.eye(3) + 0.1 * np.outer(axis, axis)
        v[:, :3] = v[:, :3] @ transform
        if level >= 0:
            for cols, mat in [
                (slice(3, 6), np.linalg.inv(transform)),
                (slice(8, 11), transform),
            ]:
                d = v[:, cols] @ mat
                v[:, cols] = d / np.linalg.norm(d, axis=1, keepdims=True)

    return adjust


if __name__ == "__main__":
    batches = groups()
    assert len(batches) == GROUP_COUNT
    if "--check" not in sys.argv:
        OUT.mkdir(exist_ok=True, parents=True)
        adjust = fit_motion(batches)
        export.build(-1, MODEL, {key: [key] for key in batches}, adjust)
        for level in range(4):
            export.build(level, MODEL, batches, adjust)
    audit.audit(MODEL, len(batches), len(batches))
