import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import join_glb
from test_inspect_glb import sample


class Join(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        folder = Path(root.name)
        self.out = folder / "recovered.glb"
        self.raw = sample()
        digest = hashlib.sha256(self.raw).hexdigest()
        step = (len(self.raw) + 2) // 3
        self.parts = []
        for i in range(3):
            path = folder / f"Summoner-{digest}-{i + 1}-of-3.bin"
            path.write_bytes(self.raw[i * step : (i + 1) * step])
            self.parts.append(path)
        self.enterContext(patch.object(join_glb, "STEP", step))

    def test_reordered(self):
        join_glb.join(self.parts[::-1], self.out)
        self.assertEqual(self.raw, self.out.read_bytes())
        with self.assertRaises(FileExistsError):
            join_glb.join(self.parts, self.out)

    def test_reject(self):
        second = self.parts[1]
        mixed = second.with_name(second.name.replace("Summoner-", "Thor-"))
        mixed.write_bytes(second.read_bytes())
        for paths in (
            [],
            self.parts[1:],
            self.parts + [second],
            [self.parts[0], mixed, self.parts[2]],
        ):
            with self.assertRaises(ValueError):
                join_glb.join(paths, self.out)
        for damaged in (bytes(second.stat().st_size), b""):
            second.write_bytes(damaged)
            with self.assertRaises(ValueError):
                join_glb.join(self.parts, self.out)
            self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
