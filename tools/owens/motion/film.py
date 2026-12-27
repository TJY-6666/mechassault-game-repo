"""机械动作样片。镜头沿用同一测试场地，按双肩宽度调整特写。"""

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
    assert len(seq.names) == cfg.JOINT_COUNT
    seq.print_schedule()
    render.VERTEX = render.VERTEX.replace("bones[42]", f"bones[{len(seq.names)}]")
    if not cfg.JUMP:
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
    if cfg.JUMP:
        camera.MOVES[0] = (
            "Startup",
            (-39, 20, 2.9, 3.9, 10.9),
            (-18, 18, 4.1, 4.0, 10.5),
        )
        camera.MOVES[9] = (
            "Recoil",
            (-42, 14, 4.7, 5.08, 7.8),
            (-66, 15, 4.9, 5.1, 7.6),
        )
        camera.MOVES[10] = (
            "Jump Takeoff",
            (149, 23, 4.25, 2.9, 12.9),
            (114, 23, 4.6, 2.55, 12.2),
        )
    if cfg.MODEL == "Puma":
        camera.MOVES[8] = ("Aim", (-15, 14, 4.3, 5.1, 7.8), (-35, 16, 5.4, 5.6, 7.95))
        camera.MOVES[9] = (
            "Recoil",
            (-48, 12, 4.6, 5.1, 7.92),
            (-65, 15, 4.4, 5.1, 7.8),
        )
    if cfg.MODEL in {"Catapult", "Bowman"}:
        camera.MOVES[3] = (
            "Walk Forward",
            (58, 19.0, 3.25, 4.11, 11.25),
            (80, 21.5, 4.8, 4.07, 11.05),
        )
        camera.MOVES[8] = (
            "Aim",
            (-46, 18, 4.65, 4.21, 11.38),
            (-23, 16, 5.15, 4.31, 11.2),
        )
        camera.MOVES[9] = (
            "Recoil",
            (-18, 13, 6.32, 5.74, 7.31),
            (27, 14, 6.77, 5.8, 7.21),
        )
    if cfg.MODEL == "Uziel":
        # Frame both arm tips during the symmetrical charge.
        camera.MOVES[8] = ("Aim", (34, 12, 4.45, 5.2, 9.9), (8, 15, 5.0, 5.15, 9.8))
        camera.MOVES[9] = ("Recoil", (16, 10, 5.1, 5.4, 9.9), (-19, 10, 4.9, 5.5, 9.6))
    if cfg.MODEL == "Belial":
        camera.MOVES[8] = ("Aim", (-38, 14, 4.3, 5.15, 10.3), (-15, 13, 5.1, 5.1, 10.0))
        camera.MOVES[9] = ("Recoil", (-13, 13, 5.0, 5.25, 9.7), (27, 14, 4.9, 5.3, 9.8))
    if cfg.MODEL in {"Vulture", "Mad Dog", "Mad Cat", "Timber Wolf", "Atlas", "Prometheus", "Ragnarok", "Ymir"}:
        camera.MOVES[0] = (
            "Startup",
            (-40, 18, 3.85, 3.9, 11.8),
            (-25, 14, 4.5, 4.0, 11.1),
        )
        camera.MOVES[8] = (
            "Aim",
            (-46, 15, 4.6, 4.18, 10.81),
            (-17, 13, 5.4, 4.2, 10.72),
        )
        camera.MOVES[9] = (
            "Recoil",
            (-18, 12, 5.1, 4.18, 10.69),
            (29, 15, 5.0, 4.24, 10.68),
        )
    if cfg.MODEL in {"Thor", "Summoner"}:
        # Allow extra headroom above the drum, especially in profile.
        for i, height in (
            (3, 0.28),
            (4, 0.12),
            (5, 0.61),
            (6, 0.52),
            (10, 0.3),
            (11, 0.24),
        ):
            name, *ends = camera.MOVES[i]
            camera.MOVES[i] = (
                name,
                *((a, r, z, h + height, span + 0.22) for a, r, z, h, span in ends),
            )
        # Keep the left shoulder tube and both forearms in the recoil frame.
        camera.MOVES[0] = (
            "Startup",
            (38, 16, 3.5, 3.96, 11.3),
            (21, 17, 4.2, 4.08, 11.1),
        )
        camera.MOVES[8] = (
            "Aim",
            (42, 13, 4.85, 4.15, 11.42),
            (15, 12, 5.25, 4.14, 11.35),
        )
        camera.MOVES[9] = (
            "Recoil",
            (-23, 12, 5.82, 5.64, 8.1),
            (20, 13, 5.95, 5.68, 8.0),
        )
    cam = camera.Camera(seq)
    scratch = cfg.CACHE / "film"
    scratch.mkdir(exist_ok=True)
    wav = scratch / f"{cfg.MODEL}.wav"
    if not params.test:
        if cfg.JUMP:
            from retime import flight_audio

            flight_audio(seq.manifest, wav)
        elif cfg.MODEL in {"Vulture", "Mad Dog", "Mad Cat", "Timber Wolf", "Atlas", "Prometheus", "Ragnarok", "Ymir"}:
            from retime import ground_audio

            ground_audio(seq.manifest, wav)
        else:
            render.soundtrack(seq, cam, wav)
    effect = None
    if cfg.JUMP and any(n.startswith("Socket.Thruster") for n in seq.names):
        from exhaust import Exhaust

        effect = Exhaust(seq)
    studio = render.Studio(seq, cam, scratch, params.width, effect)
    if params.test:
        for i in params.test:
            studio.still(studio.draw(i), scratch / f"shot{i:04}.png")
    else:
        stills = {224: f"{cfg.MODEL}-Motion.png", 181: "Hydraulics.png"}
        if cfg.JUMP:
            air = seq.at("Airborne")
            stills[air.first + (air.last - air.first) * 3 // 4] = "Airborne.png"
        render.encode(
            studio,
            wav,
            cfg.OUT / f"{cfg.MODEL}-Motion.mp4",
            stills,
        )


if __name__ == "__main__":
    main()
