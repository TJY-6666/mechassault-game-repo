"""在内存中复开静态母版并渲染正交投影，对比原始建模四图。"""

import argparse
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", default="Owens")
    parser.add_argument(
        "--mechanical", action="store_true", help="渲染修复后的机械装配"
    )
    args = parser.parse_args()
    name = args.name
    stage = "Mechanical" if args.mechanical else "Hi3D"
    if not all(w.isalpha() for w in name.split(" ")):
        parser.error("机体名格式不正确")
    root = Path(__file__).resolve().parents[3] / "art" / name / stage
    bpy.ops.wm.open_mainfile(
        filepath=str(root / f"{name}-{stage}.blend"), use_scripts=False, load_ui=False
    )
    scene = bpy.context.scene
    camera = scene.camera
    (root / "renders").mkdir(exist_ok=True)
    bpy.context.view_layer.update()
    bounds = np.array(
        [
            ob.matrix_world @ Vector(p)
            for ob in scene.objects
            if ob.type == "MESH"
            for p in ob.bound_box
        ]
    )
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
