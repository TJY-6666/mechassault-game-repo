"""Shared reverse-knee armature. glTF +Y up, +Z forward, +X pilot left."""

from math import pi

import bpy
import numpy as np
import profile_owens as cfg
from mathutils import Vector

# isort: split
from gait import rx, ry
from profile_owens import SIDES, world

# Blender vector to glTF vector.
C = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]], float)


def bv(v):
    return Vector(C[:3, :3].T @ v)


def pole(h, k, a):
    d = a - h
    perpendicular = k - h - d * ((k - h) @ d) / (d @ d)
    return k + 0.22 * perpendicular / np.linalg.norm(perpendicular)


def skeleton(sc):
    arm = bpy.data.armatures.new(cfg.MODEL)
    rig = bpy.data.objects.new(cfg.MODEL, arm)
    sc.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for key in ("Drive", "Links", "Pins", "Sockets"):
        arm.collections.new(key)

    # A piston nearly antiparallel to its parent loses precision in Blender.
    reverse = (cfg.PROFILE or {}).get("reversePistonAxis", False)

    def add(name, head, parent, end=None, group="Links"):
        b = arm.edit_bones.new(name)
        b.head = bv(head)
        b.tail = bv(end if end is not None else head + [0, 0.04, 0])
        if parent:
            b.parent = arm.edit_bones[parent]
        b.align_roll(Vector((1, 0, 0)).cross(b.tail - b.head))
        b.use_deform = name in cfg.mesh
        arm.collections[group].assign(b)
        b.color.palette = {
            "Drive": "THEME04",
            "Links": "THEME09",
            "Pins": "THEME13",
            "Sockets": "THEME02",
        }[group]
        return b

    add("Root", np.zeros(3), None, group="Drive")
    for name, record in cfg.PARTS.items():
        key, *side = name.split(".")
        suffix = "." + side[0] if side else ""
        pos = world(name)
        group = "Links" if name in cfg.mesh else "Pins"
        if key == "Muzzle" and (cfg.PROFILE or {}).get("barrelTravel"):
            group = "Drive"
        if key in ("Chassis", "Pelvis", "Shoulder", "Pod", "Tower"):
            group = "Drive"
        dest = {
            "Thigh": "Shin",
            "Shin": "Foot",
            "Cylinder": "LowerPin",
            "Piston": "UpperPin",
            "AnkleCylinder": "AnkleLowerPin",
            "AnklePiston": "AnkleUpperPin",
        }.get(key)
        end = world(dest + suffix) if dest else None
        if key.endswith(("Cylinder", "Piston")):
            # A nearly reversed Blender rest bone is sensitive to float rounding.
            # Move only its display tip, never the pivot, target or mesh.
            tip = (cfg.PROFILE or {}).get("pistonBoneFraction", 0.56)
            if reverse:
                tip = -tip
            end = pos + (0.655 if key.endswith("Cylinder") else tip) * (end - pos)
        b = add(name, pos, record["parent"] or "Root", end, group)
        if key in ("Thigh", "Shin"):
            h, k, a = [world(j + suffix) for j in ("Thigh", "Shin", "Foot")]
            if (cfg.PROFILE or {}).get("forwardKnee") or np.ptp(
                [h[0], k[0], a[0]]
            ) > 1e-7:
                # The IK pole angle assumes the local X axis normal to the bend plane.
                normal = bv(np.cross(a - h, k - h)).normalized()
                b.align_roll(normal.cross(b.tail - b.head))
        if key in ("Shin", "Foot"):
            b.use_connect = True
        if name in cfg.SOCKETS:
            v = cfg.SOCKETS[name]
            add("Socket." + name, v, name, v + [0, 0, 0.038], "Sockets")
    for label, socket in cfg.EXTRA.items():
        origin = np.array(socket["origin"])
        axis = np.array(socket["axis"])
        assert abs(np.linalg.norm(axis) - 1) < 1e-6
        add(
            "Socket." + label,
            origin,
            socket["parent"],
            origin + axis * 0.038,
            "Sockets",
        )
    for s in SIDES:
        h, k, a = [world(n + s) for n in ("Thigh", "Shin", "Foot")]
        add("CTRL.Foot" + s, a, "Root", group="Drive")
        add("CTRL.Knee" + s, pole(h, k, a), "Root", group="Drive")
    bpy.ops.object.mode_set(mode="POSE")
    for b in rig.pose.bones:
        b.rotation_mode = "QUATERNION"
        b.lock_scale = [True] * 3
        b.lock_location = [not b.name.startswith(("CTRL.", "Root", "Pelvis"))] * 3

    def target(name, kind, other):
        c = rig.pose.bones[name].constraints.new(kind)
        c.target = rig
        c.subtarget = other
        return c

    for s in SIDES:
        ik = target("Shin" + s, "IK", "CTRL.Foot" + s)
        ik.use_stretch = False
        ik.chain_count = 2
        ik.iterations = 256
        ik.pole_target = rig
        ik.pole_subtarget = "CTRL.Knee" + s
        ik.pole_angle = pi / 2
        target("Foot" + s, "COPY_ROTATION", "CTRL.Foot" + s)
        for prefix in ("", "Ankle"):
            if prefix + "Cylinder" + s not in cfg.PARTS:
                continue
            for part, pin in [("Cylinder", "LowerPin"), ("Piston", "UpperPin")]:
                c = target(prefix + part + s, "DAMPED_TRACK", prefix + pin + s)
                if reverse and part == "Piston":
                    c.track_axis = "TRACK_NEGATIVE_Y"
                    arm.bones[prefix + part + s]["reverse_piston_axis"] = True
                else:
                    c.track_axis = "TRACK_Y"
    arm.display_type = "BBONE"
    for b in arm.bones:
        b.bbone_x = b.bbone_z = 0.007
    arm.collections["Pins"].is_visible = False
    rig.show_in_front = True
    bpy.ops.pose.select_all(action="DESELECT")
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()
    return rig


def inputs(p):
    root = ry(p.yaw)
    pivot = world("Pelvis")
    q = {
        "Root": (pivot - root @ pivot + p.delta, root),
        "Pelvis": (p.shift, p.pelvis),
        "Chassis": (None, p.pelvis.T @ p.chest),
    }
    if "Tower" in cfg.PARTS:
        q["Tower"] = (None, rx(p.tower))
    for side in SIDES:
        h, _t, k, _r, a, f, *_ = p.leg(side)
        q["CTRL.Foot" + side] = (a - world("Foot" + side), f)
        rest = pole(*[world(j + side) for j in ("Thigh", "Shin", "Foot")])
        q["CTRL.Knee" + side] = (pole(h, k, a) - rest, None)
        shoulder, cradle, shock = p.arms[side]
        if (cfg.PROFILE or {}).get("barrelTravel"):
            travel = cfg.PROFILE["barrelTravel"] * p.recoil
            q["Muzzle" + side] = (np.array([0, 0, -travel]), None)
        if "Cradle" + side in cfg.PARTS:
            # Shoulder, intermediate link and wrist control elevation separately.
            swing = 0.64 * shoulder
            elbow = -0.46 * shoulder + 0.32 * cradle
            pitch = shoulder + cradle + (0.006 - shock) * 2
            q["Shoulder" + side] = (None, rx(swing))
            q["Pod" + side] = (None, rx(elbow))
            q["Cradle" + side] = (None, rx(pitch - swing - elbow))
            continue
        if cfg.MODEL in {"Thor", "Summoner", "Ragnarok", "Ymir"}:
            swing = 0.42 * (shoulder + np.deg2rad(5))
            pitch = 0.65 * (shoulder + cradle + np.deg2rad(1)) + (0.006 - shock)
            q["Shoulder" + side] = (None, rx(swing))
            q["Pod" + side] = (None, rx(pitch - swing))
            continue
        if cfg.MODEL in {"Catapult", "Bowman"}:
            # Fixed struts support the boxes. The nose barrels always follow the hull.
            tilt = 0.58 * (shoulder + np.deg2rad(5)) + 0.32 * (cradle - np.deg2rad(4))
            q["Shoulder" + side] = (None, rx(0.0))
            q["Pod" + side] = (None, rx(np.clip(tilt, -np.deg2rad(12), np.deg2rad(4))))
            continue
        if cfg.MODEL in {"Atlas", "Prometheus"}:
            # The upper arm follows the torso under the shoulder guard.
            # The elbow keeps both hand ports together on the target.
            swing = np.clip(0.24 * shoulder, -np.deg2rad(4), np.deg2rad(4))
            pitch = 0.52 * shoulder + 0.46 * cradle + (0.006 - shock)
            q["Shoulder" + side] = (None, rx(swing))
            q["Pod" + side] = (None, rx(pitch - swing))
            continue
        if cfg.MODEL in {"Vulture", "Mad Dog", "Mad Cat", "Timber Wolf"}:
            # Short shoulder travel keeps the angled braces under the fixed rack.
            # The pod contributes the rest of the commanded elevation.
            swing = np.clip(0.0625 * shoulder, -np.deg2rad(1), np.deg2rad(1))
            pitch = 0.50 * shoulder + 0.46 * cradle + (0.006 - shock)
            q["Shoulder" + side] = (None, rx(swing))
            q["Pod" + side] = (None, rx(max(pitch - swing, -np.deg2rad(8.2))))
            continue
        q["Shoulder" + side] = (None, rx(0.72 * shoulder))
        q["Pod" + side] = (None, rx(0.72 * cradle + (0.006 - shock) * 1.5))
    return q
