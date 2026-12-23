"""构建 Owens 关节预研网页和可断网查看的单文件版。"""

import json
from base64 import b64encode
from pathlib import Path
from shutil import copyfile
from struct import unpack

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCE = ROOT / "art/Owens"
OUTPUT = ROOT / "tmp/owens-fit"
OFFLINE = OUTPUT.parent / "Owens-Fit.html"
VIEWS = ("front", "back", "left", "right")
JOINTS = ("Hip", "Knee", "Ankle", "Toe", "Heel", "PinA", "PinB", "Pod")


def build():
    trajectory = json.loads(
        (SOURCE / "Fit/trajectory.json").read_text(encoding="utf-8")
    )
    if not trajectory["clips"] or trajectory["fps"] <= 0:
        raise ValueError("动作或帧率无效")
    keys = ["Torso", "Pelvis", "Roof"] + [f"{j}.{s}" for s in "LR" for j in JOINTS]
    for clip in [
        {"name": "标定", "frames": [trajectory["rest"]]},
        *trajectory["clips"],
    ]:
        if not clip["frames"]:
            raise ValueError(f"{clip['name']} 缺少动画帧")
        for index, frame in enumerate(clip["frames"]):
            for key in keys:
                if len(frame.get(key, [])) != 3:
                    raise ValueError(
                        f"{clip['name']} 第 {index + 1} 帧缺少三维坐标 {key}"
                    )
    payload = json.dumps(
        trajectory, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    )
    template = (HERE / "view.html").read_text(encoding="utf-8")
    web = template.replace("{{trajectory}}", payload.replace("<", r"\u003c"))
    embedded = web
    web = web.replace(
        "<!-- 在线导航 -->",
        '<p><a href="../views/">四张原图</a>　<a href="../#footage">实机对照</a>　<a href="../../progress.html">制作进度</a></p>',
    )
    OUTPUT.mkdir(exist_ok=True, parents=True)
    for name in VIEWS:
        cam = trajectory["views"][name]
        if cam["pixels"] <= 0 or not all(
            0 <= cam[k] < 1254 for k in ("center", "ground")
        ):
            raise ValueError(f"{name} 投影参数无效")
        src = SOURCE / "Hi3D" / f"{name}.png"
        raw = src.read_bytes()
        if raw[:8] != b"\x89PNG\r\n\x1a\n" or unpack(">II", raw[16:24]) != (1254, 1254):
            raise ValueError(f"{src.name} 与 1254 像素标定不符")
        copyfile(src, OUTPUT / src.name)
        uri = "data:image/png;base64," + b64encode(raw).decode("ascii")
        embedded = embedded.replace(f'data-src="{src.name}"', f'data-src="{uri}"')
    (OUTPUT / "index.html").write_text(web, encoding="utf-8")
    OFFLINE.write_text(embedded, encoding="utf-8")
    print(OUTPUT / "index.html", OFFLINE, sep="\n")


if __name__ == "__main__":
    build()
