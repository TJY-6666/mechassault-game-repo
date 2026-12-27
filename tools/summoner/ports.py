"""Machine the recessed face without changing the original textured outer band."""

import numpy as np
import triangle
from hi3d.shells import compact, cut

# x,z on the front elevation. The centre aperture is wider.
BANK = [
    (82, 454),
    (59.5, 445.2),
    (104.5, 445.2),
    (50, 423),
    (82, 423),
    (114, 423),
    (59.5, 400.8),
    (104.5, 400.8),
    (82, 391),
]


def machine(drum):
    def recess(x, y, z):
        return np.maximum(y + 77, (np.hypot(x - 82, z - 423) - 45.5) * 5)

    _, (p, f, u, m) = cut(drum, 1, 0, distance=recess, cap=42)
    # Recover the cut boundary, then replace just the temporary cap.
    cap = f[m == 42]
    edges = np.stack([cap, cap[:, [1, 2, 0]]], axis=2).reshape(-1, 2)
    _, idx, count = np.unique(
        np.sort(edges, axis=1), axis=0, return_counts=True, return_index=True
    )
    seam = edges[idx[count == 1]]
    boundary, segs = np.unique(seam, return_inverse=True)
    segs = segs.reshape(-1, 2)
    assert len(boundary) == len(seam)
    border = p[boundary]
    print("bank border", len(border), border[:, 1].min(), border[:, 1].max())
    assert np.ptp(border[:, 1]) < 8
    points = list(border)
    rings = []
    segments = list(segs)
    sides = 40
    theta = np.arange(sides) * 2 * np.pi / sides

    def ring(x, z, y, r):
        new = np.arange(sides) + len(points)
        points.extend(
            np.column_stack(
                [x + r * np.cos(theta), np.full(sides, y), z + r * np.sin(theta)]
            )
        )
        return new

    for i, (x, z) in enumerate(BANK):
        r = 11.6 if i == 4 else 8.3
        index = ring(x, z, -101.6, r + 1.45)
        segments.extend(zip(index, np.roll(index, -1)))
        rings.append((index, x, z, r))
    flat = np.asarray(points)[:, [0, 2]]
    patch = triangle.triangulate(
        {"vertices": flat, "segments": np.array(segments), "holes": np.array(BANK)},
        "pQYS0",
    )
    assert len(flat) == len(patch["vertices"])
    tris = list(patch["triangles"])
    labels = [3] * len(tris)
    for outer, x, z, r in rings:
        for y, rad, mat in [
            (-102.2, r + 0.8, 4),
            (-102.2, r, 5),
            (-100.9, r - 0.65, 1),
            (-71.6, r - 0.65, 1),
            (-70, r - 1.6, 6),
        ]:
            inner = ring(x, z, y, rad)
            for j in range(sides):
                tris.extend(
                    [
                        (outer[j - 1], outer[j], inner[j]),
                        (outer[j - 1], inner[j], inner[j - 1]),
                    ]
                )
                labels.extend([mat, mat])
            outer = inner
        for j in range(1, sides - 1):
            tris.append([outer[0], outer[j], outer[j + 1]])
            labels.append(6)
    ids = np.r_[boundary, np.arange(len(points) - len(boundary)) + len(p)]
    keep = m != 42
    return compact(
        np.vstack((p, points[len(boundary) :])),
        np.vstack((f[keep], ids[np.asarray(tris)])),
        np.concatenate((u[keep], np.zeros((len(tris), 3, 2), "f"))),
        np.r_[m[keep], np.array(labels, "B")],
    )
