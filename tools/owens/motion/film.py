"""同底盘 35.8 秒地面机动样片。镜头沿用同一测试场地，按双肩宽度调整特写。"""

import argparse
import json
import sys

import profile_owens as cfg

sys.path.insert(1, str(cfg.ROOT / "tools/uller/motion/film"))
import camera
import render
from playback import Sequence


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--test", type=int, nargs="+")
    args.add_argument("--width", type=int, default=1440)
    params = args.parse_args()
    path = cfg.OUT / f"{cfg.MODEL}-Motion-LOD0.glb"
    seq = Sequence(path, json.loads((cfg.OUT / "motion.json").read_text()))
    assert len(seq.names) == 51 and len(seq.pose) == 1074
    seq.print_schedule()
    render.VERTEX = render.VERTEX.replace("bones[42]", f"bones[{len(seq.names)}]")
    camera.MOVES[:] = [m for m in camera.MOVES if m[0] != "Jump Takeoff"]
    camera.MOVES[0] = (
        "Startup",
        (-44, 19.5, 3.9, 3.85, 10.8),
        (-25, 18.8, 4.9, 3.97, 10.5),
    )
    camera.MOVES[1] = ("Idle", (-16, 15, 5.94, 5.66, 6.55), (10, 15.7, 6.4, 5.6, 6.8))
    camera.MOVES[2] = (
        "Accelerate",
        (74, 15.6, 1.6, 2.42, 6.8),
        (53, 16, 2.1, 2.56, 6.94),
    )
    camera.MOVES[8] = ("Aim", (-34, 16.7, 4.8, 5.32, 7.15), (-8, 16, 5.84, 5.4, 6.91))
    camera.MOVES[9] = (
        "Recoil",
        (-53, 14.5, 4.38, 5.14, 6.36),
        (-62, 15.9, 4.76, 5.15, 6.53),
    )
    if cfg.MODEL == "Hackman":
        seq.recoil_cues = [(cfg.GAUSS_FRAME, 0.0, 0.69, 0.76)]
        camera.MOVES[0] = (
            "Startup",
            (46, 17, 3.9, 3.85, 10.8),
            (28, 18, 4.9, 3.97, 10.5),
        )
        camera.MOVES[8] = ("Aim", (41, 14, 4.7, 5.3, 7.35), (14, 16, 5.4, 5.6, 6.9))
        camera.MOVES[9] = (
            "Recoil",
            (37, 11, 4.5, 5.1, 7.7),
            (50, 13, 4.85, 5.18, 7.15),
        )
    cam = camera.Camera(seq)
    scratch = cfg.CACHE / "film"
    scratch.mkdir(exist_ok=True)
    wav = scratch / f"{cfg.MODEL}.wav"
    if not params.test:
        render.soundtrack(seq, cam, wav)
    studio = render.Studio(seq, cam, scratch, params.width)
    if params.test:
        for i in params.test:
            studio.still(studio.draw(i), scratch / f"shot{i:04}.png")
    else:
        render.encode(
            studio,
            wav,
            cfg.OUT / f"{cfg.MODEL}-Motion.mp4",
            {224: f"{cfg.MODEL}-Motion.png", 181: "Hydraulics.png"},
        )


if __name__ == "__main__":
    main()
