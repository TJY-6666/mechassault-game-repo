"""Check the saved KX-30 rig without rebuilding it or using bake caches.

Run in a fresh Blender 4.5 process or its Python module. Opens the master,
replacing the current scene in memory. Never saves the scene.
"""
from pathlib import Path

import bpy
import numpy as np

master = Path(__file__).resolve().parents[2] / 'art/KitFox/Walk/KitFox-Walk.blend'
bpy.ops.wm.open_mainfile(filepath=str(master), load_ui=False, use_scripts=False)
scene = bpy.context.scene
rig, = [o for o in scene.objects if o.type == 'ARMATURE']
meshes = [o for o in scene.objects if o.type == 'MESH' and o.parent == rig]
bones = rig.pose.bones
bone_index = {b.name: i for i, b in enumerate(bones)}
assert len(bones) == 17 and scene.render.fps / scene.render.fps_base == 30
assert len(meshes) == 26 and sum(bool(o.data.uv_layers) for o in meshes) == 12
for o in meshes:
    group, = o.vertex_groups
    assert group.name == o['driven_by'] and group.name in bones
    assert any(m.type == 'ARMATURE' and m.object == rig for m in o.modifiers)
    assert all(len(v.groups) == 1 and v.groups[0].weight == 1 for v in o.data.vertices), o.name
print('Rigid meshes:', len(meshes), 'triangles:', sum(len(o.data.loop_triangles) for o in meshes))
print('Packed textures:', [tuple(i.size) for i in bpy.data.images if i.packed_file])


def sample(prefix):
    action, = [a for a in bpy.data.actions if a.name.startswith(prefix)]
    rig.animation_data.action = action
    frames = []
    for frame in range(1, 62):
        scene.frame_set(frame)
        frames.append([np.array(b.matrix) for b in bones])
    print(action.name, '61 samples')
    return np.array(frames)


forward = sample('01')
stationary = sample('02')
root = bone_index['Travel']
delta = forward[:, root, :3, 3] - forward[0, root, :3, 3]
print('Travel (m):', delta[-1])
np.testing.assert_allclose(delta[-1], [0, -4.26, 0], atol=1e-4)

# Same support intervals and combined ram/slide length as check.py.
for side, start in [('L', 5), ('R', 35)]:
    def positions(name):
        return forward[:, bone_index[name + '_' + side], :3, 3]

    foot = positions('Foot')[start:start + 25]
    drift = np.linalg.norm(foot - foot[0], axis=1).max()
    length = np.linalg.norm(positions('Slide') - positions('Ram'), axis=1)
    print(side, 'flat ankle drift (m):', drift, 'actuator span (m):', length.min(), length.max())
    assert drift < 1e-4 and length.max() < 1.463 and np.ptp(length) > 0.1
forward[:, :, :3, 3] -= delta[:, None, :]
np.testing.assert_allclose(forward[-1], forward[0], atol=1e-4, rtol=0)
np.testing.assert_allclose(forward, stationary, atol=1e-4, rtol=0)
print('PASS: rigid groups, travel, flat ankle anchors, actuator span, loop and in-place poses')
