"""Blender 4.5: make a self-contained LOD selection scene and matching renders."""

import json
import os
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(1, str(Path(__file__).resolve().parents[1]))
from variant import ART, GROUP_COUNT, MODEL, PART_COUNT

root = ART
out = root / "GameReady"
bpy.ops.wm.open_mainfile(
    filepath=str(root / f"Mechanical/{MODEL}-Mechanical.blend"),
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
sc.name = f"{MODEL} LODs"
sets = {}
for key in ["LOD0", "LOD1", "LOD2", "LOD3", "Collision"]:
    col = bpy.data.collections.new(key)
    sc.collection.children.link(col)
    sets[key] = col
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(
        filepath=str(out / key / f"{MODEL}-{key}.glb"),
        merge_vertices=True,
        import_shading="NORMALS",
    )
    objects = set(bpy.data.objects) - old
    assert len(objects) == PART_COUNT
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
aim((-1.75, -2.9, 0.69), 1.22)
bpy.ops.file.pack_all()
sc.render.filepath = "//renders/LOD0.png"
sc.render.resolution_x = sc.render.resolution_y = 900
sc.render.resolution_percentage = 100
sc.cycles.samples = 5
sc["Display"] = (
    "Enable one collection at a time for viewport and render. Collision is a separate wire proxy."
)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(out / f"{MODEL}-LODs.blend"), compress=True)
bpy.ops.wm.open_mainfile(
    filepath=str(out / f"{MODEL}-LODs.blend"), load_ui=False, use_scripts=False
)
sc = bpy.context.scene
sets = {name: bpy.data.collections[name] for name in sets}
stats = json.loads((out / "stats.json").read_text())
for name, c in sets.items():
    actual = [ob for ob in c.objects if ob.type == "MESH"]
    assert len(c.objects) == PART_COUNT and len(actual) == GROUP_COUNT
    assert sum(len(ob.data.polygons) for ob in actual) == stats[name]["triangles"]
    assert c.hide_render == c.hide_viewport == (name != "LOD0")
assert sum(bool(im.packed_file) for im in bpy.data.images) == 12
print(f"复开 {MODEL} 四级及碰撞集合通过", flush=True)
for k in os.getenv("RENDER", "LOD0 LOD1 LOD2 LOD3").split():
    select(k)
    if MODEL in {"Thor", "Summoner"}:
        aim((1.86, -3.2, 0.71), 1.28, (0, 0, 0.015))
    elif MODEL in {"Vulture", "Mad Dog", "Mad Cat", "Timber Wolf", "Atlas", "Prometheus", "Ragnarok", "Ymir", "Catapult", "Bowman"}:
        aim((-1.75, -2.9, 0.69), 1.31, (0, 0, 0.025))
    else:
        aim((-1.75, -2.9, 0.69), 1.22)
    sc.render.filepath = str(out / "renders" / f"{k}.png")
    bpy.ops.render.render(write_still=True)
    if k == "LOD0":
        for label, view, span, target in [
            ("back", (0, 3, 0.12), 1.13, (0, 0, 0)),
            ("pod", (1.42, -2.91, 0.29), 0.446, (0.184, 0.016, 0.369))
            if MODEL in {"Thor", "Summoner"}
            else ("pod", (1.13, -2.8, 0.12), 0.491, (0.215, 0.062, 0.387))
            if MODEL in {"Catapult", "Bowman"}
            else ("pod", (1.03, -2.5, 0.89), 0.52, (0.247, -0.033, 0.30))
            if MODEL in {"Vulture", "Mad Dog", "Mad Cat", "Timber Wolf", "Atlas", "Prometheus", "Ragnarok", "Ymir"}
            else ("pod", (2, -1.98, 0.43), 0.57, (0.39, -0.116, 0.26))
            if MODEL in {"Uziel", "Belial"}
            else ("pod", (1.45, -2.3, 0.3), 0.42, (0.446, -0.186, 0.075))
            if MODEL in {"Cougar", "Puma"}
            else ("pod", (1.05, -2.8, 1.43), 0.408, (0.377, 0.01, 0.295)),
        ]:
            aim(view, span, target)
            sc.render.filepath = str(out / "renders" / f"{label}.png")
            bpy.ops.render.render(write_still=True)
