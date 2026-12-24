"""Build a self-contained side-by-side comparison with the original Prima image."""

import sys
from base64 import b64encode
from html import escape
from pathlib import Path
from string import Template

from preview import ASSETS, OFFLINE, name, root

sys.path.insert(1, str(root / "tools/mech-plan"))
from build import load_data


def build():
    items, _ = load_data()
    record = next(i for i in items if i["name"] == name)
    template = Template(Path(__file__).with_suffix(".html").read_text())
    values = {k: escape(str(value)) for k, value in record.items()}
    values["concept"] = (
        "data:image/png;base64," + b64encode(ASSETS[-1].read_bytes()).decode()
    )
    dest = OFFLINE.parent / (name.lower().replace(" ", "-") + "-concept")
    dest.mkdir(parents=True, exist_ok=True)
    links = '<a href="../progress.html">全部进度</a><a class="primary" href="views/">四视图 →</a>'
    evidence = ASSETS[-1].parents[1] / "Research" / "index.html"
    if evidence.is_file():
        links = '<a href="reference/">实机对照</a>' + links
    (dest / "index.html").write_text(
        template.substitute(values, links=links).replace(
            values["concept"], "views/" + name + ".png"
        )
    )
    # Use one embedded PNG for both display and downloading.
    page = template.substitute(values, links="")
    page = page.replace(
        'href="' + values["concept"] + '" download', 'id="save" download'
    )
    page = page.replace(
        "<script>",
        """<script>
document.querySelector('#save').href = document.images[1].src""",
    )
    (OFFLINE.parent / (name + "-Concept.html")).write_text(page)


if __name__ == "__main__":
    build()
