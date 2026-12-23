"""Owens 三角网格只读标定。输入直立静止 GLB，输出到 tmp/owens-alignment/。

/workspace/scratch/uller-g/venv/bin/python -B tools/owens/fit/align.py [模型.glb]
依赖 numpy、scipy、trimesh 4.7+、Pillow。单位为静止全高，+Y 向上、
+Z 向前、+X 驾驶员左侧。只做等比缩放、绕竖轴旋转、平移，无镜像或拉伸。
"""

import argparse
import csv
import hashlib
import io
import json
import struct
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd

ROOT = Path(__file__).resolve().parents[3]
ART = ROOT / "art/Owens"
SOURCE = ART / "Hi3D"
FIT = ART / "Fit/trajectory.json"
OUT = ROOT / "tmp/owens-alignment"
CAM = {
    "front": (0, 1, 2, 1, "正面"),
    "back": (0, -1, 2, -1, "背面"),
    "left": (2, -1, 0, 1, "机体左侧"),
    "right": (2, 1, 0, -1, "机体右侧"),
}
JOINTS = (("Hip", 0.035, 0.083), ("Knee", 0.023, 0.064), ("Ankle", 0.016, 0.041))
SIDES = (("L", 1, "left"), ("R", -1, "right"))
# tools/hi3d/surface.py 的拆件坐标。它只接受已应用节点变换的网格。
SURFACE = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)


def read_model(path):
    raw = path.read_bytes()
    magic, version, size, length, kind = struct.unpack_from("<4sIII4s", raw)
    if (magic, version, size, kind) != (b"glTF", 2, len(raw), b"JSON"):
        raise ValueError("需要内嵌静态 GLB 2.0")
    doc = json.loads(raw[20 : 20 + length])
    if any("uri" in item for k in ("buffers", "images") for item in doc.get(k, [])):
        raise ValueError("诊断仅读取内嵌资源")
    if doc.get("skins") or any(
        "targets" in p for m in doc["meshes"] for p in m["primitives"]
    ):
        raise ValueError("请先固定蒙皮与形变目标姿态")
    scene = trimesh.load_scene(
        io.BytesIO(raw), file_type="glb", process=False, skip_materials=True
    )
    mesh = scene.to_geometry()  # 应用 GLB 各节点至场景的变换
    if not isinstance(mesh, trimesh.Trimesh) or not len(mesh.faces):
        raise ValueError("需要三角网格")
    v, f = np.asarray(mesh.vertices), np.asarray(mesh.faces)
    if not np.isfinite(v).all() or f.min() < 0 or f.max() >= len(v):
        raise ValueError("非法坐标或三角索引")
    return v, f, hashlib.sha256(raw).hexdigest()


def reference(name):
    # 只提取测量掩模，原图不写回。排除大部分浅色地面阴影及离散噪点。
    with Image.open(SOURCE / (name + ".png")) as im:
        if im.size != (1254, 1254):
            raise ValueError("图像尺寸与标定记录不符")
        brightness = np.asarray(im.convert("RGB")).mean(2)
        # 这组原图最暗的空白边缘均值约为 235。浅色顶甲和胫甲需保留，
        # 只在靠地 99 行用更低的阈值排除阴影。
        dark = brightness < 228
        dark[1155:] = brightness[1155:] < 195
    labels, count = nd.label(nd.binary_closing(dark, iterations=2))
    if not count:
        raise ValueError(name + " 轮廓为空")
    return labels == 1 + np.argmax(np.bincount(labels.ravel())[1:])


def raster(xyd, faces, shape):
    """逐三角面正交 Z 缓冲，像素中心取重心插值。朝相机为正，近处取最大深度。"""
    h, w = shape
    z = np.full(h * w, -np.inf, dtype=np.float32)
    for i in range(0, len(faces), 32768):
        t = xyd[faces[i : i + 32768]]
        ax, ay, az = t[:, 0].T
        bx, by, bz = (t[:, 1] - t[:, 0]).T
        cx, cy, cz = (t[:, 2] - t[:, 0]).T
        det = bx * cy - by * cx
        lo = np.maximum(0, np.ceil(t[:, :, :2].min(1)).astype(int))
        hi = np.minimum((w - 1, h - 1), np.floor(t[:, :, :2].max(1)).astype(int))
        nx, ny = np.maximum(0, hi - lo + 1).T
        counts = np.where(np.abs(det) < 1e-9, 0, nx * ny)
        nonempty = np.flatnonzero(counts)
        # 限制大量长三角形的峰值内存，单个面最多占一个画幅。
        group = counts[nonempty].cumsum() // 400000
        for idx in np.split(nonempty, np.flatnonzero(np.diff(group)) + 1):
            if not len(idx):
                continue
            j = np.repeat(idx, counts[idx])
            offsets = np.arange(len(j)) - np.repeat(
                counts[idx].cumsum() - counts[idx], counts[idx]
            )
            y, x = np.divmod(offsets, nx[j])
            x += lo[j, 0]
            y += lo[j, 1]
            dx, dy = x - ax[j], y - ay[j]
            u = (dx * cy[j] - dy * cx[j]) / det[j]
            v = (dy * bx[j] - dx * by[j]) / det[j]
            keep = (u >= -1e-7) & (v >= -1e-7) & (u + v <= 1 + 1e-7)
            values = az[j] + u * bz[j] + v * cz[j]
            np.maximum.at(z, (y * w + x)[keep], values[keep])
    z[~np.isfinite(z)] = np.nan
    return z.reshape(h, w)


def project(p, name, camera):
    i, sign, d, depthsign, _ = CAM[name]
    return np.stack(
        [
            camera["center"] + sign * camera["pixels"] * p[..., i],
            camera["ground"] - camera["pixels"] * p[..., 1],
            depthsign * p[..., d],
        ],
        axis=-1,
    )


def register(v, f, masks, views, yaw):
    low, high = v.min(0), v.max(0)
    q = np.quantile(v, [0.0002, 0.9998], axis=0)
    # 极少量游离碎片不参与定标，但保留在三角投影和误差中。
    cutoff = 0.015 * (q[1, 1] - q[0, 1])
    low = np.where(q[0] - low > cutoff, q[0], low)
    high = np.where(high - q[1] > cutoff, q[1], high)
    height = high[1] - low[1]
    if height <= 0:
        raise ValueError("模型竖轴高度无效")
    origin = (low + high) * 0.5
    origin[1] = low[1]
    unit = (v - origin) / height
    # 以同一世界坐标栅格比较四投影，左右和正背共享各自的横轴偏移。
    grid = 321
    scale = 240
    u = (np.arange(grid) - 160) / scale
    y = (280 - np.arange(grid)) / scale
    ref = {}
    for name, mask in masks.items():
        c = views[name]
        col = np.rint(c["center"] + u * c["pixels"] * CAM[name][1]).astype(int)
        row = np.rint(c["ground"] - y * c["pixels"]).astype(int)
        ref[name] = mask[np.ix_(row.clip(0, 1253), col.clip(0, 1253))]
    candidates = []
    if yaw is not None:
        a = np.radians(yaw)
        unit = unit @ np.array(
            [[np.cos(a), 0, -np.sin(a)], [0, 1, 0], [np.sin(a), 0, np.cos(a)]]
        )
    projections = {}
    for i, j in [(0, 2), (2, 0)]:
        xyz = unit[:, [i, 1, j]] * [scale, -scale, 1] + [160, 280, 0]
        projections[i] = np.isfinite(raster(xyz, f, (grid, grid)))
    for angle, x, z in [(0, 1, 3), (90, 3, -1), (180, -1, -3), (270, -3, 1)]:
        if yaw is not None and angle:
            break
        score, shift = [], []
        for axis, pair in [(x, ("front", "back")), (z, ("left", "right"))]:
            m = projections[abs(axis) - 1][:, :: int(np.sign(axis))]

            def match(dx, m=m, pair=pair):
                shifted = np.roll(m, dx, 1)
                if dx > 0:
                    shifted[:, :dx] = False
                if dx < 0:
                    shifted[:, dx:] = False
                return np.mean(
                    [
                        np.sum(shifted & ref[k])
                        / max(1, np.sum(m) + np.sum(ref[k] & ~shifted))
                        for k in pair
                    ]
                )

            best, step = max((match(d), d) for d in range(-32, 33))
            score.append(best)
            shift.append(step / scale)
        candidates.append(
            {
                "yaw": angle if yaw is None else yaw,
                "score": np.mean(score),
                "shift": shift,
            }
        )
    best = max(candidates, key=lambda c: c["score"])
    a = np.radians(best["yaw"])
    m = np.eye(4)
    m[:3, :3] = (
        np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
        / height
    )
    dx, dz = best["shift"]
    m[:3, 3] = np.array([dx, 0, dz]) - m[:3, :3] @ origin
    return m, candidates


def circle_search(depth, initial, pixels, rlo, rhi):
    """在侧向深度梯度中找圆盖。以径向一致性评估，不从涂装图案推测轴心。"""
    x, y = initial
    radius = int(np.ceil((rhi + 0.08) * pixels))
    x0, y0 = max(0, int(x) - radius), max(0, int(y) - radius)
    z = depth[y0 : int(y) + radius + 1, x0 : int(x) + radius + 1]
    z = np.clip(np.nan_to_num(z, nan=0), 0.06, 0.33)
    gy, gx = np.gradient(nd.gaussian_filter(z, 1.7))
    norm = np.maximum(np.hypot(gx, gy), 0.0012)
    gx, gy = gx / norm, gy / norm
    t = np.arange(64) * 2 * np.pi / 64
    cs, sn = np.cos(t), np.sin(t)
    best = (0, x, y, 0, 0)
    for delta, step, dr in [(64, 5, 3), (6, 1, 1)]:
        _, midx, midy, _, _ = best
        off = np.arange(-delta, delta + 1, step)
        X, Y = [q.reshape(-1, 1) for q in np.meshgrid(midx + off, midy + off)]
        prior = np.exp(
            -0.5 * ((X[:, 0] - x) ** 2 + (Y[:, 0] - y) ** 2) / (0.053 * pixels) ** 2
        )
        for r in np.arange(rlo * pixels, rhi * pixels + 1, dr):
            xx = np.rint(X + r * cs - x0).astype(int).clip(0, z.shape[1] - 1)
            yy = np.rint(Y + r * sn - y0).astype(int).clip(0, z.shape[0] - 1)
            radial = gx[yy, xx] * cs + gy[yy, xx] * sn
            # 避免把偶然横过中心的直线边缘当作圆环。
            score = np.abs(np.mean(radial, axis=1))
            val = score * prior
            i = int(np.argmax(val))
            if val[i] > best[0]:
                best = val[i], X[i, 0], Y[i, 0], r, score[i]
    return best


def locate(vertices, depths, views, rest):
    joints, rings = {}, {}
    for side, sign, name in SIDES:
        cam = views[name]
        pixels = cam["pixels"]
        lateral = []
        for bone, lo, hi in JOINTS:
            key = bone + "." + side
            start = rest[key]
            u, v, _ = project(start, name, cam)
            score, x, y, radius, coherence = circle_search(
                depths[name], (u, v), pixels, lo, hi
            )
            candidate = np.array(
                [
                    start[0],
                    (cam["ground"] - y) / pixels,
                    -sign * (x - cam["center"]) / pixels,
                ]
            )
            accepted = score >= 0.32 and np.linalg.norm(candidate - start) <= 0.070
            p = candidate if accepted else start.copy()
            rings[key] = {
                "center_px": [x, y],
                "radius_px": radius,
                "coherence": coherence,
                "score": score,
                "used": bool(accepted),
            }
            if accepted and bone in ("Knee", "Ankle"):
                # 踝孔内圈小于外盖。沿轴心左右各找一次轮廓，以较近的边缘为保护半径。
                spans = []
                for s in (-1, 1):
                    scan = depths[name][round(y) - 2 : round(y) + 3, round(x) :: s]
                    edges = np.flatnonzero(np.sum(np.isfinite(scan), axis=0) < 3)
                    if len(edges):
                        spans.append(int(edges[0]))
                guard = min(spans) if spans else radius
                rings[key]["cover_px"] = max(radius, min(guard, hi * pixels))
            local = (
                np.sum((vertices[:, 1:] - p[1:]) ** 2, axis=1)
                < (max(radius / pixels, 0.025) * 0.78) ** 2
            )
            X = sign * vertices[local, 0]
            X = X[(X > 0.097) & (X < 0.316)]
            if len(X) > 15:
                bounds = np.quantile(X, [0.02, 0.98])
                rings[key]["x_range"] = sorted(sign * bounds)
                lateral.append(np.mean(bounds))
            joints[key] = p
        x = np.median(lateral) if lateral else abs(rest["Hip." + side][0])
        for bone, _, _ in JOINTS:
            joints[bone + "." + side][0] = x * sign
        # 胯轴保持同一矢状面，横杆轴心采用舱体外围的空间包围盒中点。
        pod = vertices[(vertices[:, 0] * sign > 0.276) & (vertices[:, 1] > 0.653)]
        if len(pod) > 10 and np.ptp(pod[:, 0]) > 0.09:
            joints["Pod." + side] = np.mean(
                np.quantile(pod, [0.004, 0.996], axis=0), axis=0
            )
        else:
            joints["Pod." + side] = rest["Pod." + side].copy()
    return joints, rings


def foot_support(v, joints):
    """报告原始最低点及底面低位带前后缘，便于区分悬足、尖刺和脚掌。"""
    supports = {}
    for side, sign, _ in SIDES:
        leg = sign * v[:, 0]
        foot = v[(leg > 0.061) & (leg < 0.355) & (v[:, 1] < 0.080)]
        if len(foot) < 10:
            continue
        floor = np.quantile(foot[:, 1], 0.008)
        sole = foot[abs(foot[:, 1] - floor) < 0.005]
        if len(sole) < 4:
            continue
        low, high = np.quantile(sole[:, 2], [0.005, 0.995])
        if high - low < 0.09:
            continue
        supports[side] = {
            "lowest": foot[:, 1].min(),
            "floor": floor,
            "length": high - low,
            "vertices_in_band": len(sole),
            "bounds": [sole.min(0), sole.max(0)],
        }
        for part, z in (("Toe", high), ("Heel", low)):
            joints[part + "." + side] = np.array([joints["Ankle." + side][0], floor, z])
    return supports


def section(vertices, faces, center, normal, window, radius):
    """对轴座局部作平行切片。只统计局部表面的真实相交线段总长。"""
    d = (vertices - center) @ normal
    low, high = center - window, center + window
    subset = faces
    for axis in range(3):
        coords = vertices[:, axis][subset]
        subset = subset[(coords.max(1) >= low[axis]) & (coords.min(1) <= high[axis])]
    if not len(subset):
        return [], None
    signs = d[subset]
    lo = signs.min(1)
    hi = signs.max(1)
    offsets = (np.linspace(-1, 1, 33) + 0.00001) * radius
    rows = []
    for delta in offsets:
        tri = subset[(lo < delta) & (hi >= delta)]
        if not len(tri):
            continue
        sd = d[tri] - delta
        hits = (sd < 0) != (np.roll(sd, -1, axis=1) < 0)
        fr, to = tri[hits], np.roll(tri, -1, axis=1)[hits]
        alpha = (delta - d[fr]) / (d[to] - d[fr])
        cross = vertices[fr] + (vertices[to] - vertices[fr]) * alpha[:, None]
        segments = cross.reshape(-1, 2, 3)
        # 按窗口的六个平面裁剪线段。保留端点都在窗口外的贯穿线段。
        start, end = segments.transpose((1, 0, 2))
        span = end - start
        parallel = np.abs(span) < 1e-10
        inside = ~np.any(parallel & ((start < low) | (start > high)), axis=1)
        t0 = np.divide(
            low - start, span, out=np.full_like(span, -np.inf), where=~parallel
        )
        t1 = np.divide(
            high - start, span, out=np.full_like(span, np.inf), where=~parallel
        )
        enter = np.maximum(0, np.minimum(t0, t1).max(axis=1))
        leave = np.minimum(1, np.maximum(t0, t1).min(axis=1))
        inside &= leave > enter
        if not inside.any():
            continue
        a = start[inside] + span[inside] * enter[inside, None]
        b = start[inside] + span[inside] * leave[inside, None]
        length = np.linalg.norm(a - b, axis=1).sum()
        if length < 1e-8:
            continue
        points = np.vstack([a, b])
        rows.append(
            {
                "offset": delta,
                "length": length,
                "segments": len(a),
                "min": points.min(0),
                "max": points.max(0),
                "window_edge": bool(
                    (np.abs(points - center) > np.asarray(window) - 0.002).any()
                ),
            }
        )
    if not rows:
        return [], None
    # 极短残片不能替代完整的轴座接缝。局部变窄且近预期轴心者优先。
    median = np.median([r["length"] for r in rows])
    choices = [r for r in rows if r["length"] >= median * 0.40]
    best = min(
        choices, key=lambda r: r["length"] / median + 0.15 * (r["offset"] / radius) ** 2
    )
    return rows, best


def waist_lip(depths, views, torso_y):
    """正背甲板中央的同步深度突变。取离躯干标定高度最近的台阶下缘。"""
    samples = torso_y + np.arange(-50, 81) * 0.0005
    step = 0.0025
    jumps = []
    for view in ("front", "back"):
        cam = views[view]
        x, scale = cam["center"], cam["pixels"]
        width = round(0.054 * scale)
        stripe = depths[view][:, x - width : x + width + 1]

        def sample(y, stripe=stripe, cam=cam, scale=scale):
            return stripe[np.rint(cam["ground"] - y * scale).astype(int)]

        delta = sample(samples + step) - sample(samples - step)
        delta[~np.isfinite(delta)] = 0
        jumps.append(np.median(delta, axis=1))
    strong = (np.minimum(*jumps) > 0.003) & (np.maximum(*jumps) > 0.010)
    labels, count = nd.label(strong)
    lips = []
    for group in range(1, count + 1):
        idx = np.flatnonzero(labels == group)
        if len(idx) < 3:
            continue
        i = idx[len(idx) // 2]
        lips.append(
            {
                "lower": samples[idx[0]],
                "peak": samples[i],
                "front_step": jumps[0][i],
                "back_step": jumps[1][i],
            }
        )
    return sorted(lips, key=lambda a: abs(a["lower"] - torso_y))


def cuts(v, f, pivots, inv, lips, rings, views):
    # 法向量和窗口都在标定坐标中。只作为手工分件的定位依据，不能全局无限延伸。
    waist, radius = (lips[0]["lower"], 0.002) if lips else (0.655, 0.04)
    specs = [("Waist", [0, waist, 0], [0, 1, 0], [0.195, 0.07, 0.235], radius)]
    for side, sign, _ in SIDES:
        hip, knee, ankle, pod = (
            pivots[k + "." + side] for k in ("Hip", "Knee", "Ankle", "Pod")
        )
        unit = lambda v: v / np.linalg.norm(v)
        axis = unit(hip - knee) - unit(ankle - knee)
        axis[0] = 0
        specs.extend(
            [
                (
                    "Shoulder." + side,
                    [0.239 * sign, *pod[1:]],
                    [sign, 0, 0],
                    [0.100, 0.158, 0.164],
                    0.058,
                ),
                (
                    "Hip." + side,
                    [0.139 * sign, *hip[1:]],
                    [sign, 0, 0],
                    [0.080, 0.076, 0.119],
                    0.041,
                ),
                ("Knee." + side, knee, unit(axis), [0.097, 0.083, 0.108], 0.021),
                ("Ankle." + side, ankle, [0, 1, 0], [0.116, 0.065, 0.138], 0.025),
            ]
        )
    result = {}
    with (OUT / "slices.csv").open("w", encoding="utf-8", newline="") as stream:
        w = csv.writer(stream)
        w.writerow(
            [
                "region",
                "offset",
                "surface_length",
                "segments",
                "touches_window",
                "selected",
            ]
        )
        for label, center, normal, box, limit in specs:
            center, normal = np.asarray(center), np.asarray(normal, float)
            rows, best = section(v, f, center, normal, box, limit)
            entry = result[label] = {
                "search_center": center,
                "half_window": box,
                "search_radius": limit,
                "normal": normal,
                "selected": None,
            }
            if best is None:
                continue
            pos = center + normal * best["offset"]
            n = inv[:3, :3] @ normal
            n /= np.linalg.norm(n)
            world = (inv @ np.r_[pos, 1])[:3]
            entry["selected"] = {
                **best,
                "fit_point": pos,
                "glb_point": world,
                "glb_normal": n,
                "surface_point": 1000 * SURFACE @ world,
                "surface_normal": SURFACE @ n,
            }
            if label.startswith(("Knee.", "Ankle.")) and rings[label]["used"]:
                cam = views["left" if label.endswith(".L") else "right"]
                r = rings[label]["cover_px"] / cam["pixels"]
                if abs(best["offset"]) < r:
                    entry["protect_cover"] = {
                        "center_fit": pivots[label],
                        "radius_fit": r,
                        "radius_surface": r * np.linalg.norm(inv[:3, 0]) * 1000,
                    }
            for row in rows:
                w.writerow(
                    [
                        label,
                        round(row["offset"], 7),
                        round(row["length"], 7),
                        row["segments"],
                        int(row["window_edge"]),
                        int(row is best),
                    ]
                )
    with (OUT / "cuts.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        cols = ("fit_point", "normal", "surface_point", "surface_normal")
        writer.writerow(
            ["region"] + [k + "_" + d for k in cols for d in "xyz"] + ["touches_window"]
        )
        for label, entry in result.items():
            best = entry["selected"]
            if best is not None:
                row = np.r_[
                    best["fit_point"],
                    entry["normal"],
                    best["surface_point"],
                    best["surface_normal"],
                ]
                writer.writerow([label, *np.round(row, 8), int(best["window_edge"])])
    return result


def diagnostics(name, cam, ref, depth, rest, joints, rings, planes):
    from scipy.ndimage import binary_dilation, binary_erosion, distance_transform_edt

    mesh = np.isfinite(depth)
    edge = lambda m: m & ~binary_erosion(m)
    ref_edge, mesh_edge = edge(ref), edge(mesh)
    diff = np.r_[
        distance_transform_edt(~ref_edge)[mesh_edge],
        distance_transform_edt(~mesh_edge)[ref_edge],
    ]
    denom = np.sum(mesh | ref)
    stats = {
        "iou": np.sum(mesh & ref) / denom,
        "extra": np.sum(mesh & ~ref) / denom,
        "missing": np.sum(ref & ~mesh) / denom,
        "median_px": np.median(diff),
        "p95_px": np.percentile(diff, 95),
        "touches_frame": bool(mesh[[0, -1]].any() or mesh[:, [0, -1]].any()),
    }
    # 以三角深度着色，参考图只提供测量所得轮廓。原始像素不参与画面合成。
    rgb = np.broadcast_to(np.array([20, 25, 28], np.uint8), (*mesh.shape, 3)).copy()
    gy, gx = np.gradient(
        nd.gaussian_filter(np.nan_to_num(depth, nan=-0.6), 1.15) * cam["pixels"]
    )
    shade = np.clip(
        (0.85 + 0.45 * gx + 0.42 * gy) / np.sqrt(1 + gx**2 + gy**2), -0.6, 1
    )
    rgb[mesh] = np.clip(
        65 + shade[mesh, None] * 95 + 72 * depth[mesh, None] + [0, 12, 15], 20, 230
    )
    rgb[mesh & ~ref] = [163, 83, 49]
    rgb[ref & ~mesh] = [47, 109, 135]
    rgb[binary_dilation(ref_edge)] = [90, 205, 255]
    rgb[binary_dilation(mesh_edge)] = [248, 159, 85]
    image = Image.new("RGB", (1700, 1254), (26, 34, 38))
    image.paste(Image.fromarray(rgb), (0, 0))
    pen = ImageDraw.Draw(image)
    noto = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
    use_cn = Path(noto).exists()

    def font(size):
        return (
            ImageFont.truetype(noto, size, index=2)
            if use_cn
            else ImageFont.load_default(size=size)
        )

    small, body, big = font(19), font(22), font(34)

    def desc(y, zh, en, color="#dce4e4", face=body):
        pen.text((1280, y), zh if use_cn else en, font=face, fill=color)

    def pix(c):
        return tuple(project(c, name, cam)[:2])

    def stroke(a, b, color, width=2):
        pen.line([a, b], fill="#0d1518", width=width + 3)
        pen.line([a, b], fill=color, width=width)

    def label(p, text, color):
        pen.text(p, text, font=small, fill=color, stroke_width=3, stroke_fill="#10181a")

    desc(30, "Owens · " + CAM[name][4], "Owens · " + name, "#ffffff", big)
    desc(
        95,
        "轮廓交并比  %.2f%%" % (stats["iou"] * 100),
        "IoU  %.2f%%" % (stats["iou"] * 100),
    )
    desc(
        136,
        "轮廓双向距离 P95  {:.1f} px".format(stats["p95_px"]),
        "Boundary P95  {:.1f} px".format(stats["p95_px"]),
    )
    desc(194, "蓝色　四视图轮廓 / 缺失区域", "Blue: reference / missing", "#5acdff")
    desc(233, "橙色　网格轮廓 / 多出区域", "Orange: mesh / extra", "#f89f55")
    desc(272, "白十字　原标定轴心", "White cross: original fit", "#ffffff")
    desc(311, "绿圈　候选轴心或轴盖", "Green: candidate pivot / rim", "#62ffab")
    desc(
        350, "黄线　局部切面，避开绿色轴盖", "Yellow: section, preserve caps", "#ffdf60"
    )
    desc(416, "候选修正量 · 全高的千分数", "Pivot shifts / height ×1000", "#ffffff")

    def table_row(y, name, values):
        pen.text((1280, y), name, font=small, fill="#dce4e4")
        for x, value in zip((1476, 1564, 1652), values):
            pen.text((x, y), value, anchor="ra", font=small, fill="#dce4e4")

    table_row(458, "轴心" if use_cn else "Joint", "XYZ")
    labels = []
    row = 0
    for side, sign, view in SIDES:
        for kind in ("Pod", "Hip", "Knee", "Ankle"):
            key = kind + "." + side
            shift = (joints[key] - rest[key]) * 1000
            table_row(494 + row * 38, key, [f"{v:+.1f}" for v in shift])
            row += 1
        if name in ("left", "right") and view != name:
            continue
        for a, b in (("Hip", "Knee"), ("Knee", "Ankle")):
            stroke(pix(joints[a + "." + side]), pix(joints[b + "." + side]), "#99d3b0")
        for key, p in joints.items():
            if not key.endswith("." + side):
                continue
            x, y = pix(p)
            u, w = pix(rest[key])
            r = rings.get(key)
            col = "#62ffab" if not r or r["used"] else "#ef98ce"
            if r and r["used"] and name == view:
                pen.circle((x, y), r["radius_px"], outline=col, width=2)
                if r.get("cover_px", 0) > r["radius_px"] + 4:
                    pen.circle((x, y), r["cover_px"], outline=col, width=1)
            stroke((u - 11, w), (u + 11, w), "white")
            stroke((u, w - 11), (u, w + 11), "white")
            stroke((u, w), (x, y), col)
            pen.circle((x, y), 8, outline=col, width=3)
            if not key.startswith(("Toe", "Heel")) or name == view:
                labels.append(((x + 13, y - 51), key, col))
    for key, plane in planes.items():
        best = plane["selected"]
        if best is None or (
            name in ("left", "right") and key.endswith(".R" if name == "left" else ".L")
        ):
            continue
        i, sign, d, _, _ = CAM[name]
        normal = plane["normal"]
        if abs(normal[d]) > 0.98:
            continue
        x, y = pix(best["fit_point"])
        axis = np.array([normal[1], sign * normal[i]])
        delta = (
            axis
            * min(0.082, np.linalg.norm(best["max"] - best["min"]) * 0.42)
            * cam["pixels"]
        )
        base = np.array([x, y])
        if "protect_cover" in plane and name in ("left", "right"):
            radius = plane["protect_cover"]["radius_fit"] * cam["pixels"] + 4
            extent = np.linalg.norm(delta)
            if extent > radius:
                for direction in (-1, 1):
                    stroke(
                        tuple(base + direction * delta * radius / extent),
                        tuple(base + direction * delta),
                        "#ffdf60",
                        3,
                    )
        else:
            stroke(tuple(base - delta), tuple(base + delta), "#ffdf60", 3)
    for pos, key, col in labels:
        label(pos, key, col)
    desc(838, "粉圈表示未识别到可靠圆环。", "Pink: unreliable circular fit")
    desc(879, "切面只在局部窗口内有效。", "Planes apply in local windows only.")
    desc(920, "身体前方 +Z，驾驶员左侧 +X。", "Forward +Z, pilot left +X.")
    desc(982, "深度、局部切片及轴心详见", "See depth, sections and pivots in")
    desc(1022, name + ".npy  /  slices.csv", name + ".npy  /  slices.csv", "#9fd3ca")
    desc(1062, "alignment.json", "alignment.json", "#9fd3ca")
    desc(
        1147,
        "候选值需对照机械接缝复核。",
        "Review mechanical seams before use.",
        "#ffdf60",
        small,
    )
    image.save(OUT / (name + ".png"))
    return stats


def run(path, yaw=None):
    trajectory = json.loads(FIT.read_text(encoding="utf-8"))
    views = trajectory["views"]
    rest = {k: np.asarray(p, float) for k, p in trajectory["rest"].items()}
    masks = {name: reference(name) for name in CAM}
    raw, f, sha = read_model(path)
    matrix, candidates = register(raw, f, masks, views, yaw)
    inv = np.linalg.inv(matrix)
    v = raw @ matrix[:3, :3].T + matrix[:3, 3]
    order = sorted(candidates, key=lambda c: c["score"], reverse=True)
    print(
        "Yaw {:g}°, coarse IoU {:.3f}".format(order[0]["yaw"], order[0]["score"]),
        flush=True,
    )
    depths = {n: raster(project(v, n, views[n]), f, masks[n].shape) for n in CAM}
    joints, rings = locate(v, depths, views, rest)
    supports = foot_support(v, joints)
    OUT.mkdir(exist_ok=True, parents=True)
    lips = waist_lip(depths, views, rest["Torso"][1])
    planes = cuts(v, f, joints, inv, lips, rings, views)
    stats = {}
    for name, depth in depths.items():
        np.save(OUT / (name + ".npy"), depth, allow_pickle=False)
        stats[name] = diagnostics(
            name, views[name], masks[name], depth, rest, joints, rings, planes
        )
        print(
            "{} IoU {:.3f} · P95 {:.1f} px".format(
                name, stats[name]["iou"], stats[name]["p95_px"]
            )
        )
    x_axis = inv[:3, 0] / np.linalg.norm(inv[:3, 0])
    calibration = {}
    with (OUT / "joints.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        groups = ("prior", "fit", "delta", "glb", "surface")
        writer.writerow(
            ["joint"] + [k + "_" + d for k in groups for d in "xyz"] + ["method"]
        )
        for k, p in joints.items():
            point = inv[:3, :3] @ p + inv[:3, 3]
            delta = p - rest[k]
            if k in rings:
                method = "radial_depth" if rings[k]["used"] else "prior_yz"
            elif k.startswith(("Toe", "Heel")):
                method = "sole_band"
            else:
                method = "pod_envelope" if not np.array_equal(rest[k], p) else "prior"
            surface = 1000 * SURFACE @ point
            calibration[k] = {
                "prior": rest[k],
                "fit": p,
                "delta": delta,
                "glb": point,
                "surface": surface,
                "method": method,
            }
            writer.writerow(
                [k, *np.round(np.r_[rest[k], p, delta, point, surface], 8), method]
            )
    warnings = []
    if len(order) > 1 and order[0]["score"] - order[1]["score"] < 0.02:
        warnings.append("朝向得分接近，须核对正背与足尖，必要时使用 --yaw 重跑")
    if not lips:
        warnings.append("腰部未检出正背共同接缝，候选平面只按截面长度确定")
    if len(supports) < 2:
        warnings.append("低位顶点不足以代表双脚接触面，请复核脚底")
    elif abs(supports["L"]["floor"] - supports["R"]["floor"]) > 0.002:
        warnings.append("双足低位带高差超过全高的千分之二，请先修正站姿")
    for name, st in stats.items():
        if st["touches_frame"] or st["iou"] < 0.80:
            warnings.append(name + " 轮廓接近画幅边缘或交并比较低，请核对")
    for key, ring in rings.items():
        if not ring["used"]:
            warnings.append(key + " 侧向圆盖证据不足，保留原 y、z")
    for key, plane in planes.items():
        selected = plane["selected"]
        if "protect_cover" in plane:
            warnings.append(key + " 候选截面投影与轴盖重叠，保留整片外盖后再切内层")
        if selected is None or selected["window_edge"]:
            warnings.append(key + " 截面缺失或可能被局部窗口截断")
        elif abs(selected["offset"]) > 0.98 * plane["search_radius"]:
            warnings.append(key + " 切片接近搜索边界，请复核接缝")
    report = {
        "status": "离线几何测量。轴心、切面为候选值，请对照舱体、轴盖和接缝复核。",
        "source": {
            "name": path.name,
            "sha256": sha,
            "triangles": len(f),
            "vertices": len(raw),
        },
        "inputs_sha256": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in [FIT, *(SOURCE / (k + ".png") for k in CAM)]
        },
        "fit_coordinates": "+Y up, +Z forward, +X pilot left. Unit = calibrated standing height.",
        "matrix_convention": "Column vectors. GLB is the source scene frame after node transforms.",
        "surface": "Blender-oriented (x,-z,y) × 1000, tools/hi3d/surface.py with identity nodes.",
        "glb_to_fit": matrix,
        "fit_to_glb": inv,
        "glb_leg_hinge_direction": x_axis,
        "fit_bounds": [v.min(0), v.max(0)],
        "registration_by_score": order,
        "views": views,
        "depth": "float32 [screen y, x], NaN background. Front +Z, back -Z, left +X, right -X.",
        "reference_mask": "RGB mean < 228, bottom 99 rows < 195. Two closing passes, largest component.",
        "silhouette": stats,
        "pivots": calibration,
        "side_depth_rings": rings,
        "foot_support": supports,
        "waist_lips": lips,
        "cuts": planes,
        "warnings": warnings,
    }
    out = OUT / "alignment.json"
    out.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            default=lambda x: x.tolist(),
            indent=2,
            allow_nan=False,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"{len(warnings)} review notes · {out}")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "model", type=Path, nargs="?", default=SOURCE / "Owens-Hi3D.glb"
    )
    parser.add_argument(
        "--yaw", type=float, help="绕 +Y 轴旋转度数。默认比较 0、90、180、270 度。"
    )
    args = parser.parse_args()
    if not args.model.is_file():
        parser.error(f"未找到模型 {args.model}")
    if args.yaw is not None and not np.isfinite(args.yaw):
        parser.error("角度必须为有限值")
    run(args.model, args.yaw)
