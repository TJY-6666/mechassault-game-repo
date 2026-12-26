"""Exercise the Belial barrel seats and shoulder drum on synthetic stock."""

import sys
from pathlib import Path
from unittest import TestCase, main

import numpy as np
from sleeve import faceplate, sliding_pair

sys.path.insert(1, str(Path(__file__).resolve().parents[1]))
from hi3d.shells import components, split


def stock(radius=26, height=0):
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    p = np.array(
        [[radius * x, y, height + radius * z] for y in (-80, 60) for x, z in corners],
        float,
    )
    faces = [[0, 1, 2], [0, 2, 3], [4, 6, 5], [4, 7, 6]]
    for i in range(4):
        j = (i + 1) % 4
        faces.extend([[j, i, i + 4], [j, i + 4, j + 4]])
    f = np.array(faces)
    surface = (p, f, p[f][:, :, [0, 1]] / 180 + 0.5, np.zeros(len(f), "B"))
    return split(surface, 1, 0, cap=8)


class TestBores(TestCase):
    def check_shell(self, shell, prior):
        p, f, uv, m = shell
        self.assertEqual(len(list(components(shell))), 1)
        edges = set(zip(f.ravel(), np.roll(f, -1, axis=1).ravel()))
        self.assertEqual(len(edges), len(f) * 3)
        self.assertTrue(all((b, a) in edges for a, b in edges))
        a, b, c = p[f].transpose(1, 0, 2)
        self.assertGreater(np.sum(np.cross(a, b) * c), 0)
        self.assertLess(m.max(), 8)
        np.testing.assert_array_equal(uv[m == 0], prior[2][prior[3] == 0])

    def test_stroke(self):
        front, rear = stock()
        barrel, seat = sliding_pair(front, rear, [0, 0], 12, 13)
        self.check_shell(barrel, front)
        self.check_shell(seat, rear)
        tip = barrel[0][:, 1].max()
        floor = seat[0][seat[1][seat[3] == 6], 1].max()
        self.assertAlmostEqual(tip, 4)
        self.assertAlmostEqual(floor - tip - 13, 7)

    def test_wall_too_thin(self):
        with self.assertRaises(AssertionError):
            sliding_pair(*stock(), [12, 0], 12, 13)

    def test_drum(self):
        _, base = stock(70, 419)
        drum, centers = faceplate(base)
        self.check_shell(drum, base)
        self.assertEqual(centers.shape, (6, 2))
        p, f, _, m = drum
        # Six separate round floors 24 units below the plate.
        bottom = p[f[m == 6]]
        flat = bottom[np.all(np.isclose(bottom[:, :, 1], -8), axis=1)]
        for center in centers:
            radius = np.linalg.norm(flat[:, :, [0, 2]] - center, axis=2)
            self.assertEqual(int(np.all(np.isclose(radius, 8.8), axis=1).sum()), 22)


if __name__ == "__main__":
    main()
