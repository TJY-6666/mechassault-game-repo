"""Prepare Hackman's display and ground data from its own final LOD0 soles."""

import json

import numpy as np
import profile_owens as cfg


def main():
    if cfg.MODEL != "Hackman":
        raise ValueError("Set OWENS_VARIANT=Hackman")
    # The two variants share the same 35-ton chassis and no jump jets.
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
        soles={"footX": x, "footZ": z.tolist()}
    )
    for clip in data["clips"]:
        if clip["name"] == "Recoil":
            clip["label"] = "单次后坐"
    cfg.OUT.mkdir(exist_ok=True)
    dest = cfg.OUT / "motion.json"
    dest.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    )
    print(dest, data["soles"], data["ground"])


if __name__ == "__main__":
    main()
