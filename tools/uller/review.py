"""Reopen, inspect the rigid-shell assembly and render independent review views."""

import os
from math import radians
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

out = Path(__file__).resolve().parents[2] / "art/Uller/Mechanical"
bpy.ops.wm.open_mainfile(
    filepath=str(out / "Uller-Mechanical.blend"), load_ui=False, use_scripts=False
)
scene = bpy.context.scene
mesh = {o.name: o for o in scene.objects if o.type == "MESH"}
assert (
    len(mesh) == 49
    and len(
        [i for i in bpy.data.images if i.packed_file and tuple(i.size) == (8192, 8192)]
    )
    == 2
)


def check():
    total = 0
    for k, o in mesh.items():
        m = o.data
        v = np.empty(3 * len(m.vertices), "f")
        m.vertices.foreach_get("co", v)
        p = v.reshape(-1, 3).astype(float)
        ix = np.empty(len(m.loops), "i")
        m.loops.foreach_get("vertex_index", ix)
        f = ix.reshape(-1, 3)
        total += len(f)
        a, b = f.ravel().astype("int64"), f[:, [1, 2, 0]].ravel().astype("int64")
        edges = a * len(p) + b
        assert np.array_equal(np.sort(edges), np.sort(b * len(p) + a)) and len(
            np.unique(edges)
        ) == len(a), k
        q = p[f]
        cross = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
        vol = np.einsum("ij,ij->", q[:, 0], cross) / 6
        assert vol > 0 and np.isfinite(p).all(), k
        zero = np.count_nonzero(np.linalg.norm(cross, axis=1) == 0)
        assert not zero, (k, zero)
        if k in ["Port.L", "Upper.L", "Lower.R", "Backplate.L", "Backplate.R"]:
            w = p @ np.array(o.matrix_world.to_3x3()).T + np.array(
                o.matrix_world.translation
            )
            print(k, "bounds", w.min(0).round(5), w.max(0).round(5))
    print("closed", len(mesh), "triangles", total, flush=True)


check()
scene.cycles.samples = int(os.environ.get("SAMPLES", "5"))
scene.render.resolution_x = scene.render.resolution_y = int(
    os.environ.get("PIXELS", "900")
)
scene.render.resolution_percentage = 100
cam = scene.camera


def shot(name, pos, scale=1.22, target=(0, 0, 0)):
    cam.location = Vector(pos) + Vector(target)
    cam.rotation_euler = (-Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = scale
    scene.render.filepath = str(out / "renders" / (name + ".png"))
    bpy.ops.render.render(write_still=True)


for view in os.environ.get("VIEWS", "Uller back front left pose exploded").split():
    if view == "back":
        shot(view, (0, 3, 0.12), 1.13)
    elif view == "Uller":
        shot(view, (1.75, -2.9, 0.69))
    elif view == "front":
        shot(view, (0, -3, 0), 1.12)
    elif view == "left":
        shot(view, (3, 0, 0), 1.12)
    elif view == "port":
        shot(view, (1.6, -2.5, 0.63), 0.307, (0.34, -0.052, 0.015))
    elif view == "plate":
        shot(view, (1.35, 3, 0.44), 0.275, (0.18, 0.20, 0.398))
    elif view == "pose":
        for key, axis, deg in [
            ("Chassis", 2, -12),
            ("Shoulder.L", 0, -19),
            ("Shoulder.R", 0, 9),
            ("Thigh.L", 0, -14),
            ("Thigh.R", 0, 12),
            ("Shin.L", 0, 16),
            ("Shin.R", 0, -9),
            ("Ankle.L", 0, -2),
            ("Ankle.R", 0, -3),
        ]:
            mesh[key].rotation_euler[axis] = radians(deg)
        shot(view, (1.2, -3, 0.52), 1.28)
        for key, obj in mesh.items():
            if key.split(".")[0] in ["Chassis", "Shoulder", "Thigh", "Shin", "Ankle"]:
                obj.rotation_euler = (0, 0, 0)
    elif view == "exploded":
        old = {o: o.location.copy() for o in mesh.values()}
        mesh["Chassis"].location.z += 0.095
        mesh["Canopy"].location.z += 0.088
        for s, d in [("L", 1), ("R", -1)]:
            for key, delta in [
                ("Tower", (0.072 * d, 0, 0.12)),
                ("Backplate", (0, 0.11, 0)),
                ("Shoulder", (0.2 * d, 0, 0)),
                ("Link", (0, -0.033, -0.05)),
                ("Pod", (0.04 * d, -0.05, -0.055)),
                ("Upper", (0, -0.12, 0)),
                ("Lower", (0, -0.175, 0)),
                ("Thigh", (0.113 * d, 0, 0)),
                ("Shin", (0, 0, -0.122)),
                ("Ankle", (0, 0, -0.094)),
                ("Foot", (0, 0, -0.073)),
            ]:
                mesh[key + "." + s].location += Vector(delta)
        shot(view, (1.35, -3, 0.82), 1.91, (0, 0, -0.032))
        for o, loc in old.items():
            o.location = loc
