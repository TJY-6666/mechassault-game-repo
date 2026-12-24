"""Measure reference vs orthographic render coverage, without altering the input files."""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_fill_holes


def mask(path, render):
    with Image.open(path) as image:
        if render:
            if "A" not in image.getbands():
                raise ValueError(f"{path} requires a transparent background")
            result = np.asarray(image.getchannel("A")) > 127
        else:
            rgb = np.asarray(image.convert("RGB"))
            # The darker contour excludes soft ground shadows at the feet.
            # Off-white paint and highlights within the outline are still solid.
            result = rgb.mean(axis=-1) < 150
            bg = np.percentile(rgb[:20], 5)
            if bg < 205:
                raise ValueError(f"Reference needs a light background: {path}")
            silhouette = rgb.min(axis=-1) < (bg - 14)
    ys, xs = np.nonzero(result)
    if not xs.size or not np.any(~result):
        raise ValueError(f"Invalid silhouette in {path}")
    bounds = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
    return binary_fill_holes(result if render else silhouette), bounds


def sample(pixels, box, height, width):
    # Uniform scale and centering only. Do not force the same aspect ratio.
    x0, y0, x1, y1 = box
    step = (y1 - y0 + 1) / height
    x = (np.arange(width) + 0.5 - width / 2) * step + (x0 + x1 + 1) / 2
    y = (np.arange(height) + 0.5) * step + y0
    take = (x >= 0) & (x < pixels.shape[1])
    result = np.zeros((height, width), bool)
    result[:, take] = pixels[np.ix_(y.astype(int), x[take].astype(int))]
    return result


def compare(reference, output):
    ref, a = mask(reference, False)
    mesh, b = mask(output, True)
    aspect = [(x1 - x0 + 1) / (y1 - y0 + 1) for x0, y0, x1, y1 in (a, b)]
    h = 1000
    w = int(np.ceil(h * max(aspect))) + 2
    source = sample(ref, a, h, w)
    model = sample(mesh, b, h, w)
    return {
        "reference_bounds": a,
        "render_bounds": b,
        "reference_aspect": aspect[0],
        "render_aspect": aspect[1],
        "iou": float((source & model).sum() / (source | model).sum()),
        "missing_fraction": float((source & ~model).sum() / source.sum()),
        "excess_fraction": float((model & ~source).sum() / source.sum()),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument(
        "--renders",
        type=Path,
        help="Alternative set of four renders, e.g. after repair",
    )
    args = parser.parse_args()
    root = args.source
    renders = args.renders or root / "renders"
    results = {
        n: compare(root / (n + ".png"), renders / (n + ".png"))
        for n in ("front", "back", "left", "right")
    }
    print(json.dumps(results, indent=2, allow_nan=False))
