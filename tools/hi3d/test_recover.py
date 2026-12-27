import hashlib
import json
import struct
import tempfile
import unittest
import zipfile
import zlib
from pathlib import Path

from recover import VIEWS, check_candidate, stage
from test_inspect_glb import sample


def material(doc, data):
    # Two one-pixel PNG fixtures with valid headers and distinct hashes.
    def chunk(k, b):
        return struct.pack(">I", len(b)) + k + b + struct.pack(">I", zlib.crc32(k + b))

    doc["images"] = []
    for val in (40, 200):
        image = (
            b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes([0, val])))
            + chunk(b"IEND", b"")
        )
        data.extend(bytes(-len(data) % 4))
        doc["images"].append(
            {"bufferView": len(doc["bufferViews"]), "mimeType": "image/png"}
        )
        doc["bufferViews"].append(
            {"buffer": 0, "byteOffset": len(data), "byteLength": len(image)}
        )
        data.extend(image)
    doc["buffers"][0]["byteLength"] = len(data)
    doc["textures"] = [{"source": 0}, {"source": 1}]
    doc["materials"] = [
        {
            "pbrMetallicRoughness": {
                "baseColorTexture": {"index": 0},
                "metallicRoughnessTexture": {"index": 1},
            }
        }
    ]
    doc["meshes"][0]["primitives"][0]["material"] = 0


class Recovery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.base = self.root / "art/Summoner/Hi3D"
        self.base.mkdir(parents=True)
        self.plan = self.root / "tools/mech-plan"
        self.plan.mkdir(parents=True)
        self.task = "a" * 32
        (self.base / "README.md").write_text(f"任务 `{self.task}`")
        for view in VIEWS:
            (self.base / view).write_text(view)
        (self.plan / "budget.json").write_text(
            '{"pointsPerModel":45,"generation":{"pbr":true}}'
        )
        (self.plan / "credits.json").write_text('{"Summoner":45}')
        (self.base / "charge.json").write_text(
            json.dumps(
                {
                    "task_id": self.task,
                    "before": 270,
                    "after": 225,
                    "charged": 45,
                    "basis": "balance_delta",
                }
            )
        )
        (self.base / "inputs.json").write_text(
            json.dumps(
                {
                    "sha256": {
                        k: hashlib.sha256(k.encode()).hexdigest() for k in VIEWS
                    },
                    "quoteSnapshot": {
                        "parameters": {"pbr": True},
                        "estimated_points": 45,
                    },
                }
            )
        )
        self.source = self.root / "test.glb"
        self.raw = sample(edit=material)
        self.source.write_bytes(self.raw)

    def check(self):
        return check_candidate(self.root, "Summoner", self.task, self.source)

    def test_stage(self):
        out = self.root / "candidate"
        args = self.check()
        stage(out, "Summoner", *args)
        self.assertEqual((out / "Summoner-Hi3D.glb").read_bytes(), self.raw)
        self.assertEqual(
            json.loads((out / "candidate.json").read_text())["status"], "pending_review"
        )
        with self.assertRaises(FileExistsError):
            stage(out, "Summoner", *args)
        self.assertFalse((self.base / "receipt.json").exists())
        self.assertEqual((self.plan / "credits.json").read_text(), '{"Summoner":45}')

    def test_zip(self):
        self.source = self.root / "review.zip"
        with zipfile.ZipFile(self.source, "w") as z:
            z.writestr("../outside.glb", self.raw)
        self.assertEqual(self.check()[0], self.raw)
        self.assertFalse((self.root.parent / "outside.glb").exists())
        with zipfile.ZipFile(self.source, "a") as z:
            z.writestr("second.glb", self.raw)
        with self.assertRaises(ValueError):
            self.check()

    def test_wrong_asset(self):
        other = self.root / "art/Thor/Hi3D"
        other.mkdir(parents=True)
        (other / "Thor-Hi3D.glb").write_bytes(self.raw)
        with self.assertRaises(ValueError):
            self.check()
        self.source.write_bytes(sample())
        with self.assertRaises(ValueError):
            self.check()
        self.source.write_bytes(self.raw[:-3])
        with self.assertRaises(ValueError):
            self.check()

    def test_wrong_task_or_views(self):
        with self.assertRaises(ValueError):
            check_candidate(self.root, "Summoner", "b" * 32, self.source)
        (self.base / "front.png").write_bytes(b"modified")
        with self.assertRaises(ValueError):
            self.check()

    def test_wrong_charge(self):
        (self.plan / "credits.json").write_text('{"Summoner":0}')
        with self.assertRaises(ValueError):
            self.check()


if __name__ == "__main__":
    unittest.main()
