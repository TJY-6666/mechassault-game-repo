"""在内存中复开静态母版并渲染正交投影，对比原始建模四图。"""

import argparse
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", default="Owens")
    name = parser.parse_args().name
    if not all(w.isalpha() for w in name.split(" ")):
        parser.error("机体名格式不正确")
    root = Path(__file__).resolve().parents[3] / "art" / name / "Hi3D"
    bpy.ops.wm.open_mainfile(
        filepath=str(root / f"{name}-Hi3D.blend"), use_scripts=False, load_ui=False
    )
    scene = bpy.context.scene
    camera = scene.camera
    (body,) = [o for o in scene.objects if o.type == "MESH"]
    bounds = np.array([body.matrix_world @ Vector(p) for p in body.bound_box])
    center = Vector((bounds.min(0) + bounds.max(0)) / 2)
    scale = np.ptp(bounds, axis=0).max()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = scale / 0.89
    scene.render.resolution_x = scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.cycles.samples = 5
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2
    for key, direction in [
        ("front", (0, -1, 0)),
        ("right", (-1, 0, 0)),
        ("back", (0, 1, 0)),
        ("left", (1, 0, 0)),
    ]:
        d = Vector(direction)
        camera.location = center + d * (3 * scale)
        camera.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(root / "renders" / (key + ".png"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
