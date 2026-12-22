"""Editable hinge controls in Blender, no add-on or Python callbacks at playback."""

from math import radians

import bpy
from mathutils import Vector
from parts import MUZZLE, SIDES, anchors, world


def point(v):
    x, y, z = v
    return Vector((x, -z, y))


def skeleton(scene):
    data = bpy.data.armatures.new("Uller")
    rig = bpy.data.objects.new("Uller | Controls", data)
    scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    rig.show_in_front = True
    data.display_type = "STICK"
    data.show_names = False
    for name in ["Control", "Mechanism", "Sockets", "Targets"]:
        c = data.collections.new(name)
        c.is_visible = name == "Control"
    bpy.ops.object.mode_set(mode="EDIT")
    groups = {}

    def add(name, pos, parent=None, tail=None, group="Mechanism", deform=True):
        b = data.edit_bones.new(name)
        b.head = point(pos)
        b.tail = point(tail) if tail is not None else b.head + Vector((0, 0.045, 0))
        if parent:
            b.parent = data.edit_bones[parent]
        # Align the local X axis of each sagittal hinge to its real cross-pin.
        b.align_roll(Vector((1, 0, 0)).cross(b.tail - b.head))
        b.use_deform = deform
        b.inherit_scale = "NONE"
        groups[name] = group

    def socket(name, parent, pos, back=False):
        x, y, z = pos
        add(
            "Socket." + name,
            pos,
            parent,
            (x, y, z + (-0.035 if back else 0.035)),
            "Sockets",
            False,
        )

    add("Root", (0.0098, -0.501, -0.13), group="Control", deform=False)
    add("Pelvis", world("Pelvis"), "Root", group="Control")
    add("Chassis", world("Chassis"), "Pelvis", group="Control")
    socket("Camera", "Chassis", (0.010, 0.295, 0.146))
    socket("Exhaust", "Chassis", (0.010, 0.224, -0.312), True)
    socket("Damage.Core", "Chassis", (0.01, 0.19, 0.141))
    for s in SIDES:
        shoulder, link, pod = [world(k + s) for k in ("Shoulder", "Link", "Pod")]
        add("Shoulder" + s, shoulder, "Chassis", group="Control")
        add("Link" + s, link, "Shoulder" + s, pod)
        add("Rod" + s, pod, "Link" + s, pod + (pod - link) * 0.45)
        add("Pod" + s, pod, "Rod" + s, group="Control")
        socket("Damage.Arm" + s, "Pod" + s, world("Upper" + s))
        for k in ("Upper", "Lower"):
            name = k + s
            add(name, world(name), "Pod" + s, group="Control")
            socket("Mount." + name, "Pod" + s, world(name))
            socket("Muzzle." + name, name, MUZZLE[name])
        thigh, shin, ankle = [world(k + s) for k in ("Thigh", "Shin", "Ankle")]
        thigh[0] = shin[0]  # move along the hip axle into the knee/ankle plane
        add("Thigh" + s, thigh, "Pelvis", shin)
        add("Shin" + s, shin, "Thigh" + s, ankle)
        data.edit_bones["Shin" + s].use_connect = True
        add("Ankle" + s, ankle, "Shin" + s)
        add("Foot" + s, world("Foot" + s), "Ankle" + s)
        add("CTRL.Foot" + s, ankle, "Root", group="Control", deform=False)
        top, bottom = anchors(s)
        add("Anchor.Top" + s, top, "Thigh" + s, group="Targets", deform=False)
        add("Anchor.Base" + s, bottom, "Ankle" + s, group="Targets", deform=False)
        add("Cylinder" + s, top, "Thigh" + s, top + (bottom - top) * 0.55)
        add("Piston" + s, bottom, "Ankle" + s, bottom + (top - bottom) * 0.56)
        socket("Damage.Leg" + s, "Shin" + s, shin)
    bpy.ops.object.mode_set(mode="POSE")
    for name, g in groups.items():
        data.collections[g].assign(data.bones[name])
        b = rig.pose.bones[name]
        b.rotation_mode = "XYZ"
        b.lock_location = b.lock_rotation = b.lock_scale = (True, True, True)
        data.bones[name].color.palette = {
            "Control": "THEME04",
            "Sockets": "THEME03",
            "Mechanism": "THEME09",
            "Targets": "THEME13",
        }[g]
        if g != "Control":
            data.bones[name].hide_select = True
        elif name.endswith(".L"):
            data.bones[name].color.palette = "THEME03"
        elif name.endswith(".R"):
            data.bones[name].color.palette = "THEME02"

    def limit(name, mode, limits):
        b = rig.pose.bones[name]
        rot = mode == "ROTATION"
        if rot:
            b.lock_rotation = [a == b for a, b in limits]
        else:
            b.lock_location = [a == b for a, b in limits]
        c = b.constraints.new("LIMIT_" + mode)
        c.owner_space = "LOCAL"
        c.use_transform_limit = True
        c.name = "Hinge travel" if rot else "Slide travel"
        for axis, (lo, hi) in zip("xyz", limits):
            if rot:
                setattr(c, "use_limit_" + axis, True)
            else:
                setattr(c, "use_min_" + axis, True)
                setattr(c, "use_max_" + axis, True)
            setattr(c, "min_" + axis, radians(lo) if rot else lo)
            setattr(c, "max_" + axis, radians(hi) if rot else hi)

    def target(b, kind, other):
        c = rig.pose.bones[b].constraints.new(kind)
        c.target = rig
        c.subtarget = other
        return c

    zero = (0, 0)
    rig.pose.bones["Root"].lock_location = rig.pose.bones["Root"].lock_rotation = (
        False,
        False,
        False,
    )
    limit("Pelvis", "LOCATION", [zero, (-0.010, 0.015), (-0.022, 0.007)])
    limit("Chassis", "ROTATION", [(-3, 3), zero, (-30, 30)])
    for s in SIDES:
        limit("Shoulder" + s, "ROTATION", [(-33, 9), zero, zero])
        limit("Pod" + s, "ROTATION", [(-12, 12), zero, zero])
        for k in ("Upper", "Lower"):
            limit(
                k + s,
                "LOCATION",
                [zero, (0, 0.013 if k + s == "Lower.R" else 0.005), zero],
            )
        # Read the animator's shoulder, pod and supplemental travel channels.
        # Use simple native driver expressions that also work with auto-exec off.
        ctrl = rig.pose.bones["Shoulder" + s]
        ctrl["stroke"] = 0.0
        ctrl.id_properties_ui("stroke").update(
            min=0.0,
            max=0.020,
            description="Additional suspension travel along piston axis",
        )
        driver = rig.pose.bones["Rod" + s].driver_add("location", 1).driver
        for label, bone, path in [
            ("lift", "Shoulder", "rotation_euler[0]"),
            ("pitch", "Pod", "rotation_euler[0]"),
            ("extra", "Shoulder", '["stroke"]'),
        ]:
            var = driver.variables.new()
            var.name = label
            var.type = "SINGLE_PROP"
            v = var.targets[0]
            v.id = rig
            v.data_path = (
                'pose.bones["'
                + bone
                + s
                + '"]'
                + ("" if path.startswith("[") else ".")
                + path
            )
        driver.expression = "min(0.020, max(0,extra)+abs(lift)*0.021+abs(pitch)*0.058)"
        limit("CTRL.Foot" + s, "LOCATION", [zero, (-0.071, 0.033), (0, 0.032)])
        # Restrict the planar foot target to the reachable two-hinge workspace.
        # Read input properties, never the solved IK transforms.
        slide = rig.pose.bones["CTRL.Foot" + s].constraints["Slide travel"]
        for channel, expr in [
            ("min_y", "max(-.071,y-.071+4.8*max(z,0))"),
            ("max_y", "min(.033,y+.033-3.2*max(z,0))"),
            ("max_z", "min(.032,.024+z)"),
        ]:
            d = slide.driver_add(channel).driver
            for label, index in [("y", 1), ("z", 2)]:
                var = d.variables.new()
                var.name = label
                var.type = "SINGLE_PROP"
                var.targets[0].id = rig
                path = 'pose.bones["Pelvis"].location[' + str(index) + "]"
                var.targets[0].data_path = path
            # Match the pelvis constraint even when a raw scripted input exceeds it.
            d.expression = expr.replace("y", "min(.015,max(-.010,y))").replace(
                "z", "min(.007,max(-.022,z))"
            )
        limit("CTRL.Foot" + s, "ROTATION", [(-6, 6), zero, zero])
        for k, lo, hi in [("Thigh", -17, 19), ("Shin", -16, 12)]:
            b = rig.pose.bones[k + s]
            b.lock_ik_y = b.lock_ik_z = True
            b.use_ik_limit_x = True
            b.ik_min_x = radians(lo)
            b.ik_max_x = radians(hi)
            b.ik_stretch = 0.0
        ik = target("Shin" + s, "IK", "CTRL.Foot" + s)
        ik.chain_count = 2
        ik.use_stretch = False
        ik.iterations = 128
        target("Ankle" + s, "COPY_ROTATION", "CTRL.Foot" + s)
        limit("Ankle" + s, "ROTATION", [(-5, 16), zero, zero])
        for half, goal in [("Cylinder", "Base"), ("Piston", "Top")]:
            c = target(half + s, "DAMPED_TRACK", "Anchor." + goal + s)
            c.track_axis = "TRACK_Y"
    bpy.ops.object.mode_set(mode="OBJECT")
    shapes(rig)
    return rig


def shapes(rig):
    from math import cos, sin, tau

    def shape(name, verts):
        me = bpy.data.meshes.new(name)
        me.from_pydata(
            verts, [(i, (i + 1) % len(verts)) for i in range(len(verts))], []
        )
        return bpy.data.objects.new(name, me)

    def loop(r, plane="xy", height=0):
        verts = []
        for i in range(48):
            a = i * tau / 48
            x, y = r * cos(a), r * sin(a)
            verts.append((x, y, height) if plane == "xy" else (height, x, y))
        return shape("Dial", verts)

    def box(w, start, end, h):
        return shape(
            "Guide", [(-w, start, h), (w, start, h), (w, end, h), (-w, end, h)]
        )

    for b in rig.pose.bones:
        name = b.name
        sign = 1 if name.endswith(".L") else -1
        if name == "Root":
            o = box(0.39, -0.33, 0.19, -0.004)
        elif name == "Pelvis":
            o = box(0.245, -0.13, 0.15, 0)
        elif name == "Chassis":
            o = loop(0.28)
        elif name.startswith("Shoulder"):
            o = loop(0.081, "yz", sign * 0.093)
        elif name.startswith("Pod"):
            o = loop(0.045, "yz", sign * 0.077)
        elif name.startswith(("Upper", "Lower")):
            o = box(0.022, -(0.219 if name == "Lower.R" else 0.055), 0, 0)
        elif name.startswith("CTRL.Foot"):
            o = box(0.159, -0.268, 0.155, -0.135)
        else:
            continue
        b.custom_shape = o
        b.use_custom_shape_bone_size = False
