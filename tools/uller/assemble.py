"""Assemble rigid objects in Blender 4.5.3, keeping the original Hi3D material packed."""

import math
import os
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

root = Path(__file__).resolve().parents[2] / "art/Uller"
out = root / "Mechanical"
cache = Path(os.environ.get("ULLER_CACHE", out / "cache"))
bpy.ops.wm.open_mainfile(
    filepath=str(root / "Hi3D/Uller-Hi3D.blend"), load_ui=False, use_scripts=False
)
sc = bpy.context.scene
sc.name = "Uller | Mechanical"
bpy.context.preferences.filepaths.save_version = 0
(src,) = [o for o in sc.objects if o.type == "MESH"]
old = src.data
original = old.materials[0]
original.name = "Uller | Hi3D 8K"
bpy.data.objects.remove(src, do_unlink=True)
bpy.data.meshes.remove(old)


def collection(label):
    c = bpy.data.collections.new(label)
    sc.collection.children.link(c)
    return c


shells = collection("01 | Rigid shells")
repairs = collection("02 | Lower port and rear armor")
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
    metal("Recess", "272932", 0.63, 0.6),
    metal("Blue enamel", "395782", 0.48, 0.45),
    metal("Shaft", "8a8075", 0.78, 0.42),
    metal("Rim", "aca296", 0.75, 0.36),
    metal("Gunmetal", "494749", 0.77, 0.48),
    metal("Bore", "090a0c", 0.08, 0.84),
]
parts = {}
origins = {}
# Origins at the centers of the actual bosses. Camera looks from -Y.
layout = {
    "Pelvis": (None, (9.8, 130, 10)),
    "Chassis": ("Pelvis", (9.8, 114, 99.65)),
    "Canopy": ("Chassis", (10, 100, 322.09)),
}
for side in ["L", "R"]:
    l = side == "L"
    x = 180 if l else -162
    a = 339 if l else -319

    def register(name, parent, center, side=side):
        layout[name + "." + side] = (
            parent if parent in ["Chassis", "Pelvis"] else parent + "." + side,
            center,
        )

    register("Tower", "Chassis", (181.2 if l else -162.5, 181, 322.09))
    register(
        "Shoulder", "Chassis", (290.21 if l else -270.47, 132.3, 229.97 if l else 228.9)
    )
    register("Link", "Shoulder", (a, 106.9 if l else 115, 157.43 if l else 150.33))
    register("Pod", "Link", (a, 70 if l else 81, 121.36 if l else 106.36))
    register("Upper", "Pod", (343, -73.42, 60) if l else (-355, -101.57, 34))
    register("Lower", "Pod", (307.4, -73.42, -13.15) if l else (-354.2, -101.57, -27))
    register("Thigh", "Pelvis", (138.71 if l else -119.38, 129.47, 9.19 if l else 8.76))
    register("Shin", "Thigh", (x, 196.29 if l else 195.68, -156.49 if l else -156.11))
    register("Ankle", "Shin", (x, 95.87 if l else 96.09, -363.13 if l else -362.76))
    register("Foot", "Ankle", (x, 62, -399.87))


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


for key, (parent, center) in layout.items():
    s = np.load(cache / (key + ".npz"))
    p, f, m, u = [s[k] for k in ("p", "f", "m", "u")]
    # Small relief around the two curved bearing seats. Preserve the outer armor.
    x, y, z = p.T
    if key.startswith(("Thigh", "Shin")):
        line = -171.32 - 30.1 * np.exp(-(((y - 196) / 38) ** 2))
        z += (
            (1 if key.startswith("Thigh") else -1)
            * 1.15
            * np.clip(1 - abs(z - line) / 9, 0, 1)
        )
    if key.startswith(("Ankle", "Shin")):
        cx = 180 if key.endswith(".L") else -162
        line = -364.93 + 29.3 * np.exp(-(((y - 96) / 38) ** 2)) * np.clip(
            (67 - abs(x - cx)) / 15, 0, 1
        )
        z += (
            (1 if key.startswith("Shin") else -1)
            * 0.85
            * np.clip(1 - abs(z - line) / 9, 0, 1)
        )
    o = add(key, parent, center, shells, p, f, m, u)
    o["Hi3D surface triangles"] = int((m == 0).sum())
    o["Cut triangles"] = int((m > 0).sum())
    o["Origin in source space"] = (np.array(center) / 1000).tolist()


# Polygon rings are in a right-handed basis, ordered along their axis.
def solid(key, parent, center, axis, rings, materials, group, paint=False):
    basis = {
        "X": ((0, 1, 0), (0, 0, 1), (1, 0, 0)),
        "Y": ((-1, 0, 0), (0, 0, 1), (0, 1, 0)),
        "-Y": ((1, 0, 0), (0, 0, 1), (0, -1, 0)),
        "Z": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
    }[axis]
    v = []
    f = []
    tags = []

    def face(a, b, c, mat):
        f.append((a, b, c))
        tags.append(mat)

    for j, (depth, ring) in enumerate(rings):
        count = len(ring)
        start = len(v)
        v.extend((x, y, depth) for x, y in ring)
        if j:
            for i in range(count):
                a = start + i
                b = start + (i + 1) % count
                face(a - count, b - count, b, materials[j])
                face(a - count, b, a, materials[j])
    for i in range(1, count - 1):
        face(0, i + 1, i, materials[0])
        face(start, start + i, start + i + 1, materials[-1])
    v = np.asarray(v)
    f = np.asarray(f)
    pos = v @ np.asarray(basis) + center
    uv = None
    if paint:
        # The original blue pod side provides matching enamel, chips and PBR response.
        # Mirror one contiguous UV patch for the other inset. The flange uses steel.
        a, b = v[:, :2].T
        if key.endswith(".R"):
            a = -a
        ux = 0.02335 - 0.00034 * (b * 0.64) - 0.000428 * (a * 0.46 - 24)
        uy = 0.96723 - 0.00035 * (b * 0.64) + 0.000337 * (a * 0.46 - 24)
        uv = np.column_stack([ux, uy])[f]
        uv[np.asarray(tags) != 0] = 0
    return add(key, parent, center, group, pos, f, np.array(tags), uv)


def lathe(key, parent, center, axis, profile, group=joints, n=56):
    t = np.arange(n) * math.tau / n + math.pi / n
    xy = np.stack([np.cos(t), np.sin(t)], axis=1)
    return solid(
        key,
        parent,
        center,
        axis,
        [(depth, xy * r) for depth, r, _ in profile],
        [v[2] for v in profile] + [profile[-1][-1]],
        group,
    )


def rect(w, h, b):
    return [
        (-w + b, -h),
        (w - b, -h),
        (w, -h + b),
        (w, h - b),
        (w - b, h),
        (-w + b, h),
        (-w, h - b),
        (-w, -h + b),
    ]


for side in ["L", "R"]:
    x = 181.2 if side == "L" else -162.5
    key = "Tower." + side
    # A recessed gasket, chamfered perimeter, narrow reveal, blue plate and flush bolts.
    plate = [
        (-1.2, 47.7, 69.1, 9),
        (3.8, 47.7, 69.1, 9),
        (6.6, 45.4, 66.8, 8),
        (7.0, 43.3, 64.7, 7),
        (6.2, 42.7, 64.1, 7),
        (6.2, 41.8, 63.2, 6),
        (7.2, 41, 62.4, 6),
        (7.7, 40, 61.4, 5),
    ]
    solid(
        "Backplate." + side,
        key,
        (x, 242.43, 394),
        "Y",
        [(d, rect(w, h, b)) for d, w, h, b in plate],
        [1, 5, 2, 3, 1, 1, 5, 2, 0],
        repairs,
        True,
    )
    for i, (dx, dz) in enumerate([(-34, 54), (34, 54), (34, -54), (-34, -54)]):
        lathe(
            "Bolt" + str(i + 1) + "." + side,
            "Backplate." + side,
            (x + dx, 250, 394 + dz),
            "Y",
            [
                (-0.5, 3.4, 1),
                (0.4, 3.4, 5),
                (0.79, 2.8, 3),
                (0.79, 1.25, 4),
                (0.3, 1.15, 1),
            ],
            repairs,
            6,
        )
# The lower left collar terminates alongside the upper one. Recessed, closed inner bore.
lathe(
    "Port.L",
    "Lower.L",
    (307.4, -97.63, -13.15),
    "-Y",
    [
        (-0.7, 21.8, 5),
        (2.4, 21.8, 5),
        (4.5, 19.9, 3),
        (4.5, 16.4, 5),
        (6.1, 16.4, 1),
        (6.1, 17.2, 5),
        (12, 17.2, 3),
        (13.5, 15.7, 4),
        (13.5, 11.9, 3),
        (12, 10.6, 5),
        (0.35, 10.6, 6),
    ],
    repairs,
    80,
)


# Seats span the cut, with a central axle, two turned lips and recessed end faces.
def bearing(key, child, axis, r, length, offset=(0, 0, 0)):
    profile = [
        (-1, 0.72, 1),
        (-0.86, 0.88, 3),
        (-0.72, 0.88, 5),
        (-0.65, 0.97, 3),
        (-0.5, 0.97, 3),
        (-0.43, 1, 1),
        (0.43, 1, 5),
        (0.5, 0.97, 1),
        (0.65, 0.97, 3),
        (0.72, 0.88, 3),
        (0.86, 0.88, 5),
        (1, 0.72, 3),
    ]
    lathe(
        key,
        parts[child].parent.name,
        origins[child] + offset,
        axis,
        [(d * length, w * r, m) for d, w, m in profile],
    )


bearing("Turntable", "Chassis", "Z", 107, 10)
for side in ["L", "R"]:
    l = side == "L"
    for title, target, axis, r, half, off in [
        ("ShoulderAxle", "Shoulder", "X", 46, 16, (0, 0, 0)),
        ("HipAxle", "Thigh", "X", 57, 17, (0, 0, 0)),
        ("KneeAxle", "Shin", "X", 36, 36, (0, 0, 0)),
        ("AnkleAxle", "Ankle", "X", 24, 37, (0, 0, 0)),
        ("FootMount", "Foot", "Z", 39, 10, (0, 0, 0)),
        ("PodPin", "Pod", "X", 11, 13, (0, 0, 0)),
    ]:
        bearing(title + "." + side, target + "." + side, axis, r, half, off)
    # Inner shaft follows the sloping suspension link.
    k = "Link." + side
    delta = origins["Pod." + side] - origins[k]
    piston = lathe(
        "Rod." + side,
        k,
        origins[k] + delta * 0.5,
        "Z",
        [
            (-41, 8, 5),
            (-36, 10, 3),
            (-27, 10, 5),
            (-26, 8, 1),
            (26, 8, 4),
            (27, 10, 1),
            (34, 10, 3),
            (38, 8, 5),
        ],
    )
    piston.rotation_euler = Vector(delta).to_track_quat("Z", "Y").to_euler()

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
            v.region_3d.view_rotation = Vector((1.6, -2.65, 0.65)).to_track_quat(
                "Z", "Y"
            )
            v.region_3d.view_distance = 1.75
sc.camera.location = (1.6, -2.65, 0.65)
sc.camera.rotation_euler = (-sc.camera.location).to_track_quat("-Z", "Y").to_euler()
sc.render.filepath = "//renders/Uller.png"
print(
    "Objects",
    len(parts),
    "Triangles",
    sum(len(o.data.polygons) for o in parts.values()),
    flush=True,
)
bpy.ops.wm.save_as_mainfile(filepath=str(out / "Uller-Mechanical.blend"), compress=True)
for o in parts.values():
    o.select_set(True)
bpy.ops.export_scene.gltf(
    filepath=str(out / "Uller-Mechanical.glb"),
    use_selection=True,
    export_format="GLB",
    export_animations=False,
    export_cameras=False,
    export_lights=False,
    export_yup=True,
    export_normals=True,
    export_image_format="AUTO",
)
