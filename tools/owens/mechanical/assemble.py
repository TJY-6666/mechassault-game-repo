"""Assemble rigid objects in Blender 4.5.3, keeping the original Hi3D material packed."""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(1, str(Path(__file__).resolve().parents[1]))
from variant import ART, HACKMAN, MODEL, PARENTS, PROFILE, SLUG

root = ART
out = root / "Mechanical"
cache = root.parents[1] / f"tmp/{SLUG}-mechanical"
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(
    filepath=str(root / f"Hi3D/{MODEL}-Hi3D.blend"), load_ui=False, use_scripts=False
)
sc = bpy.context.scene
sc.name = f"{MODEL} | Mechanical"
bpy.context.preferences.filepaths.save_version = 0
(src,) = [o for o in sc.objects if o.type == "MESH"]
old = src.data
original = old.materials[0]
original.name = f"{MODEL} | Hi3D PBR"
bpy.data.objects.remove(src, do_unlink=True)
bpy.data.meshes.remove(old)


def collection(label):
    c = bpy.data.collections.new(label)
    sc.collection.children.link(c)
    return c


shells = collection("01 | Rigid shells")
hydraulics = collection("02 | Hydraulics")
joints = collection("03 | Bearings and shafts")


def metal(name, rgb, metallic, rough):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = tuple((v / 255) ** 2.2 for v in bytes.fromhex(rgb)) + (1,)
    bs = m.node_tree.nodes["Principled BSDF"]
    for k, v in [
        ("Base Color", m.diffuse_color),
        ("Metallic", metallic),
        ("Roughness", rough),
    ]:
        bs.inputs[k].default_value = v
    return m


mats = [
    original,
    metal("Recess", "292622", 0.63, 0.6),
    metal("Shell enamel", PROFILE["accent"], 0.48, 0.45)
    if PROFILE
    else metal("Violet enamel", "564381", 0.48, 0.45)
    if HACKMAN
    else metal("Orange enamel", "cb7128", 0.48, 0.45),
    metal("Shaft", "8a8075", 0.78, 0.42),
    metal("Rim", "aca296", 0.75, 0.36),
    metal("Gunmetal", "494749", 0.77, 0.48),
    metal("Bore", "090a0c", 0.08, 0.84),
    metal("Vent glass", "389ffc", 0.23, 0.29),
]
parts = {}
origins = {}


def add(key, parent, center, group, p, f, labels, uv=None):
    center = np.asarray(center, float)
    origins[key] = center
    me = bpy.data.meshes.new(key)
    labels = np.asarray(labels, "i")
    ids, ix = np.unique(labels, return_inverse=True)
    for i in ids:
        me.materials.append(mats[i])
    me.vertices.add(len(p))
    me.vertices.foreach_set(
        "co", np.ascontiguousarray((p - center) / 1000, "f").ravel()
    )
    me.loops.add(f.size)
    me.loops.foreach_set("vertex_index", np.ascontiguousarray(f, "i").ravel())
    me.polygons.add(len(f))
    me.polygons.foreach_set("loop_start", np.arange(0, f.size, 3, dtype="i"))
    me.polygons.foreach_set("material_index", ix.astype("i").ravel())
    me.update(calc_edges=True)
    if uv is not None:
        tex = me.uv_layers.new(name="Hi3D UV")
        uv = uv.astype("f")
        uv[:, :, 1] = 1 - uv[:, :, 1]
        tex.data.foreach_set("uv", np.ascontiguousarray(uv, "f").ravel())
    if group == shells:
        me.polygons.foreach_set("use_smooth", np.ascontiguousarray(labels == 0))
    else:
        me.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
        me.set_sharp_from_angle(angle=math.radians(33))
    me.update()
    o = bpy.data.objects.new(key, me)
    group.objects.link(o)
    if parent:
        o.parent = parts[parent]
    o.location = (center - origins.get(parent, 0)) / 1000
    parts[key] = o
    return o


layout = json.loads((cache / "pivots.json").read_text())
for name, (parent, pivot) in layout.items():
    with np.load(cache / (name + ".npz")) as data:
        p, f, m, u = [data[k] for k in ("p", "f", "m", "u")]
    o = add(name, parent, pivot, shells, p, f, m, u)
    o["Hi3D surface triangles"] = int((m == 0).sum())
    o["Cut triangles"] = int((m > 0).sum())
    o["Origin in source space"] = (np.array(pivot) / 1000).tolist()


def spindle(key, parent, start, axis, profile, group=joints, n=48):
    """截面按轴向排序，用真实轴线在原点周围构造缸、活塞与轴承。"""
    axis = np.asarray(axis, float)
    axis /= np.linalg.norm(axis)
    ref = np.eye(3)[np.argmin(np.abs(axis))]
    a = np.cross(axis, ref)
    a /= np.linalg.norm(a)
    b = np.cross(axis, a)
    t = np.arange(n) * math.tau / n + math.pi / n
    ring = np.outer(np.cos(t), a) + np.outer(np.sin(t), b)
    points, triangles, tags = [], [], []
    for j, (z, radius, tag) in enumerate(profile):
        points.extend(start + axis * z + ring * radius)
        if j:
            for i in range(n):
                u = j * n + i
                v = j * n + (i + 1) % n
                triangles.extend([(u - n, v - n, v), (u - n, v, u)])
                tags.extend([tag, tag])
    end = (len(profile) - 1) * n
    for i in range(1, n - 1):
        triangles.extend([(0, i + 1, i), (end, end + i, end + i + 1)])
        tags.extend([profile[0][2], profile[-1][2]])
    return add(
        key, parent, start, group, np.array(points), np.array(triangles), np.array(tags)
    )


def bearing(name, child, radius, half, axis=(1, 0, 0)):
    rollers = [
        (-1, 0.73, 1),
        (-0.9, 0.88, 3),
        (-0.76, 0.88, 5),
        (-0.66, 0.97, 3),
        (-0.5, 0.97, 3),
        (-0.42, 1, 1),
        (0.42, 1, 5),
        (0.5, 0.97, 1),
        (0.66, 0.97, 3),
        (0.76, 0.88, 3),
        (0.90, 0.88, 5),
        (1, 0.73, 3),
    ]
    return spindle(
        name,
        parts[child].parent.name,
        origins[child],
        axis,
        [(x * half, r * radius, m) for x, r, m in rollers],
    )


def ram(side, top, bottom, r, prefix="", source="Thigh", target="Shin"):
    """缸筒跟随起点，活塞跟随终点。活塞杆在静止位置伸入缸内。"""
    a, b = np.asarray(top, float), np.asarray(bottom, float)
    axis = b - a
    length = np.linalg.norm(axis)
    outer, inner = (
        (PROFILE or {})
        .get("ramLength", {})
        .get("ankle" if prefix else "knee", (0.655, 0.56))
    )
    assert outer + inner > 1.0
    outer *= length
    inner *= length
    for key, parent, anchor in (("UpperPin", source, a), ("LowerPin", target, b)):
        spindle(
            prefix + key + side,
            parent + side,
            anchor,
            (1, 0, 0),
            [
                (-1.55 * r, 0.75 * r, 1),
                (-1.4 * r, 0.92 * r, 3),
                (-1.25 * r, 0.92 * r, 4),
                (-1.2 * r, 0.8 * r, 1),
                (1.2 * r, 0.8 * r, 5),
                (1.25 * r, 0.92 * r, 4),
                (1.4 * r, 0.92 * r, 3),
                (1.55 * r, 0.75 * r, 1),
            ],
            hydraulics,
            36,
        )
    spindle(
        prefix + "Cylinder" + side,
        source + side,
        a,
        axis,
        [
            (0, 0.8 * r, 1),
            (r * 0.9, 0.92 * r, 5),
            (1.1 * r, 1.03 * r, 3),
            (1.45 * r, 1.03 * r, 5),
            (1.6 * r, r, 3),
            (outer - 1.2 * r, r, 5),
            (outer - r, 1.08 * r, 4),
            (outer - 0.3 * r, 1.08 * r, 3),
            (outer - 0.2 * r, 0.92 * r, 1),
            (outer, 0.92 * r, 4),
        ],
        hydraulics,
    )
    spindle(
        prefix + "Piston" + side,
        target + side,
        b,
        -axis,
        [
            (0, 0.76 * r, 1),
            (0.65 * r, 0.98 * r, 5),
            (0.95 * r, 0.98 * r, 3),
            (1.1 * r, 0.70 * r, 1),
            (1.25 * r, 0.61 * r, 4),
            (inner, 0.61 * r, 4),
        ],
        hydraulics,
    )


if (PROFILE or {}).get("shortTubes"):
    # Prima pp. 55 and 59 show two upper stubs and one visible lower arm opening.
    # They mark physical bores only. The guide never names these three sockets.
    for tube, params in PROFILE["shortTubes"].items():
        pos, radius, length = params
        spindle(
            tube,
            PARENTS[tube],
            pos,
            (0, -1, 0),
            [
                (0, radius * 1.21, 1),
                (length * 0.14, radius * 1.21, 5),
                (length * 0.19, radius, 3),
                (length * 0.74, radius, 5),
                (length * 0.78, radius * 1.06, 3),
                (length * 0.96, radius * 1.06, 5),
                (length, radius, 3),
                (length, radius * 0.65, 5),
                (length * 0.93, radius * 0.6, 1),
                (length * 0.46, radius * 0.6, 6),
                (length * 0.41, radius * 0.54, 6),
            ],
            n=32,
        )


if MODEL == "Belial":
    # Rear running lights flank the central jet in the mission images.
    for side, sign in [(".L", 1), (".R", -1)]:
        spindle(
            "Vent" + side,
            "Chassis",
            (sign * 113, 200, 173),
            (0, 1, 0),
            [
                (-6, 16, 1),
                (9, 16, 5),
                (12, 15, 3),
                (13, 14, 5),
                (13, 12, 1),
                (11, 11, 6),
                (12, 10, 7),
            ],
            n=32,
        )


if MODEL == "Uziel":
    # The original geometry fused the rear plate into a spurious third arm.
    # Use the circular rear cover and twin ports visible in the guide.
    spindle(
        "Engine",
        "Chassis",
        (0, 99, 248),
        (0, 1, 0),
        [
            (-8, 92, 1),
            (1, 101, 2),
            (16, 101, 2),
            (20, 98, 4),
            (21, 93, 3),
            (23, 92, 1),
            (24, 92, 1),
            (27, 96, 3),
            (34, 96, 5),
            (36, 91, 3),
            (36, 82, 4),
            (30, 81, 1),
            (30, 75, 6),
            (37, 74, 2),
            (44, 73, 5),
            (47, 70, 4),
            (47, 64, 3),
            (43, 63, 1),
            (43, 49, 2),
            (46, 48, 3),
            (55, 47, 5),
            (58, 40, 4),
            (58, 33, 3),
            (56, 30, 1),
            (56, 25, 5),
            (62, 24, 4),
            (63, 20, 3),
            (61, 19, 1),
        ],
        n=80,
    )
    for side, sign in [(".L", 1), (".R", -1)]:
        spindle(
            "Jet" + side,
            "Chassis",
            (sign * 143, 94, 164),
            (0, 0, -1),
            [
                (-28, 24, 1),
                (-17, 31, 2),
                (9, 31, 2),
                (12, 30, 4),
                (13, 27, 1),
                (15, 27, 1),
                (15, 29, 7),
                (22, 29, 7),
                (22, 26, 1),
                (24, 26, 1),
                (26, 30, 5),
                (31, 30, 3),
                (34, 25, 5),
                (46, 23, 5),
                (48, 25, 3),
                (52, 25, 5),
                (54, 23, 4),
                (54, 18, 3),
                (51, 16, 1),
                (42, 16, 6),
                (41, 14, 3),
                (37, 13, 1),
                (37, 10, 6),
            ],
            n=56,
        )

if PROFILE:
    for name, (child, radius, half, _) in PROFILE["bearings"].items():
        if child in PROFILE["bodies"]:
            axis = PROFILE.get("bearingAxes", {}).get(name, (0, 0, 1))
            bearing(name, child, radius, half, axis)
        else:
            for side in (".L", ".R"):
                bearing(name + side, child + side, radius, half)
else:
    bearing("Turntable", "Chassis", 91.6, 14.3, (0, 0, 1))
for s, sign in [(".L", 1), (".R", -1)]:
    for name, child, radius, half in (
        []
        if PROFILE
        else [
            ("ShoulderAxle", "Shoulder", 35.3, 27.6),
            ("HipAxle", "Thigh", 31.6, 35.5),
            ("KneeAxle", "Shin", 29.3, 26.2),
            ("AnkleAxle", "Foot", 20.1, 26.6),
        ]
    ):
        bearing(name + s, child + s, radius, half)
    if HACKMAN or PROFILE:
        pin = json.loads((cache / "pins.json").read_text())[s]
        ram(s, pin["upper"], pin["lower"], pin["radius"])
        if "ankle" in pin:
            ankle = pin["ankle"]
            ram(
                s,
                ankle["upper"],
                ankle["lower"],
                ankle["radius"],
                "Ankle",
                "Shin",
                "Foot",
            )
    else:
        ram(s, (sign * 210, 136.2, -31.2), (sign * 210, 64.3, -171.35), 14.32)

if PROFILE:
    tree = {key: o.parent.name if o.parent else None for key, o in parts.items()}
    assert tree == PARENTS, set(tree.items()) ^ set(PARENTS.items())
bpy.context.view_layer.update()
for key, o in parts.items():
    assert (o.matrix_world.translation - Vector(origins[key] / 1000)).length < 1e-6
bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active = parts["Chassis"]
for scr in bpy.data.screens:
    for area in scr.areas:
        if area.type == "VIEW_3D":
            v = area.spaces.active
            v.overlay.show_overlays = False
            v.shading.color_type = "TEXTURE"
            v.region_3d.view_rotation = Vector((-1.6, -2.65, 0.65)).to_track_quat(
                "Z", "Y"
            )
            v.region_3d.view_distance = 1.75
sc.camera.location = (-1.6, -2.65, 0.65)
sc.camera.rotation_euler = (-sc.camera.location).to_track_quat("-Z", "Y").to_euler()
sc.render.filepath = f"//renders/{MODEL}.png"
print(
    "Objects",
    len(parts),
    "Triangles",
    sum(len(o.data.polygons) for o in parts.values()),
    flush=True,
)
bpy.ops.wm.save_as_mainfile(
    filepath=str(out / f"{MODEL}-Mechanical.blend"), compress=True
)
for o in parts.values():
    o.select_set(True)
bpy.ops.export_scene.gltf(
    filepath=str(out / f"{MODEL}-Mechanical.glb"),
    use_selection=True,
    export_format="GLB",
    export_animations=False,
    export_cameras=False,
    export_lights=False,
    export_yup=True,
    export_normals=True,
    export_image_format="AUTO",
)
