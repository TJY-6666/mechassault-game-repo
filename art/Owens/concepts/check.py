"""Check both versions of the review with local files and no external requests."""

import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "tmp/owens-review"


def check(page, offline, url):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    if offline:
        page.context.set_offline(True)
        page.set_content((OUT.parent / "Owens-Review.html").read_text(encoding="utf-8"))
    else:
        page.goto(url)
    assert page.locator("#draft").evaluate("e=>e.naturalWidth") == 1254

    def verify_download(selector, asset):
        with page.expect_download() as event:
            page.locator(selector).click()
        assert event.value.suggested_filename == asset
        assert event.value.path().read_bytes() == (OUT / asset).read_bytes()

    for i, (name, width) in enumerate([("Prima-p16.jpg", 202), ("Manual-p5.png", 470)]):
        page.locator(".choose button").nth(i).click()
        page.wait_for_function(
            'w=>document.querySelector("#source").naturalWidth===w', arg=width
        )
        for part in range(5):
            page.keyboard.press(str(part + 1))
            assert (
                page.locator("nav button").nth(part).get_attribute("aria-pressed")
                == "true"
            )
        verify_download("#refLink", name)
        page.keyboard.press("Escape")
        assert page.locator("nav button").first.get_attribute("aria-pressed") == "true"
    verify_download('a[download="Owens.png"]', "Owens.png")
    assert not page.locator("#stillImage").get_attribute("src")
    page.locator("#footage summary").click()
    page.wait_for_function("document.querySelector('#clock').textContent==='24:53.167'")
    times = page.locator("[data-frame]")
    assert times.count() == 9
    for button in times.all():
        button.click()
        stamp = button.text_content()
        minutes, seconds = stamp.split(":")
        frame = round((int(minutes) * 60 + float(seconds)) * 60)
        assert button.get_attribute("aria-pressed") == "true"
        assert page.locator("#clock").text_content() == stamp
        assert page.locator("#observation").text_content() == button.get_attribute("data-note")
        assert page.locator("#stillImage").evaluate(
            "async img=>{await img.decode();return img.naturalWidth===686 && img.naturalHeight===480}"
        )
        verify_download("#stillDownload", f"IA-{frame}.png")
    for scale in [1, 3]:
        page.locator("#toggleZoom").click()
        assert page.locator("#stillImage").evaluate(
            "img=>Math.round(img.clientWidth/img.parentElement.clientWidth)"
        ) == scale
    for width in [1140, 768, 390, 320]:
        page.set_viewport_size({"width": width, "height": 806})
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        for frame in page.locator(".frame img").all():
            assert frame.bounding_box()["width"] > 100
    assert not errors, errors
    print(
        "Owens PASS",
        "offline" if offline else "web",
        "2 books, 5 views, 9 gameplay frames, 12 downloads, 4 widths",
    )


if __name__ == "__main__":
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch(
            executable_path=os.environ.get("CHROMIUM", "/usr/bin/chromium")
        )
        handler = partial(SimpleHTTPRequestHandler, directory=str(OUT))
        with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                for offline in [False, True]:
                    check(
                        browser.new_page(),
                        offline,
                        f"http://127.0.0.1:{server.server_port}/",
                    )
            finally:
                server.shutdown()
                thread.join()
        browser.close()
