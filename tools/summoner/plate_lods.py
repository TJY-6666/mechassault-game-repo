"""Build four end-plate meshes from the same mechanical sections and pivots.

Run in a fresh bpy process after reference_rig.py. The high master is untouched.
"""

import json
import struct

import bpy
import numpy as np

# isort: split
from faceplates import FINISH, OUT, SCALE, finishes, left, radial, right, shoulder
from mathutils import Vector

# A ring costs two triangles per angular step. Preserve the 8 flat sides on
# both arm plates. The drum and individual bores have independent tessellation.
STEPS = {
    80: (48, 32, 24, 16),
    32: (24, 16, 10, 8),
    40: (32, 20, 12, 8),
}

# Keep the seats and floors at full depth. Codes below index the corresponding
# lathe profiles in faceplates.py, from back to front or rim to floor.
SECTIONS = {
    ("Drum", 16): (
        None,
        (0, 1, 6, 8, 10, 11, 12, 13, 15),
        (0, 1, 6, 9, 10, 13, 15),
        (0, 1, 6, 10, 15),
    ),
    ("Drum", 7): (None, (0, 1, 2, 4, 6), (0, 2, 4, 6), (0, 2, 6)),
    ("LeftOctagon", 10): (
        None,
        (0, 1, 2, 4, 5, 7, 8, 9),
        (0, 1, 2, 4, 5, 8, 9),
        (0, 1, 4, 5, 9),
    ),
    ("LeftOctagon", 6): (None, (0, 1, 3, 4, 5), (0, 1, 3, 5), (0, 1, 5)),
    ("RightDouble", 10): (
        None,
        (0, 1, 3, 4, 5, 6, 7, 9),
        (0, 1, 3, 5, 6, 7, 9),
        (0, 1, 3, 5, 7, 9),
    ),
    ("RightDouble", 10, "bore"): (
        None,
        (0, 1, 2, 4, 5, 6, 7, 9),
        (0, 2, 4, 5, 6, 9),
        (0, 4, 5, 9),
    ),
}


def simplify(level):
    def profile(name, shape, rings):
        key = (name, len(rings))
        if name == "RightDouble" and len(shape) != 8:
            key += ("bore",)
        if len(shape) != 8:
            shape = radial(STEPS[len(shape)][level])
        keep = SECTIONS[key][level]
        if keep:
            rings = [rings[i] for i in keep]
        return shape, rings

    return profile


def atlas():
    """One indexed colour and metallic/roughness pair, no external images."""
    material = bpy.data.materials.new("Plate finishes")
    material.use_nodes = True
    graph = material.node_tree
    shader = graph.nodes.get("Principled BSDF")
    source = graph.nodes.new("ShaderNodeUVMap")
    source.uv_map = "Palette"
    material.use_backface_culling = True
    for is_data in (False, True):
        tex = graph.nodes.new("ShaderNodeTexImage")
        im = bpy.data.images.new(
            "Plate MR" if is_data else "Plate Base",
            64,
            64,
            alpha=False,
            is_data=is_data,
        )
        values = np.zeros((4, 4, 4), dtype=np.float32)
        values[:, :, 3] = 1
        for i, (hexcode, metal, roughness) in enumerate(FINISH.values()):
            rgb = [int(hexcode[k : k + 2], 16) / 255.0 for k in (0, 2, 4)]
            values[i // 4, i % 4, :3] = (1, roughness, metal) if is_data else rgb
        im.pixels.foreach_set(values.repeat(16, 0).repeat(16, 1).ravel())
        im.update()
        im.pack()
        tex.image = im
        graph.links.new(source.outputs["UV"], tex.inputs["Vector"])
        tex.interpolation = "Closest"
        if is_data:
            split = graph.nodes.new("ShaderNodeSeparateColor")
            graph.links.new(tex.outputs["Color"], split.inputs[0])
            for name, channel in (("Roughness", 1), ("Metallic", 2)):
                graph.links.new(split.outputs[channel], shader.inputs[name])
        else:
            graph.links.new(tex.outputs["Color"], shader.inputs["Base Color"])
    return material


def assign(plates):
    mat = atlas()
    bpy.ops.object.select_all(action="DESELECT")
    for plate in plates:
        plate.obj.select_set(True)
    bpy.context.view_layer.objects.active = plates[0].obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(
        angle_limit=0.91, island_margin=0.002, margin_method="FRACTION"
    )
    bpy.ops.object.mode_set(mode="OBJECT")
    for plate in plates:
        mesh = plate.obj.data
        assert len(mesh.uv_layers) == 1
        mesh.uv_layers.new(name="Finish")
        uv, mapping = mesh.uv_layers
        uv.name = "Palette"
        mapping.name = "Unwrapped"
        for face in mesh.polygons:
            cell = list(FINISH).index(mesh.materials[face.material_index].name)
            for idx in face.loop_indices:
                u, v = uv.data[idx].uv
                mapping.data[idx].uv = (
                    (cell % 4 + 0.25 + 0.5 * u) / 4,
                    (cell // 4 + 0.25 + 0.5 * v) / 4,
                )
        # In glTF, TEXCOORD_0 drives the two maps, TEXCOORD_1 keeps the UV
        # layout for a later bake after fitting the original mesh.
        uv_values = np.empty(2 * len(mesh.loops), np.float32)
        cells = np.empty_like(uv_values)
        uv.data.foreach_get("uv", uv_values)
        mapping.data.foreach_get("uv", cells)
        uv.data.foreach_set("uv", cells)
        mapping.data.foreach_set("uv", uv_values)
        mesh.uv_layers.active_index = 0
        uv.active_render = True
        mesh.materials.clear()
        mesh.materials.append(mat)


def inspect(path):
    raw = path.read_bytes()
    doc = json.loads(raw[20 : 20 + struct.unpack_from("<I", raw, 12)[0]])
    assert len(doc["materials"]) == 1 and len(doc["images"]) == 2
    assert all("bufferView" in image for image in doc["images"])
    pbr = doc["materials"][0]["pbrMetallicRoughness"]
    for k in ("metallicRoughnessTexture", "baseColorTexture"):
        assert pbr[k].get("texCoord", 0) == 0
    assert len(doc["meshes"]) == 3
    for mesh in doc["meshes"]:
        (prim,) = mesh["primitives"]
        assert {"TEXCOORD_0", "TEXCOORD_1", "NORMAL"} <= prim["attributes"].keys()
    return len(raw)


def export(level):
    bpy.ops.wm.open_mainfile(
        filepath=str(OUT / "Summoner-Reference.blend"), load_ui=False, use_scripts=False
    )
    rig = bpy.data.objects["Summoner"]
    finishes()
    plates = [build(rig, simplify(level)) for build in (shoulder, left, right)]
    assign(plates)
    path = OUT / f"Summoner-Plates-LOD{level}.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(path),
        use_selection=True,
        export_extras=True,
        export_animations=False,
        export_image_format="AUTO",
    )
    print("LEVEL", level, inspect(path), flush=True)
    return path


def cast(obj, start, direction):
    hit, loc, normal, _ = obj.ray_cast(start, direction)
    assert hit, (obj.name, start)
    assert normal.dot(direction) < -0.98
    return (loc - start).length * SCALE


def silhouettes(obj):
    """Orthographic samples in the part's local space, every two drawing pixels."""
    bounds = {
        "Drum": (0, 0, -50, 116),
        "LeftOctagon": (0, 0, -32, 85),
        "RightDouble": (1, -19, -34, 92),
    }
    x, y, z, size = bounds[obj.name]
    center = Vector((x, -z, y)) / SCALE
    masks = []
    for view in ((0, 1, 0), (1, 0, 0), (0.76, 1.0, -0.4), (-1, 0.6, 0.35)):
        axis = Vector(view).normalized()
        u = axis.cross(Vector((0, 0, 1))).normalized() * (2 / SCALE)
        v = u.cross(axis)
        origin = center - 0.3 * axis
        line = range(-size // 2, size // 2 + 1)
        mask = np.array(
            [obj.ray_cast(origin + i * u + j * v, axis)[0] for i in line for j in line]
        )
        assert mask.any()
        masks.append(mask)
    return masks


def validate(path, coords, parts, master=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
    assert set(bpy.data.objects.keys()) == set(parts)
    masks = {}
    totals = {
        "triangles": 0,
        "rayTests": 0,
        "bytes": path.stat().st_size,
        "details": {},
    }
    for name, expected in parts.items():
        obj = bpy.data.objects[name]
        mesh = obj.data
        assert obj["anchor"] == expected["anchor"] and obj["drive"] == expected["drive"]
        assert (obj.location - coords["Socket." + obj["anchor"]]).length < 1e-6
        if master is not None:
            assert len(mesh.materials) == 1 and len(mesh.uv_layers) == 2
            points = np.empty(len(mesh.loops) * 2, np.float32)
            mesh.uv_layers[0].data.foreach_get("uv", points)
            points = points.reshape(-1, 3, 2) * 4
            # Every triangle must address a single tile, with an inset for filtering.
            assert (np.ptp(np.floor(points), axis=1) == 0).all()
            assert np.all((points % 1 >= 0.249) & (points % 1 <= 0.751))
        masks[name] = silhouettes(obj)
        count = len(mesh.polygons)
        totals["triangles"] += count
        inverse = obj.matrix_world.inverted()
        for hole, depth in expected["depths"].items():
            center = coords["Socket." + hole]
            radius = 32 if hole.endswith(".L") else (4 if hole == "MuzzleLow.R" else 8)
            for x, z in [(0, 0), (radius, 0), (-radius, 0), (0, radius), (0, -radius)]:
                start = inverse @ (center + Vector((x, -8, z)) / SCALE)
                projected = cast(obj, start, Vector((0, 1, 0))) - 8
                assert abs(projected - depth) < 0.01, (hole, depth, projected)
                totals["rayTests"] += 1
        if master is not None:
            scores = [
                round(float((a & b).sum() / (a | b).sum()), 5)
                for a, b in zip(master[name], masks[name], strict=True)
            ]
            totals["details"][name] = {"triangles": count, "silhouetteIoU": scores}
            assert min(scores) > 0.93, (name, scores)
    return totals, masks


def main():
    files = [export(level) for level in range(4)]
    bpy.ops.wm.open_mainfile(
        filepath=str(OUT / "Summoner-Reference.blend"), load_ui=False, use_scripts=False
    )
    coords = {
        k: b.head_local.copy()
        for k, b in bpy.data.objects["Summoner"].data.bones.items()
    }
    parts = json.loads((OUT / "plate-fit.json").read_text())["parts"]
    base, masks = validate(OUT / "Summoner-Plates.glb", coords, parts)
    assert base["triangles"] == sum(row["triangles"] for row in parts.values())
    report = {
        "referenceOnly": True,
        "views": ["front", "side", "highOblique", "lowOblique"],
        "sourceTriangles": base["triangles"],
        "levels": [],
    }
    last = base["triangles"]
    for path in files:
        result, _ = validate(path, coords, parts, masks)
        assert result["triangles"] < last and result["rayTests"] == 60
        last = result["triangles"]
        report["levels"].append(result)
    (OUT / "plate-lods.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report)


if __name__ == "__main__":
    main()
