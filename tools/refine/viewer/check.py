"""Check a built preview in Chromium, including byte-for-byte downloads.

python tools/refine/viewer/check.py Ymir /workspace/uller-preview/ymir/refined
Pass an HTTP URL instead of a directory to check a running site.
Set CAPTURE to an existing directory to save screenshots.
"""

import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

name, location = sys.argv[1:3]
art = Path(__file__).resolve().parents[3] / "art" / name
motion = json.loads((art / ("Refined" if name == "KitFox" else "Motion") / "motion.json").read_text())
models = {
    "original": art / "Walk/KitFox-Walk.glb" if name == "KitFox" else art / "Motion" / f"{name}-Motion-LOD0.glb",
    "refined": art / "Refined" / f"{name}-Refined.glb",
}


def digest(path):
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def serve(route):
    url = urlparse(route.request.url)
    path = (site / (url.path.lstrip("/") or "index.html")).resolve()
    if url.hostname == "localhost" and path.is_relative_to(site) and path.is_file():
        route.fulfill(path=path)
    else:
        route.abort()


def shot(label):
    if target := os.getenv("CAPTURE"):
        page.screenshot(path=Path(target) / f"{name}-{label}.png", animations="disabled")


def check_variant(key):
    expect(page.locator(f'[data-asset="{key}"]')).to_have_attribute(
        "aria-pressed", "true", timeout=120000
    )
    expect(page.locator("#status")).to_be_hidden(timeout=120000)
    with page.expect_download() as result:
        page.click("#save")
    download = result.value
    assert download.suggested_filename == models[key].name
    assert digest(download.path()) == digest(models[key])
    print(key, page.text_content("#stats"), "download verified", flush=True)


with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=shutil.which("chromium"),
        args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"],
    )
    page = browser.new_page(
        viewport={"width": 1100, "height": 750}, reduced_motion="reduce"
    )
    page.set_default_timeout(120000)
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.on(
        "console",
        lambda msg: errors.append(msg.text[:512]) if msg.type == "error" else None,
    )
    if location.startswith(("http://", "https://")):
        page.goto(location)
    else:
        site = Path(location).resolve()
        page.route("**/*", serve)
        page.goto("http://localhost/")
    check_variant("refined")
    shot("home")
    assert page.locator("#clips option").count() == len(motion["clips"])
    # Wait for each actual draw instead of polling the DOM across the process
    # boundary. Adjacent actions with the same duration must still redraw.
    page.evaluate(
        """async clips=>{
          const select = document.getElementById('clips')
          const seek = document.getElementById('seek')
          const time = document.getElementById('time')
          for (const {name,frames} of clips) {
            const index = Math.floor(frames/2)
            await new Promise((resolve,reject)=>{
              const timer = setTimeout(()=>reject(Error('No draw for '+name)),30000)
              const observer = new MutationObserver(()=>{
                observer.disconnect()
                clearTimeout(timer)
                if (select.value!==name || time.textContent!==(index+1)+' / '+frames)
                  reject(Error('Incorrect frame for '+name+' at '+time.textContent))
                else resolve()
              })
              observer.observe(time,{childList:true})
              select.value = name
              select.dispatchEvent(new Event('change'))
              seek.value = index
              seek.dispatchEvent(new Event('input'))
            })
          }
        }""",
        motion["clips"],
    )
    print(len(motion["clips"]), "clips sampled", flush=True)
    names = {clip["name"] for clip in motion["clips"]}
    walk = next(s for s in ("Walk In Place", "Walk Forward", "KitFox_HeavyWalk") if s in names)
    page.select_option("#clips", walk)
    if page.locator("#play").get_attribute("aria-pressed") == "false":
        page.click("#play")
    page.wait_for_function("Number(document.querySelector('#seek').value)>2")
    page.click("#play")
    page.click('[data-view="leg"]')
    shot("walking")
    frame = page.input_value("#seek")
    page.keyboard.press("a")
    check_variant("original")
    assert frame == page.input_value("#seek")
    page.keyboard.press("b")
    expect(page.locator('[data-asset="refined"]')).to_have_attribute(
        "aria-pressed", "true"
    )
    assert frame == page.input_value("#seek")
    page.select_option("#clips", "Idle" if "Idle" in names else walk)
    page.click("#play")
    for view in page.locator("[data-view]").evaluate_all("buttons=>buttons.slice(1).map(b=>b.dataset.view)"):
        page.click(f'[data-view="{view}"]')
        expect(page.locator(f'[data-view="{view}"]')).to_have_attribute(
            "aria-pressed", "true"
        )
        shot(view)
    page.set_viewport_size({"width": 390, "height": 844})
    page.click("#reset")
    expect(page.locator('[data-view="home"]')).to_have_attribute("aria-pressed", "true")
    page.click("#spin")
    expect(page.locator("#spin")).to_have_attribute("aria-pressed", "true")
    page.click("#spin")
    shot("mobile")
    browser.close()
    assert not errors, errors
    print("A/B, playback, cameras, mobile and turntable passed")
