"""Owens 静态母版拆件，所有尺寸以 Blender 坐标乘 1000 表示。"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
from hi3d.shells import components, save_shell, split
from hi3d.surface import surface
from pod_uv import clean_pod

BASE = ROOT / "art/Owens"
CACHE = ROOT / "tmp/owens-mechanical"
CACHE.mkdir(exist_ok=True, parents=True)
RAW = BASE / "Hi3D/Owens-Hi3D.glb"
HASH = "013e5a1f52d24892d0bdfaecd0616ccf3914d400e94acdd2401204a1a7d22c7a"
pivots = {}


def cut(s, axis, value, *, distance=None, curve=None, **kwargs):
    # 选取最接近目标的位置，并避免在原有顶点上生成极短的边。
    d = s[0][:, axis] - value if distance is None else distance(*s[0].T)
    values = np.sort(np.r_[d[abs(d) < 0.095], -0.095, 0.095])
    k = np.argmax(np.diff(values))
    offset = float((values[k] + values[k + 1]) / 2)
    return split(
        s,
        axis,
        value + offset,
        distance=lambda *args: d - offset,
        curve=(lambda a, b: curve(a, b) + offset) if curve else None,
        **kwargs,
    )


def save(key, s, parent, xyz):
    count = [len(c[1]) for c in components(s)]
    assert len(count) == 1, (key, count)
    save_shell(key, s, CACHE)
    pivots[key] = (parent, xyz)


def leg(s, side, sign):
    # 确定膝与踝的圆形轴盖下缘与上缘。切口避开轴盖正面。
    x0 = sign * 210

    def face(x, y):
        return -34.37 - 27.5 * np.exp(-(((y - 198) / 56.5) ** 2))

    shin, thigh = cut(s, 2, 0, distance=lambda x, y, z: z - face(x, y), curve=face)
    save("Thigh." + side, thigh, "Pelvis", (x0, 3.91, 75.53))

    def axle(x, y):
        return -393.33 + 26.94 * np.exp(-(((y + 75.3) / 51.0) ** 2))

    foot, shin = cut(shin, 2, 0, distance=lambda x, y, z: z - axle(x, y), curve=axle)

    # 胫甲内的原模型活塞与小腿熔合。仅切除中央活塞，不裁两侧导轨。
    def tunnel(x, y, z):
        return y - (
            176.98
            + z * 0.54
            - np.clip((abs(x - x0) - 16) * 4, 0, 150)
            - np.clip((-z - 160) * 9, 0, 250)
        )

    old, shin = cut(shin, 1, 0, distance=tunnel)
    print("替换液压杆", side, old[0].min(0), old[0].max(0), flush=True)
    save("Shin." + side, shin, "Thigh." + side, (x0, 197.96, -8.57))
    save("Foot." + side, foot, "Shin." + side, (x0, -75.8, -392.74))


def upper(pod, side, sign):
    shoulder, pod = cut(pod, 0, sign * 273.62)[::sign]
    save("Shoulder." + side, shoulder, "Chassis", (sign * 232, 25.14, 283.67))
    tip, core = cut(pod, 1, -52.61)
    clean_pod(side, *core)
    save("Pod." + side, core, "Shoulder." + side, (sign * 273.62, 25.14, 283.67))
    tips = sorted(components(tip), key=lambda s: s[0][:, 2].mean())
    assert len(tips) == 5, len(tips)
    for name, part in zip(
        ("HexLow", "RingLow", "RingMiddle", "RingHigh", "HexHigh"), tips
    ):
        position = (part[0].min(0) + part[0].max(0)) / 2
        save(
            name + "." + side,
            part,
            "Pod." + side,
            (float(position[0]), -52.61, float(position[2])),
        )


def main():
    mesh = surface(RAW, HASH)
    main, *extra = components(mesh)
    assert sorted(len(s[1]) for s in extra) == [20, 24, 182]
    # 肩端轴套下有紧贴的髋部。切面在肩与腿的空隙内折转。
    for side, sign in [("L", 1), ("R", -1)]:

        def shoulder(x, y, z, sign=sign):
            return x - sign * np.interp(z, [144, 166, 173], [420, 270, 232.11])

        main, arm = cut(main, 0, 0, distance=shoulder)[::sign]
        upper(arm, side, sign)

    def waist(x, y):
        return 171.14 - 7.5 * np.clip((abs(x) - 115) / 30, 0, 1)

    bottom, top = cut(main, 2, 0, distance=lambda x, y, z: z - waist(x, y), curve=waist)
    chassis, roof = cut(top, 2, 399.17)
    save("Chassis", chassis, "Pelvis", (0, 3.9, 171.14))
    save("Roof", roof, "Chassis", (0, 1.3, 399.17))
    for side, sign in [("L", 1), ("R", -1)]:

        def hip(x, y, z, sign=sign):
            return x - sign * np.interp(z, [-58, 0, 160], [82, 147.13, 147.13])

        bottom, limb = cut(bottom, 0, 0, distance=hip)[::sign]
        leg(limb, side, sign)
    save("Pelvis", bottom, None, (0, 3.9, 75.53))
    (CACHE / "pivots.json").write_text(
        json.dumps(
            dict(Pelvis=pivots.pop("Pelvis"), Chassis=pivots.pop("Chassis"), **pivots),
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
