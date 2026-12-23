"""用实心件和带孔轴套检查分割与封口，测试数据不会作为机体资产。"""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main

import numpy as np
from shells import components, save_shell, split


def sleeve():
    # 带通孔的轴套。使用环形端面，外壁和内壁的 UV 不连续。
    points = []
    faces = []
    for radius, z in [(12, -5), (12, 5), (6, 5), (6, -5)]:
        for angle in np.arange(8) * np.pi / 4:
            points.append((radius * np.cos(angle), radius * np.sin(angle), z))
    for i in range(4):
        for k in range(8):
            a, b = 8 * i + k, 8 * i + (k + 1) % 8
            c, d = (a + 8) % 32, (b + 8) % 32
            faces.extend([(a, b, c), (c, b, d)])
    v = np.array(points)
    f = np.array(faces)
    u = v[f][:, :, [0, 2]] / 40 + 0.5
    u[::2, :, 0] += 0.1
    return v, f, u, np.zeros(len(f), "B")


class TestShells(TestCase):
    def test_bore(self):
        src = sleeve()
        a, b = split(src, 2, 1.273)
        with TemporaryDirectory() as d:
            for rank, shell in enumerate((a, b)):
                self.assertEqual(len(list(components(shell))), 1)
                save_shell(str(rank), shell, Path(d))
                v, f, u, m = shell
                cut = v[f[m == 1]]
                self.assertTrue(np.allclose(cut[:, :, 2], 1.273))
                self.assertGreater(
                    np.linalg.norm(cut.mean(1)[:, :2], axis=1).min(), 5.5
                )
                external = v[f[m == 0]]
                diff = u[m == 0] - (external[:, :, [0, 2]] / 40 + 0.5)
                self.assertLess(abs(diff[:, :, 1]).max(), 1e-6)
                self.assertLess(np.ptp(diff[:, :, 0], axis=1).max(), 1e-6)
                self.assertEqual(set(np.round(diff[:, 0, 0], 4)), {0, 0.1})

    def test_curved(self):
        def curved(x, y):
            return 0.01 * x * x + 0.1 * y

        halves = split(
            sleeve(), 2, 0, curve=curved, distance=lambda x, y, z: z - curved(x, y)
        )
        with TemporaryDirectory() as d:
            for i, item in enumerate(halves):
                save_shell(str(i), item, Path(d))


if __name__ == "__main__":
    main()
