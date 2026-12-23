"""将机甲四视图及前斜图打包为网站目录和单文件离线版。"""

import re
from argparse import ArgumentParser
from base64 import b64encode
from pathlib import Path
from shutil import copyfile
from zipfile import ZipFile

parser = ArgumentParser(description=__doc__)
parser.add_argument("name", help="art 下的机体目录")
name = parser.parse_args().name
if not re.fullmatch(r"[A-Za-z]+(?: [A-Za-z]+)*", name):
    parser.error("机体名格式不正确")
root = Path(__file__).resolve().parents[2]
SOURCE = root / "art" / name / "Hi3D"
OUT = root / "tmp" / (name.lower().replace(" ", "-") + "-views")
OFFLINE = OUT.parent / f"{name}-Views.html"
BUNDLE = OUT / f"{name}-Views.zip"
ASSETS = [SOURCE / f"{name}.png" for name in ("front", "back", "left", "right")]
ASSETS.append(SOURCE.parent / "concepts" / f"{name}.png")


def build():
    template = (SOURCE / "Review.html").read_text(encoding="utf-8")
    standalone = site = template
    for path in ASSETS:
        src = ("" if path.parent == SOURCE else "../concepts/") + path.name
        attribute = f'data-src="{src}"'
        if template.count(attribute) != 1:
            raise ValueError(f"审阅页没有唯一的图片入口 {src}")
        data = path.read_bytes()
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError(f"文件不是 PNG 格式 {path}")
        uri = "data:image/png;base64," + b64encode(data).decode("ascii")
        standalone = standalone.replace(attribute, f'data-src="{uri}"')
        site = site.replace(attribute, f'data-src="{path.name}"')
    OUT.mkdir(exist_ok=True, parents=True)
    for path in ASSETS:
        copyfile(path, OUT / path.name)
    with ZipFile(BUNDLE, "w") as archive:
        for path in ASSETS[:4]:
            archive.write(path, path.name)
    if (SOURCE.parent / "concepts" / "README.md").exists():
        site = site.replace(
            "<!-- 原书对照 -->",
            '<a href="../" id="original">攻略原图与前斜图对照 →</a>',
        )
    site = site.replace(
        "<!-- 在线下载四张原图 -->",
        f'<a id="bundle" href="{BUNDLE.name}" download>打包下载正、背、左、右四张原图 ↓</a>',
    )
    (OUT / "index.html").write_text(site, encoding="utf-8")
    OFFLINE.write_text(standalone, encoding="utf-8")
    print(OUT / "index.html", OFFLINE, BUNDLE, sep="\n")


if __name__ == "__main__":
    build()
