"""只读检查 Hi3D 静态 GLB。用法：python tools/hi3d/inspect_glb.py 文件.glb

依赖 NumPy、SciPy、Pillow。按默认场景统计，要求无变换、无压缩的三角网格。
坐标为 +Y 上、+Z 前、+X 驾驶员左。足底是按 X 分半后最低 1% 高度的估计，
碎片和非站姿会干扰测量。统计按坐标精确合并接缝，不写回源模型。
"""

import argparse
import hashlib
import io
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components


def require(ok, message):
    if not ok:
        raise ValueError(message)


def number(value):
    require(type(value) is int and value >= 0, f"无效长度、偏移或编号 {value!r}")
    return value


def unpack(raw):
    require(len(raw) >= 28, "GLB 文件截断")
    magic, version, size, n, tag = struct.unpack_from("<4sIII4s", raw)
    require(
        (magic, version, size, tag) == (b"glTF", 2, len(raw), b"JSON"), "GLB 文件头错误"
    )
    require(n % 4 == 0 and 28 + n <= size, "JSON 块越界或未对齐")
    doc = json.loads(raw[20 : 20 + n])
    length, tag = struct.unpack_from("<I4s", raw, 20 + n)
    require(
        tag == b"BIN\0" and length % 4 == 0 and 28 + n + length == size,
        "需要一个完整的 BIN 块",
    )
    require(
        doc["asset"]["version"] == "2.0" and not doc.get("extensionsRequired"),
        "仅支持 glTF 2.0，不支持必需扩展或压缩",
    )
    require(not doc.get("skins") and not doc.get("animations"), "仅支持静态母版")
    require(
        len(doc["buffers"]) == 1 and "uri" not in doc["buffers"][0],
        "仅支持一个内嵌缓冲区",
    )
    limit = number(doc["buffers"][0]["byteLength"])
    require(0 <= length - limit < 4, "缓冲区与 BIN 长度不符")
    data = memoryview(raw)[28 + n :]
    views = []
    for view in doc["bufferViews"]:
        start, length = number(view.get("byteOffset", 0)), number(view["byteLength"])
        require(
            view["buffer"] == 0 and length and start + length <= limit,
            "bufferView 越界",
        )
        require(not view.get("extensions"), "不支持扩展 bufferView")
        views.append(data[start : start + length])
    return doc, views


def accessor(doc, views, index, kind):
    a = doc["accessors"][number(index)]
    require("sparse" not in a and a["type"] == kind, f"不支持的访问器 {index}")
    i = number(a["bufferView"])
    view, data = doc["bufferViews"][i], views[i]
    code = a["componentType"]
    normalized = a.get("normalized", False)
    if kind == "SCALAR":
        require(
            code in (5121, 5123, 5125) and not normalized and "byteStride" not in view,
            "索引必须为紧密排列的无符号整数",
        )
    else:
        require(
            (code == 5126 and not normalized)
            or (kind == "VEC2" and code in (5121, 5123) and normalized),
            "不支持的顶点格式",
        )
    dtype = np.dtype({5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[code])
    width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[kind]
    count, offset = number(a["count"]), number(a.get("byteOffset", 0))
    packed = width * dtype.itemsize
    stride = number(view.get("byteStride", packed))
    require(
        "byteStride" not in view or (4 <= stride <= 252 and stride % 4 == 0),
        "无效顶点步长",
    )
    require(
        not (offset % dtype.itemsize or view.get("byteOffset", 0) % dtype.itemsize),
        "访问器未对齐",
    )
    require(
        count
        and stride >= packed
        and offset + stride * (count - 1) + packed <= len(data),
        f"访问器 {index} 越界",
    )
    values = np.ndarray((count, width), dtype, data, offset, (stride, dtype.itemsize))
    require(np.isfinite(values).all(), f"访问器 {index} 含非有限值")
    return values / np.iinfo(dtype).max if normalized else values


def textures(doc, views):
    images = []
    for entry in doc.get("images", []):
        require("uri" not in entry, "仅支持内嵌贴图")
        data = views[number(entry["bufferView"])]
        with Image.open(io.BytesIO(data), formats=["JPEG", "PNG"]) as img:
            require(
                entry["mimeType"] == img.get_format_mimetype(), "贴图类型与声明不符"
            )
            images.append(
                {
                    "size": list(img.size),
                    "format": img.format,
                    "sha256": hashlib.sha256(data).hexdigest(),
                }
            )
            img.verify()
    bindings = []
    for material in doc.get("materials", []):
        require(not material.get("extensions"), "不支持扩展材质")
        roles = {}
        for block in [material, material.get("pbrMetallicRoughness", {})]:
            for key, info in block.items():
                if key.endswith("Texture"):
                    require(
                        not info.get("extensions") and info.get("texCoord", 0) == 0,
                        "仅支持 TEXCOORD_0 和无变换贴图",
                    )
                    tex = doc["textures"][number(info["index"])]
                    src = number(tex["source"])
                    require(
                        not tex.get("extensions") and src < len(images),
                        "贴图源无效或使用了扩展",
                    )
                    roles[key] = src
        bindings.append(roles)
    return images, bindings


def primitives(doc):
    scene = doc["scenes"][number(doc.get("scene", 0))]
    queue, seen = list(scene["nodes"]), set()
    while queue:
        i = number(queue.pop())
        require(i not in seen, "场景节点重复或循环引用")
        seen.add(i)
        node = doc["nodes"][i]
        queue.extend(node.get("children", []))
        require(
            not node.get("extensions")
            and "skin" not in node
            and node.get("translation", [0] * 3) == [0] * 3
            and node.get("scale", [1] * 3) == [1] * 3
            and node.get("rotation", [0, 0, 0, 1]) == [0, 0, 0, 1]
            and ("matrix" not in node or node["matrix"] == np.eye(4).ravel().tolist()),
            f"节点 {i} 存在变换、蒙皮或扩展，无法直接按局部坐标测量",
        )
        if "mesh" in node:
            yield from doc["meshes"][number(node["mesh"])]["primitives"]


def topology(positions, faces):
    # 仅使用被面引用的坐标。组合不同图元时，UV 缝两侧允许共享几何边。
    used, inverse = np.unique(faces, return_inverse=True)
    points, welded = np.unique(positions[used], axis=0, return_inverse=True)
    f = welded[inverse.reshape(faces.shape)].astype(np.int64)
    p = points[f].astype(np.float64)
    area = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    zero = int(np.sum(~area.any(axis=1)))
    del p, area
    a, b = f.ravel(), f[:, [1, 2, 0]].ravel()
    keys = np.minimum(a, b) * len(points) + np.maximum(a, b)
    order = np.argsort(keys)
    adjacent = np.diff(keys[order]) == 0
    cuts = np.r_[0, np.flatnonzero(~adjacent) + 1, len(order)]
    counts = np.diff(cuts)
    pairs = cuts[:-1][counts == 2]
    # 同一条边上的所有面按排序依次相连，单点接触不视为同一壳体。
    same = np.flatnonzero(adjacent)
    rows, cols = order[same] // 3, order[same + 1] // 3
    graph = coo_matrix(
        (np.ones(len(rows), np.uint8), (rows, cols)), shape=(len(f), len(f))
    )
    components, labels = connected_components(graph, directed=False)
    stats = {
        "vertices": len(positions),
        "unused_vertices": len(positions) - len(used),
        "welded_positions": len(points),
        "triangles": len(f),
        "zero_area_faces": zero,
        "edges": len(counts),
        "boundary_edges": int(np.count_nonzero(counts == 1)),
        "nonmanifold_edges": int(np.count_nonzero(counts > 2)),
        "winding_conflicts": int(np.sum(a[order[pairs]] == a[order[pairs + 1]])),
        "components": int(components),
        "largest_component_triangles": np.sort(np.bincount(labels))[::-1][:16].tolist(),
    }
    return points, stats


def bounds(p):
    return {"min": p.min(axis=0).tolist(), "max": p.max(axis=0).tolist()}


def inspect(raw, center_x=0.0):
    doc, views = unpack(raw)
    images, bindings = textures(doc, views)
    xyz, faces, parts = [], [], []
    offset = 0
    for prim in primitives(doc):
        require(
            prim.get("mode", 4) == 4
            and not prim.get("targets")
            and not prim.get("extensions"),
            "仅支持未压缩且无形态键的三角面",
        )
        attrs = prim["attributes"]
        require(
            not any(
                key.startswith("TEXCOORD_") and key != "TEXCOORD_0" for key in attrs
            ),
            "仅支持单套 UV",
        )
        p = accessor(doc, views, attrs["POSITION"], "VEC3")
        indices = (
            accessor(doc, views, prim["indices"], "SCALAR").ravel()
            if "indices" in prim
            else np.arange(len(p))
        )
        require(
            not len(indices) % 3 and indices.max() < len(p),
            "索引数量有误或超出顶点范围",
        )
        material = prim.get("material")
        roles = bindings[number(material)] if material is not None else {}
        uv = None
        if "TEXCOORD_0" in attrs:
            uv = accessor(doc, views, attrs["TEXCOORD_0"], "VEC2")
            require(len(uv) == len(p), "UV 与位置数量不符")
        require(not roles or uv is not None, "有贴图但没有 TEXCOORD_0")
        xyz.append(p)
        faces.append(indices.astype(np.int64).reshape(-1, 3) + offset)
        parts.append(
            {
                "triangles": len(indices) // 3,
                "material": material,
                "uv": bounds(uv) if uv is not None else None,
            }
        )
        offset += len(p)
    require(parts, "场景没有三角网格")
    points, stats = topology(np.vstack(xyz), np.vstack(faces))
    height = np.ptp(points[:, 1].astype(float))
    require(np.isfinite(center_x), "X 分界面必须为有限值")
    feet = {}
    for side, sign in (("left", 1), ("right", -1)):
        half = points[sign * (points[:, 0] - center_x) > 0]
        feet[side] = None
        if len(half):
            low = half[half[:, 1] <= half[:, 1].min() + height * 0.01]
            feet[side] = dict(vertices=len(low), **bounds(low))
    return {
        "sha256": hashlib.sha256(raw).hexdigest(),
        "bounds": bounds(points),
        "topology": stats,
        "feet_estimate": dict(center_x=center_x, **feet),
        "images": images,
        "material_textures": bindings,
        "primitives": parts,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument(
        "--center-x", type=float, default=0, help="沿 X 区分左右足的分界面"
    )
    args = parser.parse_args()
    try:
        print(
            json.dumps(
                inspect(args.path.read_bytes(), args.center_x),
                allow_nan=False,
                indent=2,
            )
        )
    except (
        ValueError,
        LookupError,
        TypeError,
        AttributeError,
        OSError,
        struct.error,
        Image.DecompressionBombError,
    ) as exc:
        parser.error(f"无法检查 {args.path}，{exc}")
