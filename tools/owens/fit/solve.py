"""Owens 四视图关节拟合。世界轴与 glTF 相同，尺度为静止时全高。"""

import json
from math import atan2, cos, floor, pi, radians, sin, sqrt
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "art/Owens/Fit"
FPS = 30
# 取脚底为地面，侧面以髋中心为前后零点。只拟合轴心，不变形原始图像。
VIEWS = {
    "front": {"pixels": 1116, "center": 627, "ground": 1183},
    "back": {"pixels": 1117, "center": 627, "ground": 1183},
    "left": {"pixels": 1139, "center": 613, "ground": 1189},
    "right": {"pixels": 1137, "center": 642, "ground": 1189},
}
SIDES = ("L", "R")
# 每段为一个完整周期。侧移时双舱朝前，髋、踝承担外摆。
CLIPS = [
    ("前进", 54, 0, 0.395),
    ("后退", 60, 0, -0.29),
    ("向左横移", 60, 0.28, 0),
    ("向右横移", 60, -0.28, 0),
]
SUPPORT = 0.60
HYDRAULICS = {"Cylinder": 0.179, "Piston": 0.149}


def rx(r):
    c, s = cos(r), sin(r)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def ry(r):
    c, s = cos(r), sin(r)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rz(r):
    c, s = cos(r), sin(r)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def unit(v):
    n = np.linalg.norm(v)
    if n < 1e-9:
        raise ValueError("销轴重合")
    return v / n


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t**3 * (10 + t * (-15 + 6 * t))


def joint_positions():
    # 正背投影负责横向间距。侧面圆轴盖比前后护甲下端更清楚，采用其高度。
    def lateral(u, v):
        return ((u - 627) / 1116 + (627 - v) / 1117) / 2

    def profile(x, y, l, r):
        return np.array(
            [x, (1189 - y) / 1138, ((613 - l) / 1139 + (r - 642) / 1137) * 0.5]
        )

    x = lateral(861, 393)
    h = profile(x, 540, 613, 642)
    k = profile(x, 630, 846, 408)
    a = profile(x, 1085, 518, 741)
    pod = profile(lateral(1041, 213), 285, 662, 593)
    rest = {
        "Pelvis": np.array([0, h[1], 0]),
        "Torso": profile(0, 432, 613, 642),
        "Roof": profile(0, 52, 641, 614),
    }
    for side, sign in zip(SIDES, (1, -1)):
        anchors = {
            "Hip": h,
            "Knee": k,
            "Ankle": a,
            "Toe": profile(x, 1189, 338, 920),
            "Heel": profile(x, 1189, 665, 591),
            "Pod": pod,
            # 膝前活塞上销在大腿，下销在胫甲。相对杆长需用实际重建件复测。
            "PinA": k + 0.28 * (h - k) + [0, -0.048, 0],
            "PinB": k + 0.62 * (a - k) + [0, 0.006, 0.040],
        }
        for key, v in anchors.items():
            rest[key + "." + side] = v * [sign, 1, 1]
    return rest


REST = joint_positions()


def foot(side, t, travel):
    """接地期绕固定的跟或趾滚动。摆动期用两端速度为零的插值。"""
    key = "." + side
    offset = 0.5 if side == "R" else 0.0
    step = floor(t + offset)
    u = t + offset - step
    base = travel * (step - offset + SUPPORT / 2)
    toe, heel, ankle = [REST[p + key] for p in ("Toe", "Heel", "Ankle")]
    lead, trail = (heel, toe) if travel[2] >= 0 else (toe, heel)
    pitch = np.sign(travel[2]) * radians(6.0)
    begin, end = -0.65 * pitch, pitch

    def roll(pivot, angle):
        return pivot + rx(angle) @ (ankle - pivot)

    if u <= SUPPORT:
        if u < 0.09:
            angle = begin * (1 - smooth(u / 0.09))
            a = roll(lead, angle)
        else:
            angle = end * smooth((u - 0.48) / 0.12)
            a = roll(trail, angle)
    else:
        w = (u - SUPPORT) / (1 - SUPPORT)
        f = smooth(w)
        angle = end * (1 - f) + begin * f
        a = (1 - f) * roll(trail, end) + f * (roll(lead, begin) + travel)
        a[1] += 0.038 * sin(pi * w) ** 2
        a[0] += (0.009 if side == "L" else -0.009) * sin(pi * w) ** 2
    rotation = rx(angle)
    points = {
        label + key: a + base + rotation @ (v - ankle)
        for label, v in zip(("Ankle", "Toe", "Heel"), (ankle, toe, heel))
    }
    return points, rotation


def leg(hip, ankle, side):
    """机械两杆闭式解。先确定外摆平面，膝保留后折解。"""
    H, K, A = [REST[p + "." + side] for p in ("Hip", "Knee", "Ankle")]
    delta = ankle - hip
    distance = np.linalg.norm(delta)
    upper, lower = np.linalg.norm(K - H), np.linalg.norm(A - K)
    if not abs(upper - lower) < distance < upper + lower:
        raise ValueError(f"{side} 腿超行程 {distance}")
    outward = rz(atan2(delta[0], -delta[1]))
    axis = unit(delta)
    rear = unit(np.cross(outward[:, 0], axis))
    along = (upper**2 - lower**2 + distance**2) / (2 * distance)
    knee = hip + along * axis + sqrt(upper**2 - along**2) * rear

    def rotate(old, new):
        v = outward.T @ new
        return outward @ rx(atan2(-v[2], -v[1]) - atan2(-old[2], -old[1]))

    return knee, rotate(K - H, knee - hip), rotate(A - K, ankle - knee)


def pose(t, travel):
    step = 2 * pi * t
    sway = sin(step - 0.29)
    # 每次移重后稍下沉，摆腿时抬髋。上身抵消髋部偏航。
    base = (
        REST["Pelvis"]
        + travel * t
        + [0.050 * sway, -0.006 - 0.010 * cos(2 * step - 0.86), 0]
    )
    pelvis = ry(-0.108 * cos(step) * np.sign(travel[2])) @ rz(-0.022 * sway)
    torso = base + pelvis @ (REST["Torso"] - REST["Pelvis"])
    trunk = ry(0.018 * cos(step) * np.sign(travel[2])) @ rz(-0.011 * sway)
    p = {
        "Pelvis": base,
        "Torso": torso,
        "Roof": torso + trunk @ (REST["Roof"] - REST["Torso"]),
    }
    rotations = {"Pelvis": pelvis, "Torso": trunk, "Root": np.eye(3)}
    for side in SIDES:
        s = "." + side
        shoe, rotation = foot(side, t, travel)
        p.update(shoe)
        hip = p["Hip" + s] = base + pelvis @ (REST["Hip" + s] - REST["Pelvis"])
        knee, thigh, shin = leg(hip, p["Ankle" + s], side)
        p["Knee" + s] = knee
        p["PinA" + s] = knee + thigh @ (REST["PinA" + s] - REST["Knee" + s])
        p["PinB" + s] = knee + shin @ (REST["PinB" + s] - REST["Knee" + s])
        p["Pod" + s] = torso + trunk @ (REST["Pod" + s] - REST["Torso"])
        rotations.update(
            {
                "Hip" + s: thigh,
                "Knee" + s: shin,
                "Ankle" + s: rotation,
                "Pod" + s: trunk,
            }
        )
    return p, rotations


def validate(data, travel):
    n = len(data) - 1
    err, skid, floor_error, clearance = 0.0, 0.0, 0.0, 1.0
    stroke = []

    def span(p, u, v):
        return np.linalg.norm(p[u] - p[v])

    for i, p in enumerate(data):
        clearance = min(clearance, p["Ankle.L"][0] - p["Ankle.R"][0])
        for side in SIDES:
            s = "." + side
            assert p["Knee" + s][2] < min(p["Hip" + s][2], p["Ankle" + s][2])
            for u, v in [
                ("Hip", "Knee"),
                ("Hip", "PinA"),
                ("PinA", "Knee"),
                ("Knee", "Ankle"),
                ("Knee", "PinB"),
                ("Ankle", "PinB"),
                ("Toe", "Heel"),
                ("Heel", "Ankle"),
                ("Toe", "Ankle"),
            ]:
                err = max(err, abs(span(p, u + s, v + s) - span(REST, u + s, v + s)))
            phase = (i / n + (0.5 if side == "R" else 0)) % 1
            vals = [p[k + s][1] for k in ("Toe", "Heel")]
            low = min(vals)
            assert low > -1e-8
            if phase <= SUPPORT:
                floor_error = max(floor_error, abs(low))
            else:
                assert low > 0
            for pt in ("Toe" + s, "Heel" + s):
                if i and p[pt][1] < 1e-8 and data[i - 1][pt][1] < 1e-8:
                    skid = max(skid, np.linalg.norm(data[i - 1][pt] - p[pt]))
            stroke.append(span(p, "PinA" + s, "PinB" + s))
    seam = max(np.linalg.norm(data[-1][k] - data[0][k] - travel) for k in data[0])
    assert max(err, skid, floor_error, seam) < 1e-7 and clearance > 0.2
    assert (
        max(HYDRAULICS.values()) < min(stroke) <= max(stroke) < sum(HYDRAULICS.values())
    )
    return {
        "rigid": err,
        "skid": skid,
        "ground": floor_error,
        "loop": seam,
        "span_min": clearance,
        "stroke_min": min(stroke),
        "stroke_max": max(stroke),
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)

    def rounded(frame):
        return {k: p.round(7).tolist() for k, p in frame.items()}

    result = {
        "fps": FPS,
        "views": VIEWS,
        "hydraulics": HYDRAULICS,
        "rest": rounded(REST),
        "clips": [],
    }
    for name, n, dx, dz in CLIPS:
        travel = np.array([dx, 0.0, dz])
        # 每一帧额外抽验三个中间采样，验证接地与杆长。
        data = [pose(i / (4 * n), travel)[0] for i in range(4 * n + 1)]
        stats = validate(data, travel)
        print(name, len(data), stats)
        result["clips"].append(
            {"name": name, "frames": [rounded(p) for p in data[::4]], "metrics": stats}
        )
    (OUT / "trajectory.json").write_text(
        json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n"
    )


if __name__ == "__main__":
    main()
