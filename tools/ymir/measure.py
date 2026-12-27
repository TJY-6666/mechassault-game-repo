"""Measure archived source views and Ymir and Ragnarok geometry in a common frame."""
import argparse
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_fill_holes

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/hi3d"))
from compare_views import sample

Y = ROOT / "art/Ymir"
R = ROOT / "art/Ragnarok"
FOLDERS = {"ymir": Y / "Hi3D", "ragnarok": R / "Hi3D",
           "assembly": R / "Mechanical/renders",
           "master": Y / "Hi3D/renders", "parts": Y / "Mechanical/renders"}
# Hand-read Ymir barrel centres, in image pixels. The front pair corresponds
# to the pilot's right arm. Vertical order is upper, lower.
CENTRES = {"front": [(196, 589), (196, 704)], "right": [(824, 573), (849, 678)],
           "left": [(277, 572), (251, 678)]}


def measure(view):
    masks, result = {}, {}
    for name, folder in FOLDERS.items():
        with Image.open(folder / (view + ".png")) as im:
            if name in ("assembly", "master", "parts"):
                fg = np.asarray(im.getchannel("A")) > 127
            else:
                rgb = np.asarray(im.convert("RGB"))
                fg = (rgb.min(axis=2) < 207) | (np.ptp(rgb, axis=2) > 20)
            ys, xs = np.nonzero(fg)
            box = tuple(map(int, (xs.min(), ys.min(), xs.max(), ys.max())))
            x0, y0, x1, y1 = box
            h = y1 - y0 + 1
            if x1 - x0 + 1 > h:
                raise ValueError("Normalised frame would crop the silhouette")
            masks[name] = sample(binary_fill_holes(fg), box, 1000, 1000)
            result[name] = {"size": im.size, "bounds": box}
            if name == "ymir" and view in CENTRES:
                result[name]["arm_centres_px"] = CENTRES[view]
                result[name]["arm_from_top_pct"] = [
                    round(100 * (y + .5 - y0) / h, 2) for x, y in CENTRES[view]]
            if name != "ymir":
                base = masks["ymir"]
                result[name]["iou_pct"] = round(100 * (base & masks[name]).sum()
                                                  / (base | masks[name]).sum(), 2)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", type=Path, help="Optional site root with existing view PNGs")
    args = parser.parse_args()
    data = {v: measure(v) for v in ("front", "back", "left", "right")}
    report = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)
    (Y / "Research/measurements.json").write_text(report + "\n")
    if args.site:
        dest = args.site / "ymir/compare"
        dest.mkdir(parents=True, exist_ok=True)
        for view in data:
            for key in ("ymir", "ragnarok"):
                rel = view + ".png"
                if (args.site / key / "views" / rel).read_bytes() != (FOLDERS[key] / rel).read_bytes():
                    raise ValueError(f"Stale website source for {key} {view}")
            for key in ("assembly", "master", "parts"):
                shutil.copyfile(FOLDERS[key] / (view + ".png"), dest / f"{key}-{view}.png")
        template = Path(__file__).with_name("compare.html").read_text()
        (dest / "index.html").write_text(template.replace("/*REPORT*/{}", report))


if __name__ == "__main__":
    main()
