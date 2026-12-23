"""内存构造小型 GLB，运行 python tools/hi3d/test_inspect_glb.py。"""

import json
import struct
import unittest

from inspect_glb import inspect


def sample(indices=(0, 1, 2, 3, 2, 1), edit=None):
    # 顶点 4 与顶点 0 同坐标、不同 UV。位置与 UV 交错存储。
    vertices = [
        (-1, 0, 0, 0, 0),
        (1, 0, 0, 1, 0),
        (-1, 1, 0, 0, 1),
        (1, 1, 0, 1, 1),
        (-1, 0, 0, 1, 1),
        (0, 0, 1, 0.5, 0.5),
    ]
    data = bytearray().join(struct.pack("<5f", *v) for v in vertices)
    start = len(data)
    data.extend(bytes(indices))
    doc = {
        "asset": {"version": "2.0"},
        "buffers": [{"byteLength": len(data)}],
        "bufferViews": [
            {"buffer": 0, "byteLength": start, "byteStride": 20},
            {"buffer": 0, "byteOffset": start, "byteLength": len(indices)},
        ],
        "accessors": [
            {
                "bufferView": 0,
                "componentType": 5126,
                "type": "VEC3",
                "count": len(vertices),
            },
            {
                "bufferView": 0,
                "byteOffset": 12,
                "componentType": 5126,
                "type": "VEC2",
                "count": len(vertices),
            },
            {
                "bufferView": 1,
                "componentType": 5121,
                "type": "SCALAR",
                "count": len(indices),
            },
        ],
        "meshes": [
            {
                "primitives": [
                    {"attributes": {"POSITION": 0, "TEXCOORD_0": 1}, "indices": 2}
                ]
            }
        ],
        "nodes": [{"children": [1]}, {"mesh": 0}],
        "scenes": [{"nodes": [0]}],
    }
    if edit:
        edit(doc, data)
    encoded = json.dumps(doc).encode()
    encoded += b" " * (-len(encoded) % 4)
    data.extend(bytes(-len(data) % 4))
    size = 28 + len(encoded) + len(data)
    header = struct.pack("<4sIII4s", b"glTF", 2, size, len(encoded), b"JSON")
    return header + encoded + struct.pack("<I4s", len(data), b"BIN\0") + data


class Inspection(unittest.TestCase):
    def test_strided_positions_and_uv(self):
        result = inspect(sample())
        self.assertEqual(result["topology"]["boundary_edges"], 4)
        self.assertEqual(result["topology"]["unused_vertices"], 2)
        self.assertEqual(result["bounds"]["max"], [1, 1, 0])
        self.assertEqual(result["primitives"][0]["uv"]["max"], [1, 1])
        self.assertEqual(result["feet_estimate"]["left"]["min"], [1, 0, 0])
        self.assertEqual(result["feet_estimate"]["right"]["min"], [-1, 0, 0])

    def test_topology(self):
        seam = inspect(sample((0, 1, 2, 4, 2, 3)))["topology"]
        self.assertEqual(seam["welded_positions"], 4)
        self.assertEqual(seam["components"], 1)
        touch = inspect(sample((0, 1, 2, 4, 3, 5)))["topology"]
        self.assertEqual(touch["components"], 2)
        fan = inspect(sample((0, 1, 2, 3, 2, 1, 5, 1, 2)))["topology"]
        self.assertEqual(fan["nonmanifold_edges"], 1)

    def test_invalid_input(self):
        self.assertRaises(ValueError, inspect, sample()[:-1])
        self.assertRaises(ValueError, inspect, sample((0, 1, 6)))
        for edit in (
            lambda d, b: d["bufferViews"][1].update(byteLength=7),
            lambda d, b: d["accessors"][1].update(byteOffset=16),
            lambda d, b: d["nodes"][0].update(translation=[1, 2, 3]),
            lambda d, b: d["nodes"][0].update(children=[0]),
            lambda d, b: struct.pack_into("<f", b, 0, float("inf")),
            lambda d, b: struct.pack_into("<f", b, 12, float("nan")),
        ):
            self.assertRaises(ValueError, inspect, sample(edit=edit))


if __name__ == "__main__":
    unittest.main()
