"""Verify every saved Blender action against the separately decoded GLB and playlist."""

import bpy
import numpy as np
import profile_owens as cfg

# isort: split
from editor import sample, skeleton
from sequence import FRAME_COUNT, LIB


def main():
    bpy.ops.wm.open_mainfile(
        filepath=str(cfg.OUT / f"{cfg.MODEL}-Motion.blend"),
        load_ui=False,
        use_scripts=False,
    )
    sc = bpy.context.scene
    (rig,) = [o for o in sc.objects if o.type == "ARMATURE"]
    assert rig.animation_data.action.name == f"{cfg.MODEL} Motion Review"
    assert len([i for i in bpy.data.images if i.packed_file]) == 12
    assert sum(o.type == "MESH" for o in sc.objects) == 4
    assert (sc.frame_start, sc.frame_end, sc.render.fps) == (1, FRAME_COUNT, cfg.FPS)
    names, _parents, axes, bind = skeleton(rig)
    assert len(rig.pose.bones) == cfg.JOINT_COUNT + 4 and len(names) == cfg.JOINT_COUNT
    for i in range(4):
        col = bpy.data.collections["LOD" + str(i)]
        (obj,) = col.objects
        assert len(obj.vertex_groups) == cfg.GROUP_COUNT
        assert len(obj.modifiers) == 1 and obj.modifiers[0].object == rig
        assert all(
            len(v.groups) == 1 and v.groups[0].weight == 1 for v in obj.data.vertices
        )
        assert col.hide_viewport == col.hide_render == (i > 0)
        col.hide_viewport = True
    expected = {
        (prefix + rod + side, prefix + pin + side)
        for prefix in ("", "Ankle")
        for side in cfg.SIDES
        for rod, pin in (("Cylinder", "LowerPin"), ("Piston", "UpperPin"))
        if prefix + rod + side in cfg.PARTS
    }
    tracks = [
        (b.name, c.subtarget)
        for b in rig.pose.bones
        for c in b.constraints
        if c.type == "DAMPED_TRACK"
    ]
    assert len(tracks) == len(expected) and set(tracks) == expected
    assert sum(c.type == "IK" for b in rig.pose.bones for c in b.constraints) == 2
    combined = sample(sc, rig, names, axes, sc.frame_end + 1)
    clips = {}
    for spec in LIB["clips"]:
        name = spec["name"]
        action = bpy.data.actions[name]
        rig.animation_data.action = action
        assert tuple(action.frame_range) == (1, spec["frames"] + 1)
        clips[name] = sample(sc, rig, names, axes, spec["frames"] + 1)
    left = 0
    delta = np.eye(4)
    err = 0
    for n in LIB["playlist"]:
        pose = clips[n]
        right = left + len(pose)
        err = max(err, np.max(abs(delta @ pose - combined[left:right])))
        assert err < 4e-6, (n, err)
        delta = delta @ pose[-1, 0] @ np.linalg.inv(pose[0, 0])
        left = right - 1
    assert left == sc.frame_end and len(sc.timeline_markers) == len(LIB["playlist"])
    glb = np.load(cfg.CACHE / "checked.npz")
    assert list(glb["names"]) == names
    pose_err = np.max(
        abs(
            np.concatenate(list(clips.values())) @ np.linalg.inv(bind)
            - glb["transforms"]
        )
    )
    assert pose_err < 1e-5, pose_err
    print(
        "PASS",
        len(clips),
        "actions,",
        left,
        "frames, max sequence error",
        err,
        "maximum GLB error",
        pose_err,
    )


if __name__ == "__main__":
    main()
