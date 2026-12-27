import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from receipt import reconcile


class TestReceipt(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "docs").mkdir()
        (self.root / "docs/MECH_GOAL.md").write_text(
            "| 05 | 中型 | Uziel | 17 | 生成中 |  |  |\n"
        )
        self.base = self.root / "art/Uziel/Hi3D"
        self.base.mkdir(parents=True)
        self.plan = self.root / "tools/mech-plan"
        self.plan.mkdir(parents=True)
        (self.plan / "credits.json").write_text('{"Puma":45}')
        (self.plan / "budget.json").write_text(
            '{"limit":90,"pointsPerModel":45,"generation":{"pbr":true}}'
        )
        (self.base / "inputs.json").write_text(
            '{"quoteSnapshot":{"estimated_points":45,"parameters":{"pbr":true}}}'
        )
        (self.base / "Uziel-Hi3D.glb").write_bytes(b"model")
        digest = hashlib.sha256(b"model").hexdigest()
        (self.base / "geometry.json").write_text(json.dumps({"sha256": digest}))
        task = "a" * 32
        (self.base / "README.md").write_text(f"任务 `{task}`")
        self.receipt = {
            "task_id": task,
            "sha256": digest,
            "status": "downloaded",
            "before": 55,
            "after": 10,
            "bytes": 5,
            "estimated_points": 45,
            "unused": "discard",
        }

    def run_check(self, write=True, **changes):
        return reconcile(self.root, "Uziel", dict(self.receipt, **changes), write)

    def test_replay(self):
        self.run_check(False)
        path = self.base / "receipt.json"
        self.assertFalse(path.exists())
        first = self.run_check()
        self.assertEqual(first, self.run_check())
        self.assertEqual(first[1], 0)
        self.assertNotIn("discard", path.read_text())
        self.assertEqual(
            json.loads((self.plan / "credits.json").read_text()),
            {"Puma": 45, "Uziel": 45},
        )

    def test_mismatch(self):
        for changes in [
            {"sha256": "x"},
            {"task_id": "b" * 32},
            {"status": "submitted"},
            {"after": 5},
            {"actual_points": 40},
            {"bytes": 6},
        ]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.run_check(**changes)
        self.assertFalse((self.base / "receipt.json").exists())

    def test_recover_charged_task(self):
        (self.plan / "credits.json").write_text('{"Puma":45,"Uziel":45}')
        with self.assertRaises(ValueError):
            self.run_check()
        data = {
            "task_id": self.receipt["task_id"],
            "before": 55,
            "after": 10,
            "charged": 45,
            "basis": "balance_delta",
        }
        pending = self.base / "charge.json"
        pending.write_text(json.dumps(dict(data, task_id="b" * 32)))
        with self.assertRaises(ValueError):
            self.run_check()
        pending.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            self.run_check(sha256="incorrect")
        self.assertFalse((self.base / "receipt.json").exists())
        self.assertEqual(self.run_check()[1], 0)
        self.assertEqual(self.run_check()[1], 0)

    def test_limit(self):
        (self.plan / "credits.json").write_text('{"Owens":45,"Puma":45}')
        with self.assertRaises(ValueError):
            self.run_check()


if __name__ == "__main__":
    unittest.main()
