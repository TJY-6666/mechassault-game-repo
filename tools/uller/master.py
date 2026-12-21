"""Import the original GLB, pack textures, save a static Blender inspection copy and render views."""

from pathlib import Path

import bpy
from mathutils import Vector

src = Path(__file__).resolve().parents[2] / "art/Uller/Hi3D"
main = src / "Uller-Hi3D.blend"
views = src / "renders"
views.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(
    filepath=str(src / "Uller-Hi3D.glb"), merge_vertices=False, import_shading="SMOOTH"
)
scene = bpy.context.scene
(mesh,) = [ob for ob in scene.objects if ob.type == "MESH"]
mesh.name = "Uller"
print(
    "mesh",
    len(mesh.data.vertices),
    len(mesh.data.polygons),
    len(mesh.data.uv_layers),
    mesh.dimensions[:],
)
print(
    "materials",
    [(m.name, [n.type for n in m.node_tree.nodes]) for m in mesh.data.materials],
)
bpy.ops.file.pack_all()
for im in bpy.data.images:
    print(
        "image", im.name, im.size[:], im.colorspace_settings.name, bool(im.packed_file)
    )
scene.world = bpy.data.worlds.new("Studio")
scene.world.use_nodes = True
w = scene.world.node_tree.nodes.get("Background")
w.inputs[0].default_value = (0.64, 0.73, 0.88, 1)
w.inputs[1].default_value = 0.56
rig = bpy.data.collections.new("Studio")
scene.collection.children.link(rig)


def point(o, pos):
    o.location = pos
    o.rotation_euler = (-Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    rig.objects.link(o)
    o.hide_set(True)
    return o


for name, pos, power, size, rgb in [
    ("Key", (-1.45, -1.7, 1.9), 100, 1.65, (1, 0.9, 0.77)),
    ("Fill", (1.6, -1.15, 0.35), 48, 1.4, (0.66, 0.81, 1)),
    ("Rim", (0.45, 1.1, 1.45), 110, 1.2, (0.72, 0.86, 1)),
    ("Back", (-1.4, 1.1, 0.1), 45, 1.6, (1, 0.88, 0.74)),
    ("Front", (-0.65, -1, -0.6), 12, 1.0, (1, 0.91, 0.84)),
]:
    l = bpy.data.lights.new(name, "AREA")
    l.energy, l.shape, l.size, l.color = power, "DISK", size, rgb
    point(bpy.data.objects.new(name, l), pos)
cam = point(
    bpy.data.objects.new("Review", bpy.data.cameras.new("Review")), (-1.6, -2.65, 0.65)
)
scene.camera = cam
cam.data.type = "ORTHO"
cam.data.ortho_scale = 1.22
scene.render.engine = "CYCLES"
scene.cycles.samples = 10
scene.cycles.max_bounces = 3
scene.cycles.use_denoising = True
scene.render.resolution_percentage = 100
scene.render.resolution_x = scene.render.resolution_y = 1100
scene.view_settings.look = "AgX - Medium High Contrast"
scene.render.film_transparent = True
scene.use_nodes = True
nodes = scene.node_tree.nodes
nodes.clear()
rl = nodes.new("CompositorNodeRLayers")
bg = nodes.new("CompositorNodeAlphaOver")
bg.inputs[1].default_value = (0.035, 0.055, 0.082, 1)
out = nodes.new("CompositorNodeComposite")
scene.node_tree.links.new(rl.outputs["Image"], bg.inputs[2])
scene.node_tree.links.new(bg.outputs[0], out.inputs[0])
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            v = area.spaces.active
            v.overlay.show_overlays = False
            v.shading.color_type = "TEXTURE"
            v.region_3d.view_rotation = cam.rotation_euler.to_quaternion()
            v.region_3d.view_distance = 1.75
            v.region_3d.view_perspective = "ORTHO"
            v.clip_start = 0.001
            v.clip_end = 100
bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active = mesh
mesh.select_set(True)
scene.render.filepath = "//renders/Uller.png"
if not main.exists():
    bpy.ops.wm.save_as_mainfile(filepath=str(main), compress=True)
    print("saved", main, flush=True)
else:
    print("preserved existing file", main, flush=True)
for name, pos in [
    ("Uller", cam.location.copy()),
    ("front", (0, -3, 0)),
    ("left", (3, 0, 0)),
    ("right", (-3, 0, 0)),
    ("back", (0, 3, 0)),
]:
    cam.location = pos
    cam.rotation_euler = (-Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    if name != "Uller":
        scene.render.resolution_x = scene.render.resolution_y = 900
        scene.cycles.samples = 5
        cam.data.ortho_scale = 1.105
    scene.render.filepath = str(views / (name + ".png"))
    bpy.ops.render.render(write_still=True)
