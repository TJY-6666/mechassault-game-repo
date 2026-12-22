"""Read the saved actions back from Blender and sweep the moving LOD0 shells."""

import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(1, str(Path(__file__).resolve().parents[1] / "rig"))
import clearance
from build_walk import sample
from gait import CACHE, DIST, FPS, FRAMES, OUT, SIDES, leg, upper

bpy.ops.wm.open_mainfile(
    filepath=str(OUT / "Uller-Walk.blend"), load_ui=False, use_scripts=False
)
sc = bpy.context.scene
(rig,) = [o for o in sc.objects if o.type == "ARMATURE"]
assert rig.animation_data.action.name == "Walk Forward"
assert len([i for i in bpy.data.images if i.packed_file]) == 12
assert len([o for o in sc.objects if o.type == "MESH"]) == 4
names, _, _, poses = sample(sc, rig)
assert sc.frame_start == 1 and sc.frame_end == FRAMES
for title in ["Walk Forward", "Walk In Place"]:
    rig.animation_data.action = bpy.data.actions[title]
    for frame in range(FRAMES + 1):
        t = frame / FPS
        sc.frame_set(frame + 1)
        for s in SIDES:
            for key in ("Foot", "Thigh", "Shin", "Piston", "Cylinder", "Rod", "Pod"):
                name = key + s
                x, y, z = rig.pose.bones[name].head
                target = poses[frame, names.index(name), :3, 3]
                delta = 0 if title == "Walk Forward" else DIST * frame / FRAMES
                assert (
                    np.linalg.norm(
                        [x - target[0], z - target[1], -y + delta - target[2]]
                    )
                    < 2e-6
                ), (name, frame)
            pitch, aim, extra = upper(t, s)
            assert (
                abs(
                    rig.pose.bones["Rod" + s].location.y
                    - min(0.02, extra + abs(pitch) * 0.021 + abs(aim) * 0.058)
                )
                < 1e-6
            )
            angles = leg(t, s)[-1]
            assert np.all(angles[:3] >= [-17, -16, -5]) and np.all(
                angles[:3] <= [19, 12, 16]
            ), (s, t, angles)
    print("PASS", title, flush=True)
# Reuse the exact mating surfaces and contact exceptions of the approved rig.
clearance.CACHE = CACHE
clearance.sweep()
