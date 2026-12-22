"""Blender 4.5: make a self-contained LOD selection scene and matching renders."""

import os
from pathlib import Path

import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[3] / "art/Uller"
out = root / "GameReady"
bpy.ops.wm.open_mainfile(
    filepath=str(root / "Mechanical/Uller-Mechanical.blend"),
    load_ui=False,
    use_scripts=False,
)
sc = bpy.context.scene
for ob in list(sc.objects):
    if ob.type == "MESH":
        bpy.data.objects.remove(ob, do_unlink=True)
for col in list(sc.collection.children):
    if not col.all_objects:
        bpy.data.collections.remove(col)
bpy.ops.outliner.orphans_purge(do_recursive=True)
sc.name = "Uller LODs"
sets = {}
for key in ["LOD0", "LOD1", "LOD2", "LOD3", "Collision"]:
    col = bpy.data.collections.new(key)
    sc.collection.children.link(col)
    sets[key] = col
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(
        filepath=str(out / key / f"Uller-{key}.glb"),
        merge_vertices=True,
        import_shading="NORMALS",
    )
    objects = set(bpy.data.objects) - old
    assert len(objects) == 49
    for o in objects:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
        if o.type == "EMPTY":
            o.empty_display_type = "PLAIN_AXES"
            o.empty_display_size = 0.015
        if key == "Collision":
            o.display_type = "WIRE"
        o.name = key + " | " + o.name
    print(
        key,
        "imported",
        sum(len(o.data.polygons) for o in objects if o.type == "MESH"),
        flush=True,
    )


def select(key):
    for name, c in sets.items():
        c.hide_render = c.hide_viewport = name != key
    bpy.context.view_layer.update()


def aim(pos, span, target=(0, 0, 0)):
    cam = sc.camera
    cam.location = Vector(pos) + Vector(target)
    cam.rotation_euler = (-Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = span


bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active = None
select("LOD0")
aim((1.75, -2.9, 0.69), 1.22)
bpy.ops.file.pack_all()
sc.render.filepath = "//renders/LOD0.png"
sc.render.resolution_x = sc.render.resolution_y = 900
sc.render.resolution_percentage = 100
sc.cycles.samples = 5
sc["Display"] = (
    "Enable one collection at a time for viewport and render. Collision is a separate wire proxy."
)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(out / "Uller-LODs.blend"), compress=True)
for k in os.getenv("RENDER", "LOD0 LOD1 LOD2 LOD3").split():
    select(k)
    aim((1.75, -2.9, 0.69), 1.22)
    sc.render.filepath = str(out / "renders" / f"{k}.png")
    bpy.ops.render.render(write_still=True)
    if k == "LOD0":
        for label, view, span, target in [
            ("back", (0, 3, 0.12), 1.13, (0, 0, 0)),
            ("port", (1.6, -2.5, 0.63), 0.307, (0.34, -0.052, 0.015)),
        ]:
            aim(view, span, target)
            sc.render.filepath = str(out / "renders" / f"{label}.png")
            bpy.ops.render.render(write_still=True)
