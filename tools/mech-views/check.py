"""用 Chromium 在桌面及触屏尺寸检查网页和断网离线版。"""

import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from struct import unpack
from threading import Thread
from zipfile import ZipFile

from playwright.sync_api import sync_playwright
from preview import ASSETS, BUNDLE, OFFLINE, OUT


def verify(page, url):
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.on("requestfailed", lambda req: errors.append(req.url[:100]))
    if url:
        page.goto(url)
        with page.expect_download() as result:
            page.locator("#bundle").click()
        assert result.value.suggested_filename == BUNDLE.name
        with ZipFile(result.value.path()) as archive:
            assert archive.namelist() == [asset.name for asset in ASSETS[:4]]
            for asset in ASSETS[:4]:
                assert archive.read(asset.name) == asset.read_bytes()
    else:
        page.context.set_offline(True)
        page.set_content(OFFLINE.read_text(encoding="utf-8"))
        assert not page.locator("#bundle").count()
    assert page.locator("img").count() == 1
    assert page.locator("nav button").count() == 5
    assert page.locator("#download").get_attribute("download") == "front.png"
    for i, asset in enumerate(ASSETS):
        button = page.locator("nav button").nth(i)
        button.click()
        assert button.get_attribute("aria-pressed") == "true"
        assert page.locator("button[aria-pressed=true]").count() == 1
        with asset.open("rb") as source:
            header = source.read(24)
        assert header[:8] == b"\x89PNG\r\n\x1a\n" and header[12:16] == b"IHDR"
        size = list(unpack(">II", header[16:24]))
        assert min(size) > 0
        assert page.locator("#view").evaluate(
            "async e=>{await e.decode();return [e.naturalWidth,e.naturalHeight]}"
        ) == size
        assert page.locator("#message").is_hidden()
        with page.expect_download() as result:
            page.locator("#download").click()
        assert result.value.suggested_filename == asset.name
        assert result.value.path().read_bytes() == asset.read_bytes()
    page.keyboard.press("ArrowRight")
    assert page.locator("#download").get_attribute("download") == "front.png"
    page.keyboard.press("ArrowLeft")
    assert page.locator("#download").get_attribute("download") == ASSETS[-1].name
    page.keyboard.press("3")
    assert page.locator("#download").get_attribute("download") == "left.png"
    page.locator("#in").click()
    assert page.locator("#zoom").text_content() == "150%"
    page.locator("#out").click()
    assert page.locator("#zoom").text_content() == "100%"
    frame = page.locator("figure")
    frame.click()
    assert page.locator("#zoom").text_content() == "250%"
    box = frame.bounding_box()
    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    before = page.locator("#view").bounding_box()["x"]
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x + 50, y, steps=3)
    page.mouse.up()
    assert abs(page.locator("#view").bounding_box()["x"] - before - 50) < 1
    page.keyboard.press("Escape")
    assert page.locator("#zoom").text_content() == "100%"
    for width in (1440, 820, 768, 390, 320):
        page.set_viewport_size({"width": width, "height": 850})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (
            width
        )
        assert frame.bounding_box()["width"] >= min(300, width * 0.9)
        page.locator("nav button").nth(3).tap()
        assert page.locator("#download").get_attribute("download") == "right.png"
        frame.tap()
        assert page.locator("#zoom").text_content() == "250%"
        page.locator("#reset").tap()
        assert page.locator("#zoom").text_content() == "100%"
    if url:
        for key in ("front", "back", "left", "right", "concept"):
            page.goto(url + "#" + key)
            page.wait_for_selector(f'[data-key="{key}"][aria-pressed="true"]')
    assert not errors, errors
    print(
        "网页" if url else "离线版",
        "通过，5 张 PNG 下载一致，5 种屏宽、键盘、拖放和触屏复检通过",
    )


if __name__ == "__main__":
    handler = partial(SimpleHTTPRequestHandler, directory=str(OUT))
    with (
        sync_playwright() as pw,
        ThreadingHTTPServer(("127.0.0.1", 0), handler) as server,
    ):
        browser = pw.chromium.launch(
            executable_path=os.environ.get("CHROMIUM", "/usr/bin/chromium")
        )
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            for url in (f"http://127.0.0.1:{server.server_port}/", None):
                page = browser.new_page(has_touch=True)
                verify(page, url)
                page.close()
        finally:
            browser.close()
            server.shutdown()
            thread.join()
