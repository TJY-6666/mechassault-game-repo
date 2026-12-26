"""Fit a sliding stem into a blind seat on either side of a planar barrel cut."""

import numpy as np
import shapely as shp
import triangle


def lathe(shell, center, rings, *, receiver, cut_label=8, sides=48):
    """Preserve exterior UVs and replace only the cut cap. +Y points aft."""
    p, f, uv, m = shell
    marked = m == cut_label
    cap = f[marked]
    assert len(cap) and np.ptp(p[cap, 1]) < 1e-3
    seam_y = float(p[cap, 1].mean())
    directed = np.column_stack([cap.ravel(), np.roll(cap, -1, axis=1).ravel()])
    edges, freq = np.unique(np.sort(directed, axis=1), axis=0, return_counts=True)
    border = edges[freq == 1]
    outer, idx = np.unique(border, return_inverse=True)
    outline = p[outer][:, [0, 2]]
    border = idx.reshape(-1, 2)
    # The center must be in solid metal. A barrel with a through hole needs
    # its own inner loop retained, not a plug closing the original bore.
    areas = shp.get_parts(shp.polygonize(shp.linestrings(outline[border])))
    assert len(areas) == 1 and areas[0].contains(shp.Point(center).buffer(rings[0][1]))
    theta = np.arange(sides) * (2 * np.pi / sides)
    unit = np.stack([np.cos(theta), np.sin(theta)], axis=-1)
    first = np.arange(sides) + len(outer)
    section = np.vstack([outline, center + unit * rings[0][1]])
    edges = np.vstack([border, np.column_stack([first, np.roll(first, -1)])])
    tris = triangle.triangulate(
        {"vertices": section, "segments": edges, "holes": [center]}, "pQYS0"
    )
    assert len(tris["vertices"]) == len(section)
    band = np.arange(sides) + len(p)
    annulus = np.r_[outer, band][tris["triangles"]]
    faces = [annulus]
    materials = [np.full(len(annulus), rings[0][2])]
    coords = [p]
    for i, (distance, radius, tag) in enumerate(rings):
        x, z = (center + radius * unit).T
        coords.append(np.column_stack([x, np.full(sides, seam_y + distance), z]))
        if i:
            next_band = band + sides
            a, b, c, d = band, np.roll(band, -1), np.roll(next_band, -1), next_band
            faces.extend([np.column_stack([a, b, c]), np.column_stack([a, c, d])])
            materials.append(np.full(2 * sides, tag))
            band = next_band
    faces.append(np.column_stack([np.full(sides - 2, band[0]), band[1:-1], band[2:]]))
    materials.append(np.full(sides - 2, rings[-1][2]))
    added = np.vstack(faces)
    if not receiver:
        added = added[:, ::-1]
    return (
        np.vstack(coords),
        np.vstack([f[~marked], added]).astype("i"),
        np.concatenate([uv[~marked], np.zeros((len(added), 3, 2), dtype=uv.dtype)]),
        np.r_[m[~marked], np.concatenate(materials)].astype("B"),
    )


def sliding_pair(muzzle, pod, center, radius, travel):
    """Keep the rod engaged at rest and leave positive end clearance at full stroke."""
    extension = travel + 4
    seat = lathe(
        pod,
        center,
        [(0, radius + 4, 5), (2, radius + 2.5, 4), (extension + 7, radius + 2.5, 6)],
        receiver=True,
    )
    barrel = lathe(
        muzzle,
        center,
        [(0, radius + 1, 1), (1, radius, 4), (extension + 4, radius, 3)],
        receiver=False,
    )
    barrel[0][:, 1] -= extension
    return barrel, seat


def faceplate(shell):
    """Recess six openings into the front drum. Retain the painted rear collar."""
    p, f, uv, m = lathe(
        shell,
        [0, 419],
        [
            (0, 54, 1),
            (-5, 54, 3),
            (-8, 56, 5),
            (-27, 56, 2),
            (-30, 58, 3),
            (-39, 58, 2),
            (-42, 55, 3),
            (-42, 45, 5),
            (-40, 43, 3),
            (-32, 43, 1),
        ],
        sides=64,
        receiver=True,
    )
    # Replace the final fan of the lathe by a plate with six through loops.
    sides = 24
    theta = np.arange(6) * np.pi / 3
    centers = np.column_stack([np.cos(theta), np.sin(theta)]) * 27 + [0, 419]
    theta = np.arange(sides) * 2 * np.pi / sides
    unit = np.column_stack([np.cos(theta), np.sin(theta)])
    layout = [p[-64:][:, [0, 2]]] + [c + unit * 10 for c in centers]
    base = np.vstack(layout)
    loops = np.split(np.arange(len(base)), np.cumsum([len(x) for x in layout])[:-1])
    result = triangle.triangulate(
        {
            "vertices": base,
            "segments": np.vstack(
                [np.column_stack([b, np.roll(b, -1)]) for b in loops]
            ),
            "holes": centers,
        },
        "pQYS0",
    )
    assert len(result["vertices"]) == len(base)
    front = len(p) - 64
    plate = result["triangles"] + front
    faces = [plate]
    tags = [np.full(len(plate), 5)]
    pointsets = [p]
    y = p[-1, 1]
    edge = np.arange(6 * sides).reshape(6, -1) + len(p)
    for i, (dist, radius, metal) in enumerate(
        ((0, 10, 5), (1.5, 8.8, 3), (24, 8.8, 6))
    ):
        x, z = (centers[:, None, :] + unit * radius).reshape(-1, 2).T
        pointsets.append(np.column_stack([x, np.full(len(x), y + dist), z]))
        if i:
            nxt = edge + 6 * sides
            a, b, c, d = (
                q.ravel()
                for q in (edge, np.roll(edge, -1, 1), np.roll(nxt, -1, 1), nxt)
            )
            faces.extend([np.column_stack([a, b, c]), np.column_stack([a, c, d])])
            tags.append(np.full(2 * len(a), metal))
            edge = nxt
    for ring in edge:
        faces.append(
            np.column_stack([np.full(sides - 2, ring[0]), ring[1:-1], ring[2:]])
        )
        tags.append(np.full(sides - 2, 6))
    new = np.vstack(faces)
    return (
        np.vstack(pointsets),
        np.vstack([f[:-62], new]).astype("i"),
        np.concatenate([uv[:-62], np.zeros((len(new), 3, 2), dtype=uv.dtype)]),
        np.r_[m[:-62], np.concatenate(tags)].astype("B"),
    ), centers
