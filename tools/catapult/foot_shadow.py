"""Compare silhouettes at three darkness thresholds under the feet."""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_fill_holes

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hi3d"))
from compare_views import mask, sample


def compare(ref, render):
    with Image.open(ref) as image:
        rgb = np.asarray(image.convert("RGB"))
    _, b = mask(ref, False)
    output, bb = mask(render, True)
    w = max(
        750,
        max(
            int(1000 * (x1 - x0 + 1) / (y1 - y0 + 1)) + 3 for x0, y0, x1, y1 in (b, bb)
        ),
    )
    model = sample(output, bb, 1000, w)
    check = {}
    pixels = rgb.min(axis=-1)
    foreground = pixels < np.percentile(rgb[:20], 5) - 14
    start = round(0.9 * len(pixels))
    for cutoff in (150, 175, 200):
        foreground[start:] = pixels[start:] < cutoff
        reference = sample(binary_fill_holes(foreground), b, 1000, w)
        check[cutoff] = float((reference & model).sum() / (reference | model).sum())
    return check


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Hi3D or Mechanical folder")
    base = parser.parse_args().directory
    result = {
        n: compare(base.parent / "Hi3D" / f"{n}.png", base / "renders" / f"{n}.png")
        for n in ("front", "back", "left", "right")
    }
    print(json.dumps(result, indent=2))
