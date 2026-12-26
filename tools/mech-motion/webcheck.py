"""Run the motion inspector against a real GLB, in the preview and the offline file."""

import hashlib
import json
import os
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

name, url = sys.argv[1:3]
art = Path(__file__).resolve().parents[2] / "art" / name / "Motion"
lib = json.loads((art / "motion.json").read_text())
mistakes = []
shots = os.getenv("CAPTURE")


def run(browser, offline):
    page = browser.new_page(viewport={"width": 1100, "height": 750})
    page.set_default_timeout(110000)
    page.on("pageerror", lambda err: mistakes.append(str(err)))
    page.on(
        "console",
        lambda m: mistakes.append(m.text[:240]) if m.type == "error" else None,
    )
    if offline:
        local = "http://localhost/Inspect.html"

        def serve(route):
            if route.request.url == local and route.request.is_navigation_request():
                route.fulfill(
                    path=art / "Inspect.html", content_type="text/html; charset=utf-8"
                )
            else:
                mistakes.append(route.request.url[:120])
                route.abort()

        page.route("**/*", serve)
        page.goto(local)
        page.context.set_offline(True)
    else:
        page.goto(url)

    def shot(s):
        if shots and not offline:
            page.screenshot(path=shots + "/motion-" + s + ".png")

    page.wait_for_selector("#poster", state="hidden")
    page.wait_for_selector("#status", state="hidden")
    print("3D loaded", offline, flush=True)
    page.click("#play")
    shot("main")
    assert page.locator("[data-clip]").count() == len(lib["clips"])
    lengths = {c["name"]: c["frames"] for c in lib["clips"]}
    frames = sum(lengths[name] for name in lib["playlist"])
    seconds = frames / lib["fps"]
    # The player formats its clock in hundredths. Check unrounded duration
    # independently on the timeline, including non-integral hundredths at 30 fps.
    assert int(page.get_attribute("#timeline", "max")) == frames - 1
    assert page.inner_text("#duration") == f"{seconds:.2f}"
    assert page.inner_text("#total") == f"{seconds:.1f} 秒"
    for spec in lib["clips"]:
        page.click('[data-clip="' + spec["name"] + '"]')
        assert int(page.get_attribute("#timeline", "max")) == spec["frames"] - 1
        assert page.inner_text("#current") == spec["label"]
    if any(clip["name"] == "Airborne" for clip in lib["clips"]):
        page.click('[data-clip="Airborne"]')
        page.click("#play")
        page.click('[data-view="back"]')
        page.locator("#timeline").evaluate(
            "el=>{el.value='14'; el.dispatchEvent(new Event('input'))}"
        )
        expect(page.locator("#timeline")).to_have_value("14")
        shot("jets")
        page.click('[data-view="home"]')
    page.click('[data-clip="Walk Forward"]')
    page.click("#play")
    page.locator("#timeline").evaluate(
        "el=>{el.value='19'; el.dispatchEvent(new Event('input'))}"
    )
    page.click("#next")
    expect(page.locator("#timeline")).to_have_value("20")
    page.click("#prev")
    expect(page.locator("#timeline")).to_have_value("19")
    page.click('[data-view="leg"]')
    assert page.is_visible("#stroke")
    shot("piston")
    if name in {"Uziel", "Belial"}:
        page.click('[data-view="ankle"]')
        assert page.is_visible("#stroke")
        for side in ("L", "R"):
            page.click(f'[data-side="{side}"]')
            values = set()
            for sample in (0, 7, 16, 24, 31, 38, 46, 54):
                page.locator("#timeline").evaluate(
                    "(el,n)=>{el.value=n; el.dispatchEvent(new Event('input'))}", sample
                )
                page.wait_for_function(
                    "n=>document.querySelector('#timeline').getAttribute('aria-valuetext')==='第 '+(n+1)+' 帧'",
                    arg=sample,
                )
                values.add(page.inner_text("#extension"))
            assert len(values) >= 3, values
            shot("ankle-" + side)
        page.click('[data-view="home"]')
        page.click('[data-clip="Recoil"]')
        page.locator("#timeline").evaluate(
            "el=>{el.value=21; el.dispatchEvent(new Event('input'))}"
        )
        expect(page.locator("#timeline")).to_have_attribute(
            "aria-valuetext", "第 22 帧"
        )
        shot("charge")
        page.click('[data-view="leg"]')
    page.click('[data-side="R"]')
    page.click("#bones")
    assert page.is_visible("#legend") and "%" in page.inner_text("#extension")
    shot("bones")
    for view in ["side", "back", "follow", "home"]:
        page.click('[data-view="' + view + '"]')
    with page.expect_download() as download:
        page.click("#save")
    path = art / (name + "-Motion-LOD0.glb")
    assert download.value.suggested_filename == path.name
    assert (
        hashlib.sha256(download.value.path().read_bytes()).digest()
        == hashlib.sha256(path.read_bytes()).digest()
    )
    if offline or "--silent" in sys.argv:
        assert not page.is_visible("#film")
    else:
        page.click("#film")
        movie = page.locator("#movie")
        movie.wait_for(state="visible")
        duration = movie.evaluate("""m=>new Promise((resolve,reject)=>{
          const timeout=setTimeout(()=>reject(Error('Movie playback timeout')),20000)
          function read(){
            if(m.error)reject(Error(m.error.message))
            if(m.readyState>=2 && m.currentTime>.1){
              clearTimeout(timeout)
              resolve(m.duration)
            }
          }
          m.addEventListener('error',read)
          m.addEventListener('timeupdate',read)
          read()
        })""")
        assert abs(duration - seconds) < 0.06
        page.click("#closeFilm")
    page.set_viewport_size({"width": 390, "height": 844})
    page.click("#show")
    page.click('[data-clip="Aim"]')
    assert page.inner_text("#current") == "转腰瞄准"
    page.click("#play")
    page.click("#bones")
    shot("mobile")
    assert page.evaluate("document.body.scrollWidth<=innerWidth")
    assert not mistakes, mistakes
    print("PASS all actions, frame controls, linkage, download, phone", flush=True)
    page.close()


with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium"),
        args=[
            "--use-angle=swiftshader",
            "--enable-unsafe-swiftshader",
            "--no-proxy-server",
        ],
    )
    if "--offline-only" not in sys.argv:
        run(b, False)
    if "--online-only" not in sys.argv:
        run(b, True)
    b.close()
