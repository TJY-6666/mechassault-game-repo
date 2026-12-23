"""Reopen the baked action file and compare the review take with each clip."""

import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(1, str(Path(__file__).resolve().parents[1] / "rig"))
import clearance
from build_library import CACHE, FPS, LIB, OUT, TAKE, sample, skeleton


def main():
    bpy.ops.wm.open_mainfile(
        filepath=str(OUT / "Uller-Motion.blend"), load_ui=False, use_scripts=False
    )
    sc = bpy.context.scene
    (rig,) = [o for o in sc.objects if o.type == "ARMATURE"]
    assert rig.animation_data.action.name == TAKE
    assert len([i for i in bpy.data.images if i.packed_file]) == 12
    assert len([o for o in sc.objects if o.type == "MESH"]) == 4
    assert sc.frame_start == 1 and sc.render.fps == FPS
    names, parents, axes, bind = skeleton(rig)
    combined = sample(sc, rig, names, axes, sc.frame_end + 1)
    clips = {}
    for spec in LIB["clips"]:
        name = spec["name"]
        action = bpy.data.actions[name]
        rig.animation_data.action = action
        assert tuple(action.frame_range) == (1, spec["frames"] + 1)
        clips[name] = sample(sc, rig, names, axes, spec["frames"] + 1)
    # Compose entirely from the reloaded actions, including animated yaw.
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
    assert left == sc.frame_end
    assert len(sc.timeline_markers) == len(LIB["playlist"])
    print(
        "PASS",
        len(clips),
        "actions,",
        left,
        "review frames, max matrix error",
        err,
        flush=True,
    )
    # Build the sweep cache from the saved file so a stale cache cannot pass.
    np.savez(
        CACHE / "motion.npz",
        names=names,
        parents=parents,
        bind=bind,
        poses=np.concatenate(list(clips.values())),
    )
    clearance.CACHE = CACHE
    clearance.sweep()


if __name__ == "__main__":
    main()
