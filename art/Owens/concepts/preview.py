"""Build a single offline review and a small HTTP directory for Owens."""

import base64
import re
from pathlib import Path
from shutil import copyfile

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parents[2] / "tmp/owens-review"
RESEARCH = ROOT.parent / "Research"
OUT.mkdir(exist_ok=True, parents=True)
page = (ROOT / "Review.html").read_text(encoding="utf-8")
online = page.replace("../Research/", "")
offline = page
for path in (
    ROOT / "Owens.png",
    RESEARCH / "Prima-p16.jpg",
    RESEARCH / "Manual-p5.png",
    *(ROOT / src for src in re.findall(r'data-frame="([^"]+)"', page)),
):
    copyfile(path, OUT / path.name)
    mime = "jpeg" if path.suffix == ".jpg" else "png"
    uri = (
        "data:image/" + mime + ";base64," + base64.b64encode(path.read_bytes()).decode()
    )
    src = path.name if path.parent == ROOT else "../Research/" + path.name
    if path.name.startswith("IA-"):
        offline = offline.replace(
            f'data-frame="{src}"', f'data-filename="{path.name}" data-frame="{uri}"'
        )
        continue
    for pattern in ('src="' + src + '"', 'href="' + src + '"', "'" + src + "'"):
        if pattern.startswith("'") and path.name != "Manual-p5.png":
            continue
        offline = offline.replace(pattern, pattern.replace(src, uri), 1)
(OUT / "index.html").write_text(online, encoding="utf-8")
(OUT.parent / "Owens-Review.html").write_text(offline, encoding="utf-8")
