"""复检机甲 360° 查看器。只允许本机临时服务器，单文件版仅允许首次导航。"""

import argparse
import base64
import hashlib
import os
import re
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--test-uller", action="store_true")
parser.add_argument("--mechanical", action="store_true")
parser.add_argument("--name", default="Owens")
options = parser.parse_args()
TEST = options.test_uller
NAME = "Uller" if TEST else options.name
if not re.fullmatch(r"[A-Za-z]+(?: [A-Za-z]+)*", NAME):
    parser.error("机体名格式不正确")
SLUG = NAME.lower().replace(" ", "-")
BASE = "/owens" if TEST else "/" + SLUG
SITE = ROOT / ("tmp/owens-static-test" if TEST else f"tmp/{SLUG}-static")
OFFLINE = ROOT / ("tmp/owens-static-test.html" if TEST else f"tmp/{NAME}-360.html")
MODEL = ROOT / "art" / NAME / "Hi3D"
ASSEMBLY = options.mechanical
if ASSEMBLY:
    assert not TEST
    SITE = ROOT / f"tmp/{SLUG}-assembly"
    OFFLINE = ROOT / f"tmp/{NAME}-Mechanical.html"
ROUTE = BASE + ("/mechanical" if ASSEMBLY else "/360")
VIEWS = ("front", "left", "right", "back")


def validate_assets():
    source = (
        MODEL.parent / f"Mechanical/{NAME}-Mechanical.glb"
        if ASSEMBLY
        else MODEL / f"{NAME}-Hi3D.glb"
    )
    glb = source.read_bytes()
    prefix = (
        f"{'assembly' if ASSEMBLY else SLUG}-{hashlib.sha256(glb).hexdigest()[:12]}-"
    )
    page = (SITE / "index.html").read_text()
    assert prefix in page
    if not TEST:
        assert " Uller " not in page and "uller-" not in page
    offset = 0
    idx = 0
    while offset < len(glb):
        data = (SITE / f"{prefix}{idx}.bin").read_bytes()
        assert data and glb[offset : offset + len(data)] == data
        idx += 1
        offset += len(data)
    embedded = OFFLINE.read_bytes()
    for k, view in enumerate(VIEWS, 1):
        original = (MODEL / (view + ".png")).read_bytes()
        assert (SITE / (view + ".png")).read_bytes() == original
        tag = f'<script id="ref{k}" type="image/png">data:image/png;base64,'.encode()
        i = embedded.index(tag) + len(tag)
        assert (
            base64.b64decode(embedded[i : embedded.index(b"</script>", i)]) == original
        )
    tag = b'<script id="asset" type="application/octet-stream">'
    i = embedded.index(tag) + len(tag)
    assert base64.b64decode(embedded[i : embedded.index(b"</script>", i)]) == glb
    print(NAME, "分段与离线版模型、四视图原件逐字节一致", flush=True)


def check(browser, offline, origin):
    page = browser.new_page(viewport={"width": 968, "height": 620}, has_touch=True)
    page.set_default_timeout(90000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("requestfailed", lambda r: errors.append(r.url[:100]))
    page.on(
        "console", lambda m: errors.append(m.text[:180]) if m.type == "error" else None
    )
    # 独立捕获本次 WebGL 实际绘制的三角面，避免仅凭加载提示消失判断。
    page.add_init_script("""
    window.meshDraws=0
    const proto=WebGL2RenderingContext.prototype
    for(const method of ['drawArrays','drawElements']){
      const draw=proto[method]
      proto[method]=function(mode,...args){
        if(mode===this.TRIANGLES && args[method==='drawArrays'?1:0]>10000) window.meshDraws++
        return draw.call(this,mode,...args)
      }
    }
    """)
    location = origin + ("single.html" if offline else "index.html")

    def serve(route):
        url = route.request.url
        if (
            url == location
            and route.request.is_navigation_request()
            or not offline
            and url.startswith(origin)
            and re.fullmatch(r"[a-z0-9-]+\.(bin|png)", url.removeprefix(origin))
        ):
            route.continue_()
        else:
            route.abort()

    page.route("**/*", serve)
    page.goto(location, wait_until="domcontentloaded")
    page.locator("#status[hidden]").wait_for(state="attached")
    assert page.evaluate("() => window.meshDraws > 0")
    assert page.title().startswith("Hi3D / " + NAME.upper())
    assert page.locator("canvas").count() == 1
    print(NAME, "离线版" if offline else "网页版", "已绘制模型", flush=True)
    if ASSEMBLY:
        for key, i in [("e", 1), ("p", 2), ("a", 0)]:
            page.keyboard.press(key)
            page.locator(f'[data-mode="{i}"][aria-pressed=true]').wait_for()
            if not offline and os.getenv("CAPTURE"):
                page.evaluate(
                    "()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))"
                )
                page.screenshot(
                    path=str(Path(os.environ["CAPTURE"]) / f"assembly-{i}.png"),
                    timeout=120000,
                )
    if offline:
        assert page.locator("aside a").count() == 0
        page.keyboard.press("r")
        page.locator("#reference").evaluate("e=>e.decode()")
        assert page.locator("#reference").is_visible()
    else:
        assert page.locator("aside a").evaluate_all(
            "a=>a.map(e=>new URL(e.href).pathname+e.hash)"
        ) == (
            [BASE + "/360/", BASE + "/views/", "/progress.html"]
            if ASSEMBLY
            else [
                BASE + "/views/",
                *(["/owens/fit/", "/owens/#footage"] if BASE == "/owens" else []),
                "/progress.html",
            ]
        )
        page.mouse.move(430, 320)
        page.mouse.down()
        page.mouse.move(537, 340, steps=2)
        page.mouse.up()
        assert not page.locator("nav [aria-pressed=true]").count()
        page.locator("#larger").click()
        page.locator("#scale", has_text="123%").wait_for()
        page.locator("#scale").click()
        page.locator("#scale", has_text="100%").wait_for()
        page.keyboard.press("c")
        assert page.locator("#clay[aria-pressed=true]").count()
        page.keyboard.press("r")
        for i, view in enumerate(VIEWS, 1):
            page.locator(f'[data-view="{i}"]').click()
            ref = page.locator("#reference")
            assert ref.evaluate("async e=>{await e.decode();return e.naturalWidth>0}")
            assert ref.get_attribute("src") == view + ".png"
            assert ref.evaluate("e=>getComputedStyle(e).transform") == "none"
        page.keyboard.press("c")
        for width in (820, 390, 320):
            page.set_viewport_size({"width": width, "height": 780})
            assert page.evaluate("document.body.scrollWidth<=innerWidth")
        page.locator('[data-view="1"]').tap()
        assert page.locator("#surface").bounding_box()["width"] >= 300
        page.locator('[data-view="0"]').tap()
        assert not page.locator("#panel").is_visible()
        page.locator("#wire").tap()
        assert page.locator("#wire[aria-pressed=true]").count()
        page.keyboard.press("w")
        page.locator('[data-view="5"]').tap()
        assert page.locator('[data-view="5"][aria-pressed=true]').count()
    assert not errors, errors
    page.close()


class Handler(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        if path == ROUTE + "/single.html":
            return str(OFFLINE)
        return super().translate_path(path.removeprefix(ROUTE))

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    validate_assets()
    handler = partial(Handler, directory=str(SITE))
    with (
        sync_playwright() as pw,
        ThreadingHTTPServer(("127.0.0.1", 0), handler) as server,
    ):
        origin = f"http://127.0.0.1:{server.server_port}{ROUTE}/"
        browser = pw.chromium.launch(
            executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium"),
            args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
        )
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            for offline in (True, False):
                check(browser, offline, origin)
        finally:
            server.shutdown()
            thread.join()
            browser.close()
    print("离线加载、旋转、缩放、参考图、灰模、线框、手机布局与触屏全部通过。")
