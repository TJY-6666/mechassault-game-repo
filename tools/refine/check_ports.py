"""Probe openings on the actual GLBs, including the moving line in front of each.

Run with the Python environment used by clearance.py. The bind-pose test uses
a disk of rays, not a count of bones. In the animation test, rays are transformed
to each rigid part's local frame, so geometry can stay in a single BVH.
Each opening reports [center depth, conservative radius sampled on 16 spokes].
One reported unit is 0.001 glTF units, or 0.01 on the unnormalized KitFox rig.
The second value is the last fully clear ring, not a nominal weapon caliber.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from clearance import load, parts, rigid_parts, tracks
from mathutils.bvhtree import BVHTree


def bvh(tri):
    return BVHTree.FromPolygons(tri.reshape(-1, 3).tolist(),
                                np.arange(tri.size // 3).reshape(-1, 3).tolist(),
                                all_triangles=True)


def openings(name, names, poses):
    if name == 'KitFox':
        # Walk has rigid local meshes without skin/socket nodes. Use the
        # surveyed left pair and right barrel from kitfox.mjs in local units.
        for label, bone, pos in [('L1', 'Forearm_L', [-5, -344, 1575.6]),
                                 ('L2', 'Forearm_L', [-1, -724, 1669.5]),
                                 ('R', 'Forearm_R', [8.7, -727.3, 2103])]:
            i = names.index(bone)
            axis = poses[:, i].copy()
            axis[:, :3, 3] += axis[:, :3, :3] @ (np.array(pos) / 1000)
            yield label, axis
        return
    for i, label in enumerate(names):
        if label.startswith(('Socket.Muzzle', 'Socket.Bank', 'Socket.Hex', 'Socket.Ring')):
            yield label[7:], poses[:, i]
    # Prometheus' recessed ovals are mesh features, not firing sockets.
    if name == 'Prometheus':
        for side in ('L', 'R'):
            i = names.index('ChestPod.' + side)
            for col, (x, rows) in enumerate(((78.45, [264.1,279.25,294.38,309.75,325.62]),
                                             (101.88, [267,284.62,300.25,314.75,329.88]))):
                for row, y in enumerate(rows):
                    axis = poses[:, i] @ np.linalg.inv(poses[0, i])
                    xyz = np.array([x if side == 'L' else -x, y, 59]) / 1000
                    axis[:, :3, 3] += axis[:, :3, :3] @ xyz
                    yield f'Oval{side}{col}{row}', axis


def blocked(origin, direction, tri, tree, limit):
    # Vectorized ray-box test only prunes. Confirm all candidates against triangles.
    lo, hi = tri.min((0, 1)), tri.max((0, 1))
    delta = np.where(abs(direction) > 1e-13, direction, 1e-13)
    a, b = (lo - origin) / delta, (hi - origin) / delta
    near = np.maximum(0, np.minimum(a, b).max(1))
    far = np.minimum(limit, np.maximum(a, b).min(1))
    for i in np.flatnonzero(near <= far):
        _, _, _, dist = tree.ray_cast(origin[i], direction[i], limit)
        if dist is not None:
            return i, dist


def check(path, name, motion=True):
    doc, read = load(path)
    labels, names, transforms, _ = tracks(doc, read)
    if not motion:
        transforms = transforms[:1]
    rigid = name == 'KitFox'
    if rigid:
        source, _ = load(Path('art/KitFox/Walk/KitFox-Walk.glb'))
        base, extra = rigid_parts(doc, read, source)
        poses = transforms
    else:
        base = parts(doc['meshes'][0], read)
        extra = parts(doc['meshes'][1], read) if len(doc['meshes']) == 2 else {}
        bind = read(doc['skins'][0]['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
        poses = transforms @ np.linalg.inv(bind)
    raw = {k: np.concatenate([v, extra.get(k, v[:0])]) for k, v in base.items()}
    inverse = np.linalg.inv(transforms)
    cache = {k: bvh(v) for k, v in raw.items()} if motion else {}
    triangles = np.concatenate([v @ transforms[0, k, :3, :3].T + transforms[0, k, :3, 3]
                                for k, v in raw.items()])
    mesh = bvh(triangles)
    # KitFox uses metres whereas the rest have a normalized height near 1.
    scale = 0.01 if rigid else 0.001
    angles = np.arange(16) * (np.pi / 8)
    ring = np.stack((np.cos(angles), np.sin(angles)), axis=1)
    # First impact on each concentric ring, measured from the exit plane.
    radii = np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 14, 16, 18, 20, 24, 28, 32])
    offsets = np.vstack(([0, 0], (ring[None] * radii[:, None, None]).reshape(-1, 2)))
    hits, results = [], {}
    for key, axis in openings(name, names, poses):
        xy, forward = axis[0, :3, :2], axis[:, :3, 2]
        pos = axis[:, :3, 3]
        origin = pos[0] + scale * (offsets @ xy.T + forward[0] * 450)
        depth = []
        for point in origin:
            _, _, _, dist = mesh.ray_cast(point, -forward[0], scale * 1200)
            depth.append(dist / scale - 450 if dist is not None else -999)
        # Measure clear radius with each socket's actual floor as reference.
        # Avoid demanding a uniform floor for bosses, tilted plates or cones.
        d = np.array(depth[1:]).reshape(-1, len(ring))
        good = d > min(depth[0] * .48, 10)
        clear = radii[np.logical_and.accumulate(good.all(1))]
        radius = int(clear[-1]) if len(clear) else 0
        results[key] = [round(depth[0], 2), radius]
        if motion and not key.startswith('Oval'):
            for k, tri in raw.items():
                inv = inverse[:, k]
                start = np.einsum('ijk,ik->ij', inv[:, :3, :3], pos) + inv[:, :3, 3]
                direction = np.einsum('ijk,ik->ij', inv[:, :3, :3], forward)
                hit = blocked(start, direction, tri, cache[k], scale * 1800)
                if hit:
                    i, distance = hit
                    hits.append([key, names[k], labels[i], round(distance/scale, 3)])
    assert results and not hits, (path, hits)
    for key, (depth, radius) in results.items():
        assert depth >= 4 and radius >= 1, (path, key, depth, radius)
    if name in ('Vulture', 'Uziel'):
        banks = {k:v for k,v in results.items() if k.startswith('Bank')}
        expected = ({f'Bank{s}{n}' for s in 'LR' for n in range(1, 13)} if name == 'Vulture'
                    else {f'Bank{n}' for n in range(1, 9)})
        assert set(banks) == expected, (path, set(banks) ^ expected)
        for key, (depth, radius) in banks.items():
            want = (48, 53, 60, 68)[(int(key[5:])-1)//3] if name == 'Vulture' else 38
            assert abs(depth - want) < .05 and radius >= (9 if name == 'Vulture' else 6), (path, key, depth, radius)
    return dict(model=name, file=path.name, frames=len(transforms)-1, openings=results, hits=hits)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('names', nargs='*')
    parser.add_argument('--lods', action='store_true')
    args = parser.parse_args()
    for name in args.names or sorted(d.parent.name for d in Path('art').glob('*/Refined')):
        root = Path('art', name)
        if args.lods:
            if name == 'KitFox':
                continue
            folder = root/'Refined/LODs'
            if not folder.exists():
                folder = root/'Motion'
            files = sorted(folder.glob('*-Motion-LOD*.glb'))
            assert len(files) == 4, name
        else:
            files = [root/'Refined'/f'{name}-Refined.glb']
        for path in files:
            print(json.dumps(check(path, name, motion=not args.lods)), flush=True)
