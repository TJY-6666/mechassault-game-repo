"""Verify each original buffer, the skin, the actions and the embedded maps."""

import hashlib
import io
import json
import struct
import sys
from pathlib import Path

from PIL import Image


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load(path):
    glb = path.read_bytes()
    magic, v, n, length, tag = struct.unpack_from("<4sIII4s", glb)
    assert (magic, v, n, tag) == (b"glTF", 2, len(glb), b"JSON")
    doc = json.loads(glb[20:20+length])
    size, tag = struct.unpack_from("<I4s", glb, 20+length)
    assert tag == b"BIN\x00" and 28+length+size == n
    buf = memoryview(glb)[28+length:]
    assert 0 <= len(buf) - doc["buffers"][0]["byteLength"] <= 3
    blocks = []
    for info in doc["bufferViews"]:
        off = info.get("byteOffset", 0)
        assert off % 4 == 0 and off + info["byteLength"] <= len(buf)
        blocks.append(buf[off:off+info["byteLength"]])
    for a in doc["accessors"]:
        assert isinstance(a["count"], int) and a["count"] > 0
    return doc, blocks, digest(glb)


def verify(name):
    folder = Path("art") / name
    report = json.loads((folder / "Refined/build.json").read_text())
    original, old, h0 = load(folder / "Walk/KitFox-Walk.glb" if name == "KitFox" else folder / "Motion" / f"{name}-Motion-LOD0.glb")
    refined, new, h1 = load(folder / "Refined" / f"{name}-Refined.glb")
    assert h0 == report["source"] and h1 == report["output"]
    if name == "KitFox":
        assert len(refined["meshes"]) == len(original["meshes"]) == 16
        for k in ("nodes", "animations", "scenes"):
            assert refined[k] == original[k]
        for k in ("accessors", "textures"):
            assert refined[k][:len(original[k])] == original[k]
        assert refined["materials"][1:len(original["materials"])] == original["materials"][1:]
        for k, v in original["materials"][0].items():
            assert refined["materials"][0][k] == v
        for a, b in zip(original["meshes"], refined["meshes"]):
            assert len(b["primitives"]) >= len(a["primitives"])
            for source, upgraded in zip(a["primitives"], b["primitives"]):
                attrs = dict(upgraded["attributes"])
                if source.get("material") == 0:
                    tangent = refined["accessors"][attrs.pop("TANGENT")]
                    assert tangent["type"] == "VEC4" and tangent["componentType"] == 5126
                    assert tangent["count"] == original["accessors"][attrs["POSITION"]]["count"]
                assert source == {**upgraded, "attributes": attrs}
        assert refined["materials"][0]["normalTexture"]["index"] == 2
        assert refined["materials"][0]["occlusionTexture"]["index"] == 1
    else:
        for k in ("skins", "animations"):
            assert refined[k] == original[k], k
        for k in ("nodes", "meshes", "accessors", "materials", "images", "textures"):
            assert refined[k][:len(original[k])] == original[k], k
    replaced = {im["bufferView"] for im in original["images"]}
    for i, block in enumerate(old):
        if i not in replaced:
            assert new[i] == block, i
    for i, im in enumerate(refined["images"]):
        data = new[im["bufferView"]]
        with Image.open(io.BytesIO(data)) as bitmap:
            bitmap.load()
            if name == "KitFox" and i in (1, 2):
                assert bitmap.mode in ("P", "RGB") and "transparency" not in bitmap.info
            else:
                assert bitmap.mode == "RGB"
            if i < len(report["images"]):
                side = 8192 if name == "KitFox" and i == 0 else 4096
                assert bitmap.size == (side, side)
                assert digest(data) == report["images"][i]
    counts = [sum(refined["accessors"][p["indices"]]["count"]//3 for p in mesh["primitives"])
              for mesh in refined["meshes"]]
    if name == "KitFox":
        base = sum(original["accessors"][p["indices"]]["count"] // 3
                   for mesh in original["meshes"] for p in mesh["primitives"])
        assert sum(counts) - base == report["hardware"]["triangles"]
        print(name, sum(counts), "triangles including", base, "unchanged source faces, rigid tracks verified")
        return
    assert len(counts) == 2 and counts[1] == report["hardware"]["triangles"]
    print(name, "triangles", counts, "animations", len(refined["animations"]),
          "joints", len(refined["skins"][0]["joints"]), "source attributes verified")


if __name__ == "__main__":
    verify(sys.argv[1])
