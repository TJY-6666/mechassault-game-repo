"""Cross-check individual asset deliveries against the guide queue, raw jobs and archives."""

import argparse
import hashlib
import json
import re
import zipfile
from pathlib import Path
from urllib.parse import unquote
from urllib.request import ProxyHandler, build_opener

from build import ROOT, load_data


def read(path):
    return json.loads(path.read_text())


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check_site(site, name, unit, previews):
    """A working HTML shell may still point at stale or missing binary chunks."""
    slug = name.lower().replace(" ", "-")
    host = site.rstrip("/") + "/" + slug + "/"
    opener = build_opener(ProxyHandler({}))
    mechanical = unit / "Mechanical" / f"{name}-Mechanical.glb"
    game = unit / "GameReady"
    media = unit / "Motion"
    routes = {
        "": (),
        "views/": (),
        "360/": (slug, [unit / "Hi3D" / f"{name}-Hi3D.glb"]),
        "mechanical/": ("assembly", [mechanical]),
        "lod/": (
            "lod",
            [
                mechanical,
                *(game / f"LOD{i}" / f"{name}-LOD{i}.glb" for i in range(4)),
                game / "Collision" / f"{name}-Collision.glb",
            ],
        ),
        "motion/": (
            "motion",
            [
                media / f"{name}-Motion-LOD0.glb",
                media / f"{name}-Motion.mp4",
            ],
        ),
    }
    for url in previews.values():
        assert url.startswith("/" + slug + "/"), url
        routes.setdefault(url.removeprefix("/" + slug + "/"), ())
    size = 4_000_000
    total = 0
    for route, assets in routes.items():
        page = host + route
        with opener.open(page, timeout=20) as resp:
            html = resp.read()
            assert resp.status == 200 and name.lower().encode() in html.lower(), page
        if not assets:
            continue
        stem, paths = assets
        for path in paths:
            prefix = f"{stem}-{digest(path)[:12]}-"
            assert prefix.encode() in html, (page, path.name, "stale manifest")
            with path.open("rb") as source:
                i = 0
                while chunk := source.read(size):
                    url = f"{page}{prefix}{i}.bin"
                    with opener.open(url, timeout=20) as response:
                        assert (
                            response.status == 200 and response.read(size + 1) == chunk
                        ), url
                    i += 1
                    total += 1
    print(name, len(routes), "routes,", total, "verified chunks", flush=True)


def check(item, site, archives):
    name = item["name"]
    unit = ROOT / "art" / name
    raw = unit / "Hi3D"
    game = unit / "GameReady"
    motion = unit / "Motion"
    assert item["spent"] + item["reserved"] == 45
    if item["reserved"]:
        pending = read(raw / "billing-review.json")
        assert not item["spent"] and pending["actual_points"] is None
        assert pending["sha256"] == digest(raw / f"{name}-Hi3D.glb")
    orig = read(raw / "inputs.json")
    assert set(orig["sha256"]) == {
        s + ".png" for s in ("front", "back", "left", "right")
    }
    for file, checksum in orig["sha256"].items():
        assert digest(raw / file) == checksum, (name, file)
    high = read(raw / "blender.json")
    for ext in ("blend", "glb"):
        assert digest(raw / f"{name}-Hi3D.{ext}") == high[ext + "_sha256"]
    for stage, stem in [
        ("Mechanical", "Mechanical"),
        ("GameReady", "LODs"),
        ("Motion", "Motion"),
    ]:
        assert (unit / stage / f"{name}-{stem}.blend").stat().st_size > 0
    assert (unit / "Mechanical" / f"{name}-Mechanical.glb").stat().st_size > 0
    assert (unit / "concepts" / f"{name}.png").stat().st_size > 0
    stats = read(game / "stats.json")
    checks = read(motion / "checks.json")
    assert len(checks) == 4
    for level in range(4):
        key = f"LOD{level}"
        assert (game / key / f"{name}-{key}.glb").stat().st_size == stats[key]["bytes"]
        assert len(stats[key]["yawIoU"]) == 8 and min(stats[key]["yawIoU"]) > 0.95
    collision = game / "Collision" / f"{name}-Collision.glb"
    assert collision.stat().st_size == stats["Collision"]["bytes"]
    lib = read(motion / "motion.json")
    assert lib["mech"] == name
    lengths = {k["name"]: k["frames"] for k in lib["clips"]}
    assert len(lengths) == len(lib["clips"]) and len(lengths) >= 16
    if "跳" in item["equip"]:
        assert {"Jump Takeoff", "Airborne", "Heavy Landing"} <= lengths.keys()
    assert all(q["frames"] == sum(v + 1 for v in lengths.values()) for q in checks)
    for doc in unit.rglob("*.md"):
        for link in re.findall(r"\]\(([^)#]+)", doc.read_text()):
            if "://" not in link:
                assert (doc.parent / unquote(link)).exists(), (doc, link)
    with zipfile.ZipFile(archives / f"{name}-Motion.zip") as bundle:
        listing = (motion / "SHA256SUMS").read_bytes()
        assert bundle.read("SHA256SUMS") == listing
        links = dict(
            line.split("  ", 1)[::-1] for line in listing.decode().splitlines()
        )
        assert {
            "Inspect.html",
            collision.name,
            f"{name}-Motion.mp4",
            f"{name}-Motion.blend",
            *(f"{name}-Motion-LOD{i}.glb" for i in range(4)),
        } <= links.keys()
        for file, checksum in links.items():
            path = collision if file == collision.name else motion / file
            assert digest(path) == checksum, (name, file)
            with bundle.open(file) as source:
                assert hashlib.file_digest(source, "sha256").hexdigest() == checksum, (
                    name,
                    file,
                )
    if site:
        check_site(site, name, unit, item["previews"])
    print(
        name, "PASS", len(lengths), "clips,", len(links), "archive hashes", flush=True
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", help="Preview root, e.g. http://127.0.0.1:3000/")
    parser.add_argument(
        "--count",
        type=int,
        choices=range(1, 19),
        help="Check this many units in production order",
    )
    parser.add_argument(
        "--archives",
        type=Path,
        default=ROOT / "tmp",
        help="Directory containing the delivered ZIP files",
    )
    args = parser.parse_args()
    items, _ = load_data()
    selected = (
        items[: args.count]
        if args.count
        else [i for i in items[:18] if i["status"] == "已交付"]
    )
    if not selected:
        parser.error("No completed units in queue")
    for machine in selected:
        check(machine, args.site, args.archives)
