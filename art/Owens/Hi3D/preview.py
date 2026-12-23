"""将 Owens 四视图及已通过的前斜图打包为网站目录和单文件离线版。"""

from base64 import b64encode
from pathlib import Path
from shutil import copyfile
from zipfile import ZipFile

SOURCE = Path(__file__).resolve().parent
OUT = SOURCE.parents[2] / "tmp" / "owens-views"
OFFLINE = OUT.parent / "Owens-Views.html"
BUNDLE = OUT / "Owens-Views.zip"
ASSETS = [SOURCE / f"{name}.png" for name in ("front", "back", "left", "right")]
ASSETS.append(SOURCE.parent / "concepts" / "Owens.png")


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
    site = site.replace(
        "<!-- 在线下载四张原图 -->",
        '<a id="fit" href="../fit/">检查关节、液压与四段动作 →</a>'
        f'<a id="bundle" href="{BUNDLE.name}" download>打包下载正、背、左、右四张原图 ↓</a>',
    )
    (OUT / "index.html").write_text(site, encoding="utf-8")
    OFFLINE.write_text(standalone, encoding="utf-8")
    print(OUT / "index.html", OFFLINE, BUNDLE, sep="\n")


if __name__ == "__main__":
    build()
