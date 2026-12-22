"""Prepare a rigid mesh for each level without modifying the approved LOD files.
All measurements here use glTF world space, +Y up and +Z forward.
"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lod"))
from source import OUT as GAME
from source import nodes, open_glb, world

OUT = GAME.parent / "Rig"
OUT.mkdir(exist_ok=True)
CACHE = GAME.parents[2] / "tmp/uller-rig-data"
CACHE.mkdir(parents=True, exist_ok=True)
SIDES = (".L", ".R")
MUZZLE = {
    "Upper.L": (0.34283, 0.06043, 0.10956),
    "Lower.L": (0.3074, -0.01315, 0.11113),
    "Upper.R": (-0.35498, 0.0338, 0.15164),
    "Lower.R": (-0.35678, -0.028, 0.3099),
}


def anchors(s):
    x = world("Shin" + s)[0]
    return np.array([[x, -0.169, -0.240], [x, -0.373, -0.136]])


def components(v, f):
    # The approved mesh joined the sleeve, shaft and transverse pin. Weld seams
    # for component identification only, retaining the original UV splits.
    _, ids = np.unique(v[:, :3], axis=0, return_inverse=True)
    groups = list(range(len(v)))

    def root(i):
        while groups[i] != i:
            i = groups[i]
        return i

    for a, b, c in ids.ravel()[f]:
        groups[root(b)] = root(a)
        groups[root(c)] = root(a)
    belong = np.array([root(i) for i in ids.ravel()])
    chunks = []
    for k in np.unique(belong):
        vertices = np.where(belong == k)[0]
        faces = f[belong[f[:, 0]] == k]
        chunks.append((v[vertices].copy(), np.searchsorted(vertices, faces)))
    return chunks


def linkage_parts(v, f):
    chunks = components(v, f)
    assert len(chunks) == 3
    # Shaft has the largest Y extent, followed by the cast sleeve then pin.
    rod, link, pin = sorted(chunks, key=lambda p: -np.ptp(p[0][:, 1]))
    assert np.ptp(rod[0][:, 1]) > 0.07 and np.ptp(pin[0][:, 1]) < 0.03
    return rod, link, pin


def axis_matrix(direction):
    y = direction / np.linalg.norm(direction)
    x = np.array([1.0, 0.0, 0.0])
    return np.column_stack([x, y, np.cross(x, y)])


def fit(v, origin, target, matrix):
    v = v.copy()
    v[:, :3] = (v[:, :3] - origin) @ matrix.T + target
    for sl, mat in [(slice(3, 6), np.linalg.inv(matrix)), (slice(8, 11), matrix.T)]:
        vec = v[:, sl] @ mat
        v[:, sl] = vec / np.linalg.norm(vec, axis=1, keepdims=True)
    return v


def seat(v, s):
    # Square the mating lips to the actual inclined shaft at the bind pose.
    b = world("Pod" + s)
    direction = axis_matrix(b - world("Link" + s))[:, 1]
    delta = v[:, :3] - b
    axial = delta @ direction
    weight = np.clip(1 - abs(delta[:, 1]) / 0.029, 0, 1)
    amount = np.clip(delta[:, 1] / direction[1] - axial, -0.018, 0.018)
    v[:, :3] += np.outer(0.88 * amount * weight, direction)


def arm_parts(s, v, f):
    (shaft, fs), (link, fl), (pin, fp) = linkage_parts(v, f)
    a, b = world("Link" + s), world("Pod" + s)
    direction = axis_matrix(b - a)
    # Restore the original sloping mounting angle lost when batching the shaft.
    assert abs(direction[1, 1] - (1 - 2 * nodes["Rod" + s]["rotation"][0] ** 2)) < 1e-5
    seat(link, s)
    yield "Link" + s, link, fl
    yield "Rod" + s, fit(shaft, (a + b) / 2, (a + b) / 2, direction), fs
    yield "Rod" + s, fit(pin, b, b, np.diag([1.68, 0.9, 0.9])), fp
    # Reuse the same textured hardware for two telescoping halves behind the leg.
    # The lengths are fixed at assembly. No geometry scales during the stroke.
    top, bottom = anchors(s)
    for name, start, end, length, radius in [
        ("Cylinder", top, bottom, 0.133, 0.93),
        ("Piston", bottom, top, 0.142, 0.57),
    ]:
        orientation = axis_matrix(end - start)
        lo, hi = shaft[:, 1].min(), shaft[:, 1].max()
        origin = (a + b) / 2
        origin[1] = (lo + hi) / 2
        center = start + orientation[:, 1] * (0.003 + length * 0.5)
        transform = orientation @ np.diag([radius, length / (hi - lo), radius])
        yield name + s, fit(shaft, origin, center, transform), fs
        yield name + s, fit(pin, b, start, np.diag([1.24, 1.2, 1.2])), fp


def relief(key, v):
    # Ease only the opposing lips of the scanned knee and ankle cuts.

    kind, s = key.split(".")
    cx = world("Shin." + s)[0]
    x, y, z = v[:, :3].T
    if kind in ("Thigh", "Shin"):
        seam = -0.17132 - 0.0301 * np.exp(-(((z + 0.196) / 0.038) ** 2))
        forward = np.clip(z + 0.196, 0, 0.09)
        shift = np.clip(1 - np.abs(y - seam) / 0.047, 0, 1) ** 1.3 * forward * 0.14
        y += shift * (1 if kind == "Thigh" else -1)
    if kind in ("Shin", "Ankle"):
        seam = -0.36493 + 0.0293 * np.exp(-(((z + 0.096) / 0.038) ** 2)) * np.clip(
            (0.067 - abs(x - cx)) / 0.015, 0, 1
        )
        shift = np.clip(1 - np.abs(y - seam) / 0.030, 0, 1) ** 1.2 * 0.003
        y += shift * (1 if kind == "Shin" else -1)


def parts(level):
    label = "LOD" + str(level)
    doc, buf, read = open_glb(GAME / label / f"Uller-{label}.glb")
    images = [bytes(buf(im["bufferView"])) for im in doc["images"]]
    blocks = []
    for node in doc["nodes"]:
        if "mesh" not in node:
            continue
        key = node["name"]
        pr = doc["meshes"][node["mesh"]]["primitives"][0]
        v = np.column_stack(
            [
                read(pr["attributes"][k])
                for k in ["POSITION", "NORMAL", "TEXCOORD_0", "TANGENT"]
            ]
        ).astype(float)
        v[:, :3] += world(key)
        f = read(pr["indices"]).reshape(-1, 3).astype(int)
        kind = key.split(".")[0]
        if kind == "Link":
            blocks.extend(arm_parts(key[-2:], v, f))
            continue
        if kind == "Pod":
            seat(v, key[-2:])
        if kind in ("Thigh", "Shin"):
            # Re-seat the inner race across the relieved opening, centered on the
            # original cross-pin. Keep the external bearing and its texture intact.
            (v, f), (axle, fa) = sorted(components(v, f), key=lambda x: -len(x[1]))
            knee = kind == "Thigh"
            pivot = world(("Shin" if knee else "Ankle") + key[-2:])
            size = 1.38 if knee else 1.42
            axle = fit(axle, pivot, pivot, np.diag([0.72, size, 1.03]))
            above = axle[:, 1] > pivot[1]
            axle[above, 1] = pivot[1] + (axle[above, 1] - pivot[1]) / size
            blocks.append((key, axle, fa))
        if kind in ("Thigh", "Shin", "Ankle"):
            relief(key, v)
        if kind in ("Canopy", "Backplate", "Tower"):
            key = "Chassis"
        blocks.append((key, v, f))
    return blocks, doc, images
