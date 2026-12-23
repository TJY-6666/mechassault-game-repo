"""从工具已审阅的静态 GLB 获取刚性拆件的初始表面。"""

from hashlib import sha256

import numpy as np

from .inspect_glb import accessor, primitives, require, unpack


def surface(path, expected_sha256):
    """使用 Blender 方向和千分之一母版单位。UV 维持 glTF 的左上原点，按面角分开。"""
    data = path.read_bytes()
    require(sha256(data).hexdigest() == expected_sha256, "母版校验失败")
    doc, buffers = unpack(data)
    (prim,) = primitives(doc)
    require(
        prim.get("mode", 4) == 4 and not prim.get("extensions"), "期望未压缩三角网格"
    )
    attributes = prim["attributes"]
    pos = accessor(doc, buffers, attributes["POSITION"], "VEC3")
    uv = accessor(doc, buffers, attributes["TEXCOORD_0"], "VEC2")
    index = accessor(doc, buffers, prim["indices"], "SCALAR").reshape(-1, 3)
    require(len(pos) == len(uv) and index.max() < len(pos), "坐标与 UV 不匹配")
    points, inverse = np.unique(
        pos[:, [0, 2, 1]] * [1000, -1000, 1000], axis=0, return_inverse=True
    )
    faces = inverse.reshape(-1)[index].astype("i")
    return points, faces, uv[index], np.zeros(len(faces), "B")
