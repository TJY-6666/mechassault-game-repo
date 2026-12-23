"""Hackman 静态母版拆件，所有尺寸以 Blender 坐标乘 1000 表示。"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from hi3d.shells import components, cut, save_shell
from hi3d.surface import surface
from pod_uv import clean_pod

BASE = ROOT / "art/Hackman"
CACHE = ROOT / "tmp/hackman-mechanical"
CACHE.mkdir(exist_ok=True, parents=True)
RAW = BASE / "Hi3D/Hackman-Hi3D.glb"
HASH = "084aed8a8e95b8a266770243db349f2ca2352058baf35934201438a8b641dc77"
pivots = {}


def save(key, s, parent, xyz):
    count = [len(c[1]) for c in components(s)]
    assert len(count) == 1, (key, count)
    save_shell(key, s, CACHE)
    pivots[key] = (parent, xyz)


def leg(s, side, sign):
    # 确定膝与踝的圆形轴盖下缘与上缘。切口避开轴盖正面。
    x0 = sign * 209

    def face(x, y):
        return -35.3 - 26.94 * np.exp(-(((y - 195.7) / 54.4) ** 2))

    shin, thigh = cut(s, 2, 0, distance=lambda x, y, z: z - face(x, y), curve=face)
    save("Thigh." + side, thigh, "Pelvis", (x0, 0.56, 74.42))

    def axle(x, y):
        return -397.2 + 27.2 * np.exp(-(((y + 76.2) / 46.0) ** 2))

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
    # The original central housing leaves a detached chip behind the old shaft.
    shin, remnant = components(shin)
    limit = np.abs(remnant[0] - [x0, 112, -121]).max(0)
    assert (limit < [11, 11, 18]).all() and len(remnant[1]) < 900
    print("替换液压杆", side, old[0].min(0), old[0].max(0), flush=True)
    save("Shin." + side, shin, "Thigh." + side, (x0, 195.73, -10.14))
    save("Foot." + side, foot, "Shin." + side, (x0, -76.4, -396.7))


def upper(pod, side, sign):
    shoulder, pod = cut(pod, 0, sign * 270.24)[::sign]
    save("Shoulder." + side, shoulder, "Chassis", (sign * 226.8, 13.56, 283.52))
    tip, core = cut(pod, 1, -60.19)

    clean_pod(side, *core)
    save("Pod." + side, core, "Shoulder." + side, (sign * 270.24, 13.56, 283.52))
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
            (float(position[0]), -60.19, float(position[2])),
        )


def main():
    mesh = surface(RAW, HASH)
    main, *extra = components(mesh)
    assert not extra and len(main[1]) == 1980834
    # 肩端轴套下有紧贴的髋部。切面在肩与腿的空隙内折转。
    for side, sign in [("L", 1), ("R", -1)]:

        def shoulder(x, y, z, sign=sign):
            return x - sign * np.interp(z, [144, 166, 173], [420, 270, 226.8])

        main, arm = cut(main, 0, 0, distance=shoulder)[::sign]
        upper(arm, side, sign)

    def waist(x, y):
        return 170.24 - 7.5 * np.clip((abs(x) - 115) / 30, 0, 1)

    bottom, top = cut(main, 2, 0, distance=lambda x, y, z: z - waist(x, y), curve=waist)
    chassis, roof = cut(top, 2, 402.74)
    save("Chassis", chassis, "Pelvis", (0, 0.56, 170.24))
    save("Roof", roof, "Chassis", (0, 4.51, 402.74))
    for side, sign in [("L", 1), ("R", -1)]:

        def hip(x, y, z, sign=sign):
            return x - sign * np.interp(z, [-58, 0, 160], [82, 146.07, 146.07])

        bottom, limb = cut(bottom, 0, 0, distance=hip)[::sign]
        leg(limb, side, sign)
    save("Pelvis", bottom, None, (0, 0.56, 74.42))
    pins = {
        side: {
            "upper": (sign * 209, 133, -32.5),
            "lower": (sign * 209, 55.4, -176.5),
            "radius": 13.8,
        }
        for side, sign in ((".L", 1), (".R", -1))
    }
    (CACHE / "pins.json").write_text(json.dumps(pins, indent=2) + "\n")
    (CACHE / "pivots.json").write_text(
        json.dumps(
            dict(Pelvis=pivots.pop("Pelvis"), Chassis=pivots.pop("Chassis"), **pivots),
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
