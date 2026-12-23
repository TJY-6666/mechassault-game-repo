"""Check that the top decals are gone and all six socket rims survive UV remapping."""

from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2] / "tmp"
COORDINATES = np.array(
    [[i / 10, j / 10, 1 - (i + j) / 10] for i in range(11) for j in range(11 - i)]
)


def sample(image, name):
    data = np.load(ROOT / "hackman-mechanical" / (name + ".npz"))
    points, faces, materials, uv = (data[k] for k in ("p", "f", "m", "u"))
    keep = materials == 0
    if name.startswith("Pod."):
        x, _, z = points.T
        keep &= ((z > 405) & (z < 408) & (abs(x) < 419))[faces].all(1)
    assert keep.any(), name
    samples = np.einsum("ij,kjl->kil", COORDINATES, uv[keep])
    x, y = (samples * 8192).astype(int).reshape(-1, 2).T
    r, g, b = image[y, x].astype(int).T
    yellow = (r > 125) & (g > 100) & (g - b > 53) & (r > b + 80)
    print(name, int(yellow.sum()), "of", len(yellow))
    return yellow


def main():
    image = np.asarray(Image.open(ROOT / "hackman-master/textures/BaseColor.jpg"))
    assert image.shape == (8192, 8192, 3)
    for side in (".L", ".R"):
        assert not sample(image, "Pod" + side).any()
        for key in ("RingHigh", "RingLow", "RingMiddle"):
            assert sample(image, key + side).mean() > 0.38


if __name__ == "__main__":
    main()
