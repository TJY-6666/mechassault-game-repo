"""Exercise a deployed LOD inspector and compare its downloaded GLBs with the assets."""

import hashlib
import json
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

name, url = sys.argv[1:]
art = Path(__file__).resolve().parents[2] / "art" / name
data = json.loads((art / "GameReady/stats.json").read_text())
errors = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(
        executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium"),
        args=[
            "--use-angle=swiftshader",
            "--enable-unsafe-swiftshader",
            "--no-proxy-server",
        ],
    )
    p = browser.new_page(viewport={"width": 1060, "height": 720})
    p.set_default_timeout(120000)
    p.on("pageerror", lambda exc: errors.append(str(exc)))
    p.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
    p.goto(url)

    def wait(key, hull=False, split=False):
        calls = data[key]["primitives"] + (
            data["Collision"]["primitives"] if hull else 0
        )
        p.wait_for_function(
            """([key,n,split,before])=>{
          const v = document.getElementById('view').dataset
          return document.getElementById('status').hidden && v.model===key && +v.calls===n && (!split || +v.before===before)
        }""",
            arg=[key, calls, split, data["Master"]["primitives"]],
            timeout=100000,
        )
        print(key, calls, hull, split, flush=True)

    for key in ["LOD0", "LOD1", "LOD2", "LOD3", "Master"]:
        if key != "LOD0":
            p.click(f'[data-key="{key}"]')
        wait(key)
        with p.expect_download() as saved:
            p.click("#save")
        kind = "Mechanical" if key == "Master" else key
        file = f"{name}-{kind}.glb"
        assert saved.value.suggested_filename == file
        path = (
            art / "Mechanical" if key == "Master" else art / "GameReady" / key
        ) / file
        assert (
            hashlib.sha256(saved.value.path().read_bytes()).digest()
            == hashlib.sha256(path.read_bytes()).digest()
        )
    p.click("#compare")
    wait("LOD3", split=True)
    if "CAPTURE" in os.environ:
        p.screenshot(path=os.environ["CAPTURE"] + "/lod-split.png")
    p.click("#hull")
    wait("LOD3", hull=True, split=True)
    p.click("#compare")
    wait("LOD3", hull=True)
    p.click("#wire")
    assert p.get_attribute("#wire", "aria-pressed") == "true"
    p.set_viewport_size({"width": 390, "height": 844})
    p.click("#reset")
    assert p.evaluate("document.body.scrollWidth <= innerWidth")
    assert not errors, errors
    browser.close()
    print("GLB 下载、碰撞体、联动分屏、手机布局通过")
