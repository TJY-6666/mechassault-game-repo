"""Owens 顶板的六处重复投影。仅重定向受影响的原始面角，保留前端真黄环。"""

import numpy as np

# 8192² 原图上同侧顶板的干净漆面中心（左上原点）和投射角。
# 背板虽然颜色相近，金属度中位值约 71，和顶板约 177 的反光差异明显。
_PAINT = {"L": (1, (1082, 3394), 240), "R": (-1, (5202, 3982), 270)}


def clean_pod(side, p, f, u, m):
    """在切开的 Pod.L / Pod.R 上原位更新 glTF 面角 UV，并返回 u。"""
    sign, origin, angle = _PAINT[side]
    x, _y, z = p.T
    # 先排除封口、前后板、外缘和内侧肩轴，再检查三角形与投影圆的相交。
    plane = (z > 406.4) & (z < 407.5) & (sign * x > 290) & (sign * x < 415)
    ids = np.flatnonzero((m == 0) & plane[f].all(1))
    xy = p[f[ids], :2] * [sign, 1]
    edge = np.roll(xy, -1, axis=1) - xy
    length2 = (edge * edge).sum(2)
    hit = np.zeros(len(ids), bool)
    for center in ((342, 81.5), (342, 15.5), (384, 48.5)):
        offset = center - xy
        t = np.clip((edge * offset).sum(2) / np.maximum(length2, 1e-12), 0, 1)
        near = ((offset - t[:, :, None] * edge) ** 2).sum(2)
        cross = edge[:, :, 0] * offset[:, :, 1] - edge[:, :, 1] * offset[:, :, 0]
        inside = (cross > 0).all(1) | (cross < 0).all(1)
        # 实测黄边半径至多 21.1，额外留出黑色轮廓与过滤余量。
        hit |= inside | (near < 23.5**2).any(1)
    if not hit.any():
        raise ValueError(f"Pod.{side} 找不到预期的原始顶板，请检查坐标与缩放")
    # 整片连续平面投射，维持原 UV 朝向和两张 PBR 图的对应关系。
    rad = np.deg2rad(angle)
    c, s = np.cos(rad), np.sin(rad)
    basis = np.array([[c, s], [sign * s, -sign * c]])
    u[ids[hit]] = (origin + 1.3 * (xy[hit] - [357, 46]) @ basis) / 8192
    return u
