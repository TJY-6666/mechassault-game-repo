"""Build a clip manifest and contact samples from this machine’s own LOD0 soles."""

import json

import numpy as np
import profile_owens as cfg


def main():
    if cfg.MODEL != "Hackman" and not cfg.PROFILE:
        raise ValueError("Set OWENS_VARIANT=Hackman")
    # Use the ground library as the base, then add this machine’s flight states.
    source = cfg.ROOT / "art/Owens/Motion/motion.json"
    data = json.loads(source.read_text())
    feet = [cfg.mesh["Foot" + s] for s in cfg.SIDES]
    low = [v[v[:, 1] <= v[:, 1].min() + 0.009] for v in feet]
    # Two shadow samples along each foot, inset to stay inside the heel and toes.
    x = [float((v[:, 0].min() + v[:, 0].max()) / 2) for v in low]
    z = np.mean([np.quantile(v[:, 2], [0.16, 0.84]) for v in low], axis=0)
    if x[0] <= 0 or x[1] >= 0 or z[1] <= z[0]:
        raise ValueError("Check axis orientation and left/right foot assignment")
    data.update(
        mech=cfg.MODEL,
        ground=cfg.GROUND,
        stride=cfg.DIST,
        soles={"footX": x, "footZ": z.tolist()},
    )
    if cfg.JUMP:
        if "thruster" in cfg.PROFILE:
            data["thruster"] = cfg.PROFILE["thruster"]
        if "sideVent" in cfg.PROFILE:
            data["sideVent"] = cfg.PROFILE["sideVent"]
        template = json.loads((cfg.ROOT / "art/Uller/Motion/motion.json").read_text())
        jumps = [c for c in template["clips"] if c["group"] == "跳跃"]
        assert [c["name"] for c in jumps] == [
            "Jump Takeoff",
            "Airborne",
            "Heavy Landing",
        ]
        for clip in jumps:
            clip["frames"] = cfg.JUMP["frames"][clip["name"]]
        data["playlist"] = template["playlist"]
        at = next(i for i, c in enumerate(data["clips"]) if c["name"] == "Hit Reaction")
        data["clips"][at:at] = jumps
    for clip in data["clips"]:
        if cfg.MODEL == "Hackman" and clip["name"] == "Recoil":
            clip["label"] = "单次后坐"
        if cfg.MODEL == "Uziel" and clip["name"] == "Recoil":
            clip["label"] = "双臂同步蓄力"
        if cfg.MODEL in {"Vulture", "Mad Dog", "Mad Cat", "Timber Wolf", "Atlas", "Prometheus"} and clip["name"] == "Recoil":
            clip["label"] = "双臂交替瞄准"
        if cfg.MODEL in {"Catapult", "Bowman"} and clip["name"] == "Recoil":
            clip["label"] = "双弹舱交替抬升"
        if cfg.MODEL in {"Thor", "Summoner", "Ragnarok", "Ymir"} and clip["name"] == "Recoil":
            clip["label"] = "肩筒与双臂联动"
        if cfg.MODEL == "Belial" and clip["name"] == "Recoil":
            clip["label"] = "双高斯后坐"
        if cfg.MODEL == "Puma" and clip["name"] == "Recoil":
            clip["label"] = "右臂蓄力"
    cfg.OUT.mkdir(exist_ok=True)
    dest = cfg.OUT / "motion.json"
    dest.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    )
    print(dest, data["soles"], data["ground"])


if __name__ == "__main__":
    main()
