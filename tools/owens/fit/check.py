"""检查关节标定页面，所有资源均从本地文件读取。"""

import json
import os

from playwright.sync_api import sync_playwright
from preview import OFFLINE, OUTPUT, SOURCE, VIEWS


def check(page, online, data):
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.on("requestfailed", lambda r: errors.append(r.url[:100]))
    if online:
        origin = "http://localhost/owens/fit/"
        assets = {"index.html", *(v + ".png" for v in VIEWS)}

        def serve(route):
            url = route.request.url
            name = url.removeprefix(origin)
            if url.startswith(origin) and name in assets:
                route.fulfill(path=OUTPUT / name)
            else:
                route.abort()

        page.route("**/*", serve)
        page.goto(origin + "index.html")
    else:
        page.context.set_offline(True)
        page.set_content(OFFLINE.read_text(encoding="utf-8"))

    for view in VIEWS:
        page.locator(f'[data-view="{view}"]').click()
        assert page.locator("#ref").evaluate(
            "async e=>{await e.decode();return e.naturalWidth===1254 && e.naturalHeight===1254}"
        )
        assert (
            page.locator("#plot").bounding_box() == page.locator("#ref").bounding_box()
        )
        assert page.locator('[data-contact="接地"]').count() == 2
        assert (
            page.locator("tbody tr:last-child td").all_text_contents() == ["5.76%"] * 2
        )
    for width in (320, 390, 820, 1024, 1440):
        page.set_viewport_size({"width": width, "height": 850})
        for mode in ("motion", "rest"):
            page.locator("#" + mode).tap()
            assert page.locator("#ref").is_visible() == (mode == "rest")
            assert page.locator("#player").is_visible() == (mode == "motion")
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                width
            )

    page.locator("#motion").click()
    page.wait_for_function("document.getElementById('scrub').value > 0", timeout=4000)
    page.locator("#play").click()
    assert page.inner_text("#play") == "播放"
    page.locator("#rate").select_option(".25")
    for i, clip in enumerate(data["clips"]):
        page.locator("#clips").select_option(index=i)
        count = len(clip["frames"])
        assert page.locator("#scrub").input_value() == "0"
        page.locator("#scrub").fill(str(count - 1))
        assert page.locator("#next").is_disabled()
        assert page.inner_text("#stamp") == f"{count} / {count} 帧"
        page.locator("#prev").click()
        assert page.locator("#scrub").input_value() == str(count - 2)
        page.locator("#next").click()
        assert page.locator("#scrub").input_value() == str(count - 1)
        page.evaluate("() => document.activeElement.blur()")
        page.keyboard.press("ArrowLeft")
        assert page.locator("#scrub").input_value() == str(count - 2)
        page.keyboard.press("3")
        assert (
            page.locator('[data-view="left"]').get_attribute("aria-pressed") == "true"
        )
        assert not page.locator("#ref").is_visible()
    page.locator("#rest").click()
    assert page.locator("#ref").is_visible()
    assert not errors, errors
    print("网页版" if online else "离线版", "四图、五种屏宽、触屏、播放及逐帧切换通过")


if __name__ == "__main__":
    data = json.loads((SOURCE / "Fit/trajectory.json").read_text(encoding="utf-8"))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium")
        )
        for web in (True, False):
            page = browser.new_page(has_touch=True, reduced_motion="no-preference")
            check(page, web, data)
            page.close()
        browser.close()
