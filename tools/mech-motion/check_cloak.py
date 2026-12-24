"""Test visibility controls after playback has stopped, including the mobile drawer."""

import io
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import expect, sync_playwright


def inspect(browser, page_url):
    page = browser.new_page(viewport={"width": 960, "height": 720})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on(
        "console", lambda m: errors.append(m.text[:180]) if m.type == "error" else None
    )
    page.set_default_timeout(110000)
    if not page_url.startswith(("https://", "http://")):
        doc = Path(page_url).resolve()
        page_url = "http://localhost/Inspect.html"
        page.route(
            "**/*",
            lambda route: (
                route.fulfill(path=doc, content_type="text/html; charset=utf-8")
                if route.request.url == page_url
                else route.abort()
            ),
        )
    page.goto(page_url)
    page.wait_for_selector("#status", state="hidden")
    page.click('[data-clip="Idle"]')
    page.click("#play")
    # Test on the same frame, including a return to the ordinary opaque material.
    frame = page.input_value("#timeline")

    def state(key):
        b = page.locator('[data-heat="' + key + '"]')
        b.click()
        expect(b).to_have_attribute("aria-pressed", "true")
        page.evaluate(
            "() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r())))"
        )
        expect(page.locator("#timeline")).to_have_value(frame)
        png = page.locator("#view").screenshot()
        if os.environ.get("CAPTURE"):
            (Path(os.environ["CAPTURE"]) / f"cloak-{sample}{key}.png").write_bytes(png)
        return np.array(Image.open(io.BytesIO(png)).convert("RGB"), float)

    sample = ""
    ref = state("off")
    low, high, restored = [state(k) for k in ("cool", "hot", "off")]

    def delta(a):
        return np.abs(a - ref).mean()

    print(
        "mean RGB change",
        *[round(delta(a), 4) for a in (low, high, restored)],
        flush=True,
    )
    assert delta(low) > delta(high) > 1 and delta(restored) < 0.2
    # Compare against the opaque material on the *same* pose at each sample.
    # Visibility should peak on release and return to the low-heat state.
    page.click('[data-clip="Recoil"]')
    page.click("#play")
    differences = []
    for frame in ("0", "20", "53"):
        page.locator("#timeline").evaluate(
            "(el,t)=>{el.value=t; el.dispatchEvent(new Event('input'))}", frame
        )
        sample = f"recoil-{frame}-"
        ref = state("off")
        differences.append(delta(state("cool")))
    before, release, after = differences
    print("PPC low heat RGB change", *[round(v, 4) for v in differences], flush=True)
    assert 0 < release < 0.25 * min(before, after)
    page.set_viewport_size({"width": 390, "height": 844})
    page.click("#show")
    page.click('[data-heat="cool"]')
    expect(page.locator("#show")).to_have_attribute("aria-expanded", "false")
    page.click("#show")
    expect(page.locator('[data-heat="cool"]')).to_have_attribute("aria-pressed", "true")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not errors, errors
    page.close()


if __name__ == "__main__":
    page = sys.argv[1]
    url = page
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium"),
            args=[
                "--use-angle=swiftshader",
                "--enable-unsafe-swiftshader",
                "--no-proxy-server",
            ],
        )
        inspect(browser, url)
        browser.close()
