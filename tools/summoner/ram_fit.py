"""Build and test the Summoner knee mechanisms against all reference motions.

Use Blender Python after reference_rig.py and faceplates.py. No Hi3D input is
required and no production mesh is written.
"""

import json
from pathlib import Path
from types import SimpleNamespace

import bpy

# isort: split
import bmesh
import numpy as np
from faceplates import OUT, SCALE, finishes
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from plate_lods import assign
from ram import make

SIDES = (".L", ".R")
R = 14.4 / SCALE
RATIOS = json.loads(Path(__file__).with_name("chassis.json").read_text())["ramLength"][
    "knee"
]
TAGS = ("Master", "LOD0", "LOD1", "LOD2", "LOD3")
BLEND = OUT / "Summoner-Linkage.blend"


def part(name, origin, vertices, faces, colors, drive, anchor):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    names = sorted(set(colors))
    for paint in names:
        mesh.materials.append(bpy.data.materials[paint])
    for p, paint in zip(mesh.polygons, colors, strict=True):
        p.material_index = names.index(paint)
        p.use_smooth = True
    assert not mesh.validate()
    mesh.set_sharp_from_angle(angle=np.deg2rad(34))
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = origin
    obj["referenceOnly"] = True
    obj["anchor"], obj["drive"] = anchor, drive
    return obj


def create(tag, level):
    source = OUT / ("Summoner-Reference.blend" if level else "Summoner-PlateFit.blend")
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    if level:
        finishes()
    rig = bpy.data.objects["Summoner"]
    bpy.context.scene.frame_set(0)
    objects = []
    for side in SIDES:
        a, b = [
            rig.data.bones[k + side].head_local.copy() for k in ("UpperPin", "LowerPin")
        ]
        for kind, origin, v, f, c in make(a, b, R, RATIOS, level):
            drive = {"UpperPin": "Thigh", "LowerPin": "Shin"}.get(kind, kind)
            anchor = "UpperPin" if kind in ("UpperPin", "Cylinder") else "LowerPin"
            obj = part(kind + side, origin, v, f, c, drive + side, anchor + side)
            objects.append(obj)
    assign([SimpleNamespace(obj=o) for o in objects])
    path = OUT / f"Summoner-Rams-{tag}.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(path),
        use_selection=True,
        export_extras=True,
        export_animations=False,
        export_image_format="AUTO",
    )
    if not level:
        for obj in objects:
            obj.data.transform(Matrix.Translation(obj.location))
            obj.location = (0, 0, 0)
            group = obj.vertex_groups.new(name=obj["drive"])
            group.add(range(len(obj.data.vertices)), 1, "REPLACE")
            obj.modifiers.new("Rigid linkage", "ARMATURE").object = rig
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(BLEND), compress=True)
    return path


def verify_blend():
    bpy.ops.wm.open_mainfile(filepath=str(BLEND), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    graph = bpy.context.evaluated_depsgraph_get()
    rig = bpy.data.objects["Summoner"]
    objects = [o for o in scene.objects if o.type == "MESH"]
    assert len(objects) == 11 and scene.frame_end == 1206
    inverse = {k: b.matrix_local.inverted() for k, b in rig.data.bones.items()}
    errors = []
    for i in range(scene.frame_end + 1):
        scene.frame_set(i)
        ev = rig.evaluated_get(graph)
        for obj in objects:
            posed = obj.evaluated_get(graph)
            key = obj["drive"]
            move = ev.pose.bones[key].matrix @ inverse[key]
            for j in (0, len(obj.data.vertices) // 2, -1):
                errors.append(
                    (posed.data.vertices[j].co - move @ obj.data.vertices[j].co).length
                )
    assert max(errors) < 3e-6, max(errors)
    return {k: b.head_local.copy() for k, b in rig.data.bones.items()}, max(errors)


def load_motion():
    info = json.loads((OUT / "points.json").read_text())
    n, keys = info["names"], info["drives"]
    xyz = np.fromfile(OUT / "points.bin", "<f4").reshape(-1, len(n), 3).astype(float)
    rot = (
        np.fromfile(OUT / "axes.bin", "<f4").reshape(-1, len(keys), 3, 3).astype(float)
    )
    assert len(xyz) == len(rot) == sum(c["frames"] + 1 for c in info["clips"])
    # Convert exported glTF transforms back to Blender coordinates.
    C = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])
    points = {k: xyz[:, i] @ C.T for i, k in enumerate(n)}
    rotations = {k: C @ rot[:, i] @ C.T for i, k in enumerate(keys)}
    return points, rotations


def validate_mesh(obj):
    m = obj.data
    assert len(m.uv_layers) == 2 and len(m.materials) == 1
    cells = np.array([v.uv[:] for v in m.uv_layers[0].data]).reshape(-1, 3, 2) * 4
    assert np.all(np.ptp(np.floor(cells), axis=1) == 0)
    assert np.min(cells % 1) > 0.248 and np.max(cells % 1) < 0.752
    bm = bmesh.new()
    bm.from_mesh(m)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-7)
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
    assert len(bm.verts) - len(bm.edges) + len(bm.faces) == 2
    assert min(f.calc_area() for f in bm.faces) > 1e-13
    assert bm.calc_volume(signed=True) > 0
    bm.free()
    return len(m.polygons)


def cast_bore(obj, axis, length):
    # Five parallel rays per cylinder must reach the blind floor. Inspect
    # the minimum radius of the actual polygonal bore as well as its depth.
    a = Vector(axis)
    u = a.cross(Vector((1, 0, 0))).normalized()
    v = a.cross(u)
    for offset in (Vector((0, 0, 0)), u, -u, v, -v):
        hit, loc, normal, _ = obj.ray_cast(a * (length + R) + offset * (0.54 * R), -a)
        assert hit and normal.dot(a) > 0.999
        assert abs(loc.dot(a) - 2.34 * R) < 1e-6
    radius = float("inf")
    for k in range(64):
        t = k * np.pi / 32
        direction = u * np.cos(t) + v * np.sin(t)
        hit, loc, normal, _ = obj.ray_cast(a * (length - 0.2 * R), direction)
        assert hit and normal.dot(direction) < -0.8
        radius = min(radius, loc.dot(direction))
    return radius


def validate(path, coords, points, rot):
    raw = path.read_bytes()
    doc = json.loads(raw[20 : 20 + int.from_bytes(raw[12:16], "little")])
    assert len(doc["meshes"]) == 8 and len(doc["materials"]) == 1
    assert len(doc["images"]) == 2 and all("bufferView" in m for m in doc["images"])
    pbr = doc["materials"][0]["pbrMetallicRoughness"]
    assert pbr["baseColorTexture"]["index"] != pbr["metallicRoughnessTexture"]["index"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
    objects = bpy.data.objects
    assert len(objects) == 8
    tris = {o.name: validate_mesh(o) for o in objects}
    for obj in objects:
        assert (obj.location - coords[obj["anchor"]]).length < 1e-6
        assert obj["drive"] in rot and obj["referenceOnly"]
    report = {
        "triangles": sum(tris.values()),
        "parts": tris,
        "bytes": len(raw),
        "travel": {},
    }
    for side in SIDES:
        upper, lower = "UpperPin" + side, "LowerPin" + side
        barrel, rod = "Cylinder" + side, "Piston" + side
        ref = np.array(coords[lower] - coords[upper])
        direction = ref / np.linalg.norm(ref)
        span = points[lower] - points[upper]
        distance = np.linalg.norm(span, axis=1)
        diffs = []
        lengths = []
        for label, axis, ratio in zip((barrel, rod), (direction, -direction), RATIOS):
            obj = objects[label]
            p = np.array([v.co[:] for v in obj.data.vertices])
            length = float(np.max(p @ axis))
            assert abs(length - ratio * np.linalg.norm(ref)) < 1e-6
            lengths.append(length)
            diffs.append(
                np.linalg.norm(
                    rot[label] @ direction - span / distance[:, None], axis=1
                )
            )
            if label == rod:
                stem = p[p @ axis > 2.24 * R]
                radius = np.linalg.norm(np.cross(stem, axis), axis=1).max()
                assert abs(radius - 0.54 * R) < 1e-6
        cylinder_length, rod_length = lengths
        inner = cast_bore(objects[barrel], direction, cylinder_length)
        error = np.max(diffs)
        # Inscribed radius of the coarsest polygon bounds the clearance for
        # every rotation of the rod. Check both end stops on all samples.
        clearance = (
            min(inner, 0.68 * R * np.cos(np.pi / 8)) - radius - error * sum(lengths)
        )
        overlap = sum(lengths) - distance
        floor = distance - rod_length - 2.34 * R
        collar = distance - cylinder_length - 2.23 * R
        assert error < 1e-5 and clearance > 0
        assert overlap.min() > R and min(floor.min(), collar.min()) > R
        # Test actual exported triangles at travel limits and pin tilt extrema.
        tests = {int(distance.argmin()), int(distance.argmax()), 0}
        for k in ("Shin", "Thigh"):
            angle = np.einsum(
                "ij,ij->i", rot[k + side][:, :, 0], span / distance[:, None]
            )
            tests.update([int(angle.argmin()), int(angle.argmax())])
        for i in sorted(tests):
            trees = {}
            for key in (upper, lower, barrel, rod):
                obj = objects[key]
                m = obj.data
                p = np.array([v.co[:] for v in m.vertices])
                positions = p @ rot[obj["drive"]][i].T + points[obj["anchor"]][i]
                trees[key] = BVHTree.FromPolygons(
                    positions, [f.vertices[:] for f in m.polygons], all_triangles=True
                )
            for first, second in ((upper, barrel), (lower, rod), (rod, barrel)):
                assert not trees[first].overlap(trees[second]), (path, i, first, second)
        report["travel"][side] = {
            "samples": len(distance),
            "intersectionChecks": 3 * len(tests),
            "barrel": cylinder_length * SCALE,
            "rod": rod_length * SCALE,
            "boreDepth": (cylinder_length - 2.34 * R) * SCALE,
            "axisError": float(error),
            "minRadialClearanceBound": float(clearance * SCALE),
            "overlapRange": [float(x * SCALE) for x in (overlap.min(), overlap.max())],
            "floorClearance": float(floor.min() * SCALE),
            "collarClearance": float(collar.min() * SCALE),
        }
    return report


def main():
    paths = [create(tag, i) for i, tag in enumerate(TAGS)]
    coords, error = verify_blend()
    points, rot = load_motion()
    report = {
        "referenceOnly": True,
        "radius": R * SCALE,
        "scale": SCALE,
        "ratios": RATIOS,
        "blendVertexError": error,
        "levels": [],
    }
    for path in paths:
        result = validate(path, coords, points, rot)
        if report["levels"]:
            assert result["triangles"] < report["levels"][-1]["triangles"]
        report["levels"].append(result)
        print("PASS", path.name, result["triangles"], result["travel"], flush=True)
    (OUT / "ram-fit.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
