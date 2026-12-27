"""复开拆件工程，检查肩舱上盖、关节与整机。"""

import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(1, str(Path(__file__).resolve().parents[1]))
from variant import ART, MODEL

root = ART / "Mechanical"
(root / "renders").mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(
    filepath=str(root / f"{MODEL}-Mechanical.blend"), use_scripts=False, load_ui=False
)
scene = bpy.context.scene
camera = scene.camera
camera.data.type = "ORTHO"
scene.render.resolution_x = scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.cycles.samples = 6
scene.render.threads_mode = "FIXED"
scene.render.threads = 3
views = [
    (MODEL, (-1.75, -2.9, 0.69), (0, 0, 0), 1.22),
    ("panel", (0.6, -0.9, 2.8), (0.372, 0.038, 0.36), 0.38),
    ("hydraulic", (2, -1, 0.46), (0.21, 0.10, -0.11), 0.39),
]
if MODEL in {"Cougar", "Puma"}:
    views[1:] = [
        ("panel", (0.55, 2.7, -0.42), (0, 0.261, 0.281), 0.51),
        ("hydraulic", (2.6, 1.45, -0.17), (0.189, 0.082, -0.187), 0.405),
        ("link", (1.85, -2.2, 0.16), (0.428, -0.147, 0.137), 0.481),
    ]
if MODEL in {"Uziel", "Belial"}:
    views[1:] = [
        ("panel", (0.44, 2.8, -0.55), (0, 0.27, 0.26), 0.54),
        ("hydraulic", (2.65, -1.5, 0.1), (0.335, 0.115, -0.219), 0.461),
        ("link", (2.0, -2.28, 0.37), (0.392, -0.108, 0.26), 0.589),
    ]
if MODEL in {"Mad Cat", "Timber Wolf"}:
    views = [
        (MODEL, (-1.75, -2.9, 0.69), (0, 0, 0.025), 1.31),
        ("panel", (0.52, -2.95, 0.18), (0.25, -0.045, 0.399), 0.355),
        ("hydraulic", (2.5, -1.39, 0.3), (0.188, 0.129, -0.19), 0.448),
        ("link", (1.39, -2.5, 0.42), (0.253, -0.155, 0.129), 0.485),
    ]
if MODEL == "Timber Wolf":
    views[2:] = [
        ("hydraulic", (2.6, 1.5, 0.18), (0.196, 0.125, -0.22), 0.458),
        ("link", (1.05, -2.5, 0.26), (0.285, -0.15, 0.12), 0.384),
    ]
if MODEL in {"Ragnarok", "Ymir"}:
    views = [
        (MODEL, (-1.83, -3.0, 0.61), (0, 0, 0.01), 1.29),
        ("panel", (-1.74, -2.6, 0.6), (-0.18, 0.04, 0.393), 0.48),
        ("hydraulic", (2.8, 1.46, 0.0), (0.161, 0.11, -0.221), 0.49),
        ("link", (1.6, -2.8, 0.25), (0.29, -0.10, 0.06), 0.425),
    ]
if MODEL in {"Atlas", "Prometheus"}:
    views = [
        (MODEL, (-1.83, -3.0, 0.61), (0, 0, 0.01), 1.29),
        ("panel", (0.47, -2.81, 0.25), (0.05, -0.075, 0.34), 0.48),
        ("hydraulic", (2.8, 1.46, 0.0), (0.161, 0.08, -0.195), 0.48),
        ("link", (1.6, -2.8, 0.25), (0.308, -0.14, 0.11), 0.425),
    ]
if MODEL == "Vulture":
    views[0] = (MODEL, (-1.75, -2.9, 0.69), (0, 0, 0.025), 1.31)
    views[1:] = [
        ("panel", (0.36, -2.95, 1.5), (0.19, 0.01, 0.365), 0.325),
        ("hydraulic", (3.2, -1.1, 0.05), (0.257, 0.146, -0.123), 0.391),
        ("link", (1.38, -2.5, 0.54), (0.351, -0.225, 0.221), 0.517),
    ]
if MODEL == "Mad Dog":
    views[0] = (MODEL, (-1.75, -2.9, 0.69), (0, 0, 0.025), 1.31)
    views[1:] = [
        ("panel", (1.8, 1.98, 0.95), (0.175, 0.208, 0.364), 0.431),
        ("hydraulic", (3.2, -1.05, 0.06), (0.164, 0.095, -0.102), 0.391),
        ("link", (1.58, -2.45, 0.54), (0.20, -0.078, 0.283), 0.66),
    ]
if MODEL in {"Catapult", "Bowman"}:
    views = [
        (MODEL, (-1.75, -2.9, 0.69), (0, 0, 0.025), 1.31),
        ("panel", (1.4, 2.9, 0.16), (0.16, 0.155, 0.234), 0.498),
        ("hydraulic", (2.8, -1.8, 0.17), (0.233, 0.093, -0.165), 0.384),
        ("link", (1.13, -2.8, 0.12), (0.215, 0.062, 0.387), 0.491),
    ]
if MODEL in {"Thor", "Summoner"}:
    views = [
        (MODEL, (1.86, -3.2, 0.71), (0, 0, 0.015), 1.28),
        ("panel", (-1.06, 2.8, 0.21), (0, 0.147, 0.245), 0.56),
        ("hydraulic", (2.8, 1.42, 0.17), (0.225, 0.0, -0.171), 0.435),
        ("link", (1.42, -2.91, 0.29), (0.184, 0.016, 0.369), 0.446),
    ]
for key, direction, target, span in views:
    d = Vector(direction)
    camera.location = Vector(target) + d
    camera.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = span
    scene.render.filepath = str(root / "renders" / (key + ".png"))
    bpy.ops.render.render(write_still=True)
