"""Machine three removable, recessed Summoner end plates from the view landmarks.

Run after reference_rig.py, with Blender's bpy and numpy. Output stays separate
from the downloaded mesh, the bare reference rig, and the final deliveries.
"""

import json
from math import cos, pi, sin
from pathlib import Path

import bpy

# isort: split
import bmesh
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

OUT = Path(__file__).resolve().parents[2] / "tmp/summoner-reference"
SCALE = 1322
# Colour in sRGB, metallic fraction, roughness.
FINISH = {
    "shell": ("373838", 0.59, 0.54),
    "edge": ("686966", 0.67, 0.4),
    "inner": ("1f2222", 0.32, 0.74),
    "well": ("101212", 0.14, 0.84),
    "copper": ("866852", 0.48, 0.57),
    "lip": ("c69c73", 0.65, 0.4),
    "trim": ("adaba1", 0.71, 0.45),
    "bright": ("d8d2bd", 0.72, 0.32),
    "paint": ("da790e", 0.22, 0.53),
    "oxide": ("774016", 0.38, 0.63),
    "olive": ("40472a", 0.24, 0.58),
}


def finishes():
    for name, (color, metal, rough) in FINISH.items():
        m = bpy.data.materials.new(name)
        rgb = [int(color[k : k + 2], 16) / 255 for k in (0, 2, 4)]
        m.diffuse_color = [((x + 0.055) / 1.055) ** 2.4 for x in rgb] + [1]
        m.metallic, m.roughness = metal, rough
        m.use_nodes = True
        node = m.node_tree.nodes.get("Principled BSDF")
        for k, v in [
            ("Base Color", m.diffuse_color),
            ("Metallic", metal),
            ("Roughness", rough),
        ]:
            node.inputs[k].default_value = v


def radial(n, phase=0):
    return [
        (cos(2 * pi * i / n + phase), sin(2 * pi * i / n + phase)) for i in range(n)
    ]


class Plate:
    """XY in front-view pixels with Y up, depth increases toward the viewer."""

    def __init__(self, rig, name, parent, anchor, lod=None):
        self.lod = lod
        self.name, self.parent, self.anchor = name, parent, anchor
        self.origin = rig.data.bones["Socket." + anchor].head_local.copy()
        self.verts, self.faces, self.colors, self.holes = [], [], [], []

    def add(self, indices, paint):
        self.faces.append(indices)
        self.colors.append(paint)

    def lathe(self, shape, center, profile):
        # Profile runs back-to-front on the outside, rim-to-base in a bore.
        if self.lod is not None:
            shape, profile = self.lod(self.name, shape, profile)
        x, y = center
        prev = None
        for radius, depth, paint in profile:
            first = len(self.verts)
            self.verts.extend(
                Vector((x + radius * i, y + radius * j, depth)) for i, j in shape
            )
            row = list(range(first, len(self.verts)))
            if prev is None:
                start = row
            else:
                for k in range(len(row)):
                    self.add((prev[k - 1], prev[k], row[k], row[k - 1]), paint)
            prev = row
        return start, row

    def shell(self, shape, center, profile):
        bottom, self.edge = self.lathe(shape, center, profile)
        self.cap([bottom[::-1]], "inner")

    def bore(self, rig, key, shape, profile):
        delta = (rig.data.bones["Socket." + key].head_local - self.origin) * SCALE
        assert abs(delta.y) < 0.001
        opening, base = self.lathe(shape, (delta.x, delta.z), profile)
        self.cap([base], "well")
        self.holes.append((key, opening[::-1], -profile[-1][1]))

    def cap(self, boundaries, paint):
        refs = [index for loop in boundaries for index in loop]
        poly = [[self.verts[i] for i in loop] for loop in boundaries]
        assert (
            max(self.verts[i].z for i in refs) - min(self.verts[i].z for i in refs)
            < 0.001
        )
        tris = tessellate_polygon(poly)
        assert len(tris) == len(refs) + 2 * len(boundaries) - 4
        for tri in tris:
            self.add(tuple(refs[k] for k in tri), paint)

    def build(self, paint):
        self.cap([self.edge] + [loop for _, loop, _ in self.holes], paint)
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(
            [(v.x / SCALE, -v.z / SCALE, v.y / SCALE) for v in self.verts],
            [],
            self.faces,
        )
        names = sorted(set(self.colors))
        for n in names:
            mesh.materials.append(bpy.data.materials[n])
        for p, k in zip(mesh.polygons, self.colors):
            p.material_index = names.index(k)
        assert not mesh.validate()
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
        assert len(bm.verts) - len(bm.edges) + len(bm.faces) == 2
        assert min(f.calc_area() for f in bm.faces) > 1e-12
        assert bm.calc_volume(signed=True) > 0
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(obj)
        obj.location = self.origin
        obj["anchor"] = self.anchor
        obj["drive"] = self.parent
        obj["referenceOnly"] = True
        self.obj = obj
        return self


def shoulder(rig, lod=None):
    p = Plate(rig, "Drum", "Tower", "Bank05", lod)
    p.shell(
        radial(80),
        (0, 0),
        [
            (91, -98, None),
            (96, -93, "olive"),
            (96, -51, "shell"),
            (94, -48, "edge"),
            (94, -42, "inner"),
            (96, -40, "edge"),
            (96, -10, "shell"),
            (94, -6, "edge"),
            (92, -5, "shell"),
            (91, -4, "edge"),
            (74, -4, "shell"),
            (71, -7, "inner"),
            (71, -15, "inner"),
            (68, -15, "well"),
            (68, -8, "edge"),
            (66, -6, "lip"),
        ],
    )
    for n in range(1, 10):
        r = 15 if n == 5 else 12
        p.bore(
            rig,
            f"Bank{n:02d}",
            radial(32),
            [
                (r + 2, -6, None),
                (r + 1, -5, "lip"),
                (r, -6, "lip"),
                (r, -10, "shell"),
                (r - 1, -12, "inner"),
                (r - 1, -64, "inner"),
                (r - 2, -66, "well"),
            ],
        )
    return p.build("copper")


def left(rig, lod=None):
    p = Plate(rig, "LeftOctagon", "Pod.L", "MuzzleHigh.L", lod)
    p.shell(
        radial(8, pi / 8),
        (0, 0),
        [
            (66, -66, None),
            (71, -60, "olive"),
            (71, -42, "olive"),
            (69, -38, "oxide"),
            (69, -17, "paint"),
            (65, -13, "paint"),
            (63, -13, "oxide"),
            (63, -8, "shell"),
            (60, -5, "bright"),
            (54, -5, "trim"),
        ],
    )
    p.bore(
        rig,
        "MuzzleHigh.L",
        radial(8, pi / 8),
        [
            (53, -5, None),
            (49, -8, "edge"),
            (49, -13, "inner"),
            (46, -16, "shell"),
            (46, -48, "inner"),
            (44, -50, "well"),
        ],
    )
    return p.build("trim")


def right(rig, lod=None):
    p = Plate(rig, "RightDouble", "Pod.R", "MuzzleHigh.R", lod)
    outline = [
        (1, -0.69),
        (1, 0.69),
        (0.17, 1.42),
        (-0.17, 1.42),
        (-1, 0.69),
        (-1, -0.69),
        (-0.17, -1.42),
        (0.17, -1.42),
    ]
    p.shell(
        outline,
        (1, -19),
        [
            (54, -68, None),
            (57, -64, "olive"),
            (57, -51, "oxide"),
            (56, -46, "paint"),
            (54, -42, "paint"),
            (54, -23, "shell"),
            (52, -20, "bright"),
            (47, -20, "trim"),
            (45, -23, "edge"),
            (45, -28, "inner"),
        ],
    )
    for key, r, outer, depth in (
        ("MuzzleHigh.R", 17, 25, -56),
        ("MuzzleLow.R", 8, 12, -45),
    ):
        p.bore(
            rig,
            key,
            radial(40),
            [
                (outer + 2, -28, None),
                (outer + 1, -25, "inner"),
                (outer + 1, -8, "shell"),
                (outer, -6, "edge"),
                (outer, -4, "bright"),
                (r + 2, -4, "trim"),
                (r, -6, "bright"),
                (r, -10, "inner"),
                (r - 1, depth + 2, "inner"),
                (r - 2, depth, "well"),
            ],
        )
    return p.build("inner")


def main():
    bpy.ops.wm.open_mainfile(
        filepath=str(OUT / "Summoner-Reference.blend"), load_ui=False, use_scripts=False
    )
    rig = bpy.data.objects["Summoner"]
    bpy.context.scene.frame_set(0)
    finishes()
    plates = [shoulder(rig), left(rig), right(rig)]
    bpy.ops.object.select_all(action="DESELECT")
    for p in plates:
        p.obj.select_set(True)
    bpy.context.view_layer.objects.active = plates[0].obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(
        angle_limit=0.91, island_margin=0.002, margin_method="FRACTION"
    )
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.export_scene.gltf(
        filepath=str(OUT / "Summoner-Plates.glb"),
        use_selection=True,
        export_animations=False,
        export_extras=True,
    )
    records = {}
    for p in plates:
        obj = p.obj
        obj.data.calc_loop_triangles()
        obj.data.transform(Matrix.Translation(p.origin))
        obj.location = (0, 0, 0)
        group = obj.vertex_groups.new(name=p.parent)
        group.add(range(len(obj.data.vertices)), 1.0, "REPLACE")
        obj.modifiers.new("Rigid linkage", "ARMATURE").object = rig
        records[p.name] = {
            "drive": p.parent,
            "anchor": p.anchor,
            "triangles": len(obj.data.loop_triangles),
            "depths": {k: n for k, _, n in p.holes},
        }
    bpy.context.preferences.filepaths.save_version = 0
    target = OUT / "Summoner-PlateFit.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(target), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    rig = bpy.data.objects["Summoner"]
    graph = bpy.context.evaluated_depsgraph_get()
    coords = {k: b.head_local.copy() for k, b in rig.data.bones.items()}
    offsets = {
        k: rig.data.bones[r["drive"]].matrix_local.inverted()
        for k, r in records.items()
    }
    assert scene.frame_end == 1206
    max_error = 0
    for frame in range(scene.frame_end + 1):
        scene.frame_set(frame)
        ev = rig.evaluated_get(graph)
        for name, rec in records.items():
            obj = bpy.data.objects[name]
            posed = obj.evaluated_get(graph)
            move = ev.pose.bones[rec["drive"]].matrix @ offsets[name]
            for i in (0, len(obj.data.vertices) // 2, -1):
                diff = posed.data.vertices[i].co - move @ obj.data.vertices[i].co
                max_error = max(max_error, diff.length)
            for hole in rec["depths"]:
                key = "Socket." + hole
                drift = move @ coords[key] - ev.pose.bones[key].head
                max_error = max(max_error, drift.length)
    assert max_error < 3e-6, max_error
    # Check the actual exported glTF and ray-cast the bores after import.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(OUT / "Summoner-Plates.glb"))
    probes = 0
    for name, rec in records.items():
        obj = bpy.data.objects[name]
        mesh = obj.data
        assert len(mesh.polygons) == rec["triangles"]
        assert mesh.uv_layers.active and mesh.materials
        assert obj["anchor"] == rec["anchor"] and obj["drive"] == rec["drive"]
        inverse = obj.matrix_world.inverted()
        for hole, depth in rec["depths"].items():
            center = coords["Socket." + hole]
            radius = 32 if hole.endswith(".L") else (4 if hole == "MuzzleLow.R" else 8)
            for x, z in [(0, 0), (radius, 0), (-radius, 0), (0, radius), (0, -radius)]:
                start = inverse @ (center + Vector((x, -8, z)) / SCALE)
                hit, loc, normal, _ = obj.ray_cast(start, Vector((0, 1, 0)))
                assert (
                    hit
                    and normal.y < -0.99
                    and abs((loc - start).length * SCALE - 8 - depth) < 0.01
                ), (hole, normal, (loc - start).length * SCALE)
                probes += 1
    result = {
        "referenceOnly": True,
        "parts": records,
        "rayTests": probes,
        "samples": 1207,
        "maximumOffset": max_error,
    }
    (OUT / "plate-fit.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result)


if __name__ == "__main__":
    main()
