"""构建 Owens 四视图关节标定工程。只含参考平面与可回放的机械骨架。"""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from solve import CLIPS, FPS, HYDRAULICS, OUT, REST, SIDES, VIEWS, pose, unit

FILE = OUT / "Owens-Fit.blend"
TO_BLEND = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)


def point(v):
    return Vector(TO_BLEND @ v)


def guides(scene):
    coll = bpy.data.collections.new("四视图 · 静止标定时打开")
    scene.collection.children.link(coll)
    for key, normal in zip(VIEWS, [(0, -1, 0), (0, 1, 0), (1, 0, 0), (-1, 0, 0)]):
        view = VIEWS[key]
        pixels = view["pixels"]
        image = bpy.data.images.load(str(OUT.parent / "Hi3D" / (key + ".png")))
        image.pack()
        image.filepath = "//../Hi3D/" + key + ".png"
        ref = bpy.data.objects.new(key, None)
        ref.empty_display_type = "IMAGE"
        ref.data = image
        ref.empty_display_size = 1254 / pixels
        ref.empty_image_depth = "BACK"
        ref.empty_image_side = "FRONT"
        ref.show_empty_image_only_axis_aligned = True
        ref.show_empty_image_perspective = False
        ref.hide_select = True
        ref.color[3] = 0.78
        rot = Vector(normal).to_track_quat("Z", "Y")
        ref.rotation_euler = rot.to_euler()
        ref.location = rot @ Vector(
            ((627 - view["center"]) / pixels, (view["ground"] - 627) / pixels, -0.75)
        )
        coll.objects.link(ref)
    coll.hide_viewport = True


def armature(scene):
    data = bpy.data.armatures.new("Owens · 装配轴线")
    obj = bpy.data.objects.new("Owens · 四图预定位", data)
    scene.collection.objects.link(obj)
    obj.show_in_front = True
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    data.display_type = "OCTAHEDRAL"
    bpy.ops.object.mode_set(mode="EDIT")

    def bone(name, a, b, parent=None, deform=True, palette="THEME04"):
        e = data.edit_bones.new(name)
        e.head = point(a)
        e.tail = point(b)
        if parent:
            e.parent = data.edit_bones[parent]
        e.use_deform = deform
        e.inherit_scale = "NONE"
        e.color.palette = palette

    bone("Root", [0, 0, 0], [0, 0, 0.15], deform=False, palette="THEME03")
    bone("Pelvis", REST["Pelvis"], REST["Torso"], "Root")
    bone("Torso", REST["Torso"], REST["Roof"], "Pelvis")
    for side in SIDES:
        s = "." + side

        def anchor(key, s=s):
            return REST[key + s]

        color = "THEME03" if side == "L" else "THEME02"
        for head, key, parent in [
            ("Hip", "Pelvis", "Pelvis"),
            ("Pod", "Torso", "Torso"),
        ]:
            bone("Axle." + head + s, REST[key], anchor(head), parent, False, color)
        bone(
            "Pod" + s,
            anchor("Pod"),
            anchor("Pod") + [0, 0, 0.13],
            "Torso",
            palette=color,
        )
        bone("Hip" + s, anchor("Hip"), anchor("Knee"), "Pelvis", palette=color)
        bone("Knee" + s, anchor("Knee"), anchor("Ankle"), "Hip" + s, palette=color)
        bone("Ankle" + s, anchor("Ankle"), anchor("Toe"), "Knee" + s, palette=color)
        bone("Heel" + s, anchor("Heel"), anchor("Toe"), "Ankle" + s, False, color)
        for pin, parent in (("PinA", "Hip"), ("PinB", "Knee")):
            bone(
                pin + s,
                anchor(pin),
                anchor(pin) + [0.018, 0, 0],
                parent + s,
                False,
                "THEME09",
            )
        for key, start, end, parent in (
            ("Cylinder", "PinA", "PinB", "Hip"),
            ("Piston", "PinB", "PinA", "Knee"),
        ):
            v = unit(anchor(end) - anchor(start))
            bone(
                key + s,
                anchor(start),
                anchor(start) + HYDRAULICS[key] * v,
                parent + s,
                True,
                "THEME09",
            )
    bpy.ops.object.mode_set(mode="POSE")
    for side in SIDES:
        s = "." + side
        for key, target in (("Cylinder", "PinB"), ("Piston", "PinA")):
            c = obj.pose.bones[key + s].constraints.new("DAMPED_TRACK")
            c.target = obj
            c.subtarget = target + s
            c.track_axis = "TRACK_Y"
    bpy.ops.object.mode_set(mode="OBJECT")
    return obj


def animate(rig, name, n, dx, dz):
    travel = np.array([dx, 0.0, dz])
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    act.use_frame_range = True
    act.frame_start, act.frame_end = 1, n + 1
    rig.animation_data_create().action = act
    rest = {
        b.name: TO_BLEND.T @ np.array(b.matrix_local)[:3, :3] for b in rig.data.bones
    }
    prev = {}
    for i in range(n + 1):
        t = i / n
        points, rots = pose(t, travel)
        for key, rotation in rots.items():
            b = rig.pose.bones[key]
            b.rotation_mode = "QUATERNION"
            parent = rots[b.parent.name] if b.parent else np.eye(3)
            q = Matrix(rest[key].T @ parent.T @ rotation @ rest[key]).to_quaternion()
            if key in prev and prev[key].dot(q) < 0:
                q.negate()
            prev[key] = q
            b.rotation_quaternion = q
            b.keyframe_insert("rotation_quaternion", frame=i + 1, group=key)
            if key in ("Root", "Pelvis"):
                dist = (
                    travel * t
                    if key == "Root"
                    else points[key] - REST[key] - travel * t
                )
                b.location = rest[key].T @ dist
                b.keyframe_insert("location", frame=i + 1, group=key)
    for curve in act.fcurves:
        for k in curve.keyframe_points:
            k.interpolation = "LINEAR"
    return act


def check():
    bpy.ops.wm.open_mainfile(filepath=str(FILE), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    rig = next(o for o in scene.objects if o.type == "ARMATURE")
    assert sum(bool(i.packed_file) for i in bpy.data.images) == 4
    assert all(o.type in ("ARMATURE", "EMPTY") for o in scene.objects)
    total = 0
    error = slip = vertical = seam = 0.0
    gap = []
    for name, n, dx, dz in CLIPS:
        rig.animation_data.action = bpy.data.actions[name]
        assert tuple(rig.animation_data.action.frame_range) == (1, n + 1)
        travel = np.array([dx, 0.0, dz])
        for i in range(4 * n + 1):
            scene.frame_set(i // 4 + 1, subframe=(i % 4) / 4)
            expected, _ = pose(i / (4 * n), travel)
            bones = rig.pose.bones
            for k, v in expected.items():
                if k == "Roof":
                    actual = bones["Torso"].tail
                elif k.startswith("Toe."):
                    actual = bones["Ankle" + k[3:]].tail
                else:
                    actual = bones[k].head
                delta = actual - point(v)
                if i % 4 == 0:
                    error = max(error, delta.length)
                if k.startswith(("Toe.", "Heel.")):
                    assert actual.z > -0.0001
                    if abs(v[1]) < 1e-8:
                        slip = max(slip, delta.xy.length)
                        vertical = max(vertical, abs(delta.z))
            if i == 0:
                start = {bone.name: bone.matrix.copy() for bone in bones}
            if i == 4 * n:
                for bone in bones:
                    end = bone.matrix.copy()
                    end.translation -= point(travel)
                    seam = max(seam, np.max(np.abs(np.array(end - start[bone.name]))))
            for side in SIDES:
                c, p = [bones[k + "." + side] for k in ("Cylinder", "Piston")]
                axis = p.head - c.head
                assert axis.normalized().dot((c.tail - c.head).normalized()) > 0.99999
                assert axis.normalized().dot((p.head - p.tail).normalized()) > 0.99999
                gap.append(c.length + p.length - axis.length)
            total += 1
    assert max(slip, vertical) < 0.0001 and seam < 1e-5
    assert error < 2e-6 and min(gap) > 0.015 and max(gap) < 0.14
    print(
        "复开验证",
        len(rig.data.bones),
        "骨",
        total,
        "采样，最大支撑点水平、垂直偏差",
        slip,
        vertical,
        "接缝差",
        seam,
        "整帧最大轴误差",
        error,
        "液压重叠范围",
        min(gap),
        max(gap),
    )


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "Owens · 运动适配研究"
    scene.render.fps = FPS
    scene.frame_start = 1
    scene.frame_end = CLIPS[0][1] + 1
    guides(scene)
    obj = armature(scene)
    actions = [animate(obj, *clip) for clip in CLIPS]
    obj.animation_data.action = actions[0]
    scene.frame_set(1)
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            region = area.spaces.active.region_3d
            region.view_distance = 1.76
            region.view_location = Vector((0, 0, 0.5))
            region.view_perspective = "ORTHO"
            region.view_rotation = Vector((-1, -1, 0.18)).to_track_quat("Z", "Y")
    OUT.mkdir(exist_ok=True, parents=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE), compress=True)
    check()


if __name__ == "__main__":
    main()
