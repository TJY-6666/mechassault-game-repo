"""12 second control test. The leg chain and all four cylinders solve live."""

from math import radians


def pose_test(sc, rig):
    sc.frame_start = 1
    sc.frame_end = 360
    sc.render.fps = 30
    sc.render.fps_base = 1
    for frame, name in [
        (1, "Neutral"),
        (24, "Traverse"),
        (91, "Suspension"),
        (132, "Recoil"),
        (181, "Load"),
        (271, "Foot IK"),
        (361, "Loop"),
    ]:
        sc.timeline_markers.new(name, frame=frame)

    def keys(bone, channel, values, index=0):
        p = rig.pose.bones[bone]
        for frame, val in values:
            if channel == "stroke":
                p["stroke"] = val
                p.keyframe_insert('["stroke"]', frame=frame, group=bone)
            else:
                getattr(p, channel)[index] = (
                    radians(val) if channel == "rotation_euler" else val
                )
                p.keyframe_insert(channel, index=index, frame=frame, group=bone)

    rot = "rotation_euler"
    keys(
        "Chassis",
        rot,
        [
            (1, 0),
            (35, 23),
            (48, 23),
            (82, -22),
            (103, -16),
            (140, 5),
            (170, 12),
            (211, 0),
            (250, 0),
            (289, -9),
            (322, -6),
            (361, 0),
        ],
        2,
    )
    keys(
        "Chassis",
        rot,
        [
            (1, 0),
            (44, -2),
            (84, 1),
            (144, -1),
            (187, 0),
            (221, 2),
            (264, 0),
            (308, 1),
            (361, 0),
        ],
    )
    keys(
        "Shoulder.L",
        rot,
        [
            (1, 0),
            (34, -24),
            (48, -24),
            (80, 4),
            (101, -9),
            (123, -27),
            (157, -5),
            (182, 0),
            (219, -13),
            (267, 0),
            (305, -8),
            (361, 0),
        ],
    )
    keys(
        "Shoulder.R",
        rot,
        [
            (1, 0),
            (34, 4),
            (48, 3),
            (78, -26),
            (104, -11),
            (130, -17),
            (164, -23),
            (189, -4),
            (224, -14),
            (266, 0),
            (310, -12),
            (361, 0),
        ],
    )
    keys(
        "Pod.L",
        rot,
        [
            (1, 0),
            (36, 8),
            (75, -4),
            (96, 0),
            (116, 10),
            (143, -5),
            (162, 0),
            (221, 8),
            (265, 0),
            (361, 0),
        ],
    )
    keys(
        "Pod.R",
        rot,
        [
            (1, 0),
            (38, -3),
            (80, 10),
            (102, 0),
            (130, 8),
            (160, 10),
            (190, 0),
            (223, 7),
            (264, 0),
            (361, 0),
        ],
    )
    keys(
        "Shoulder.L",
        "stroke",
        [(1, 0), (91, 0), (106, 0.016), (119, 0), (135, 0.015), (158, 0), (361, 0)],
    )
    keys(
        "Shoulder.R",
        "stroke",
        [(1, 0), (115, 0), (129, 0.013), (149, 0), (166, 0.018), (184, 0), (361, 0)],
    )
    for nm, start, dist in [
        ("Upper.L", 104, 0.004),
        ("Lower.L", 115, 0.005),
        ("Lower.R", 132, 0.013),
        ("Lower.R", 149, 0.013),
        ("Upper.R", 162, 0.004),
    ]:
        keys(
            nm,
            "location",
            [(1, 0), (start, 0), (start + 2, dist), (start + 10, 0), (361, 0)],
            1,
        )
    keys(
        "Pelvis",
        "location",
        [
            (1, 0),
            (62, 0),
            (83, -0.003),
            (103, 0),
            (127, 0),
            (136, -0.004),
            (156, 0),
            (182, 0),
            (218, -0.019),
            (232, -0.019),
            (260, 0.004),
            (274, 0),
            (299, 0.006),
            (318, 0.006),
            (335, -0.004),
            (361, 0),
        ],
        2,
    )
    keys(
        "Pelvis",
        "location",
        [
            (1, 0),
            (180, 0),
            (219, -0.006),
            (264, 0),
            (299, -0.010),
            (318, -0.010),
            (356, 0),
            (361, 0),
        ],
        1,
    )
    keys(
        "CTRL.Foot.L",
        "location",
        [(1, 0), (278, 0), (300, 0.028), (315, 0.028), (337, 0), (361, 0)],
        2,
    )
    keys(
        "CTRL.Foot.L",
        "location",
        [(1, 0), (279, 0), (304, -0.048), (313, -0.048), (337, 0), (361, 0)],
        1,
    )
    keys(
        "CTRL.Foot.L", rot, [(1, 0), (280, 0), (301, -3), (313, -3), (336, 0), (361, 0)]
    )
    action = rig.animation_data.action
    action.name = "Uller | Joint inspection"
    for curve in action.fcurves:
        for k in curve.keyframe_points:
            k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
    sc.frame_set(1)
