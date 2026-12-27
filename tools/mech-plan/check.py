"""Exercise both static files with Playwright, without starting an HTTP service."""

import os
from pathlib import Path

from build import BUDGET, DEST, load_data
from playwright.sync_api import sync_playwright


def check(page, filename, items):
    path = DEST / filename
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    if filename == "index.html":
        route = "http://localhost/" + filename
        page.route(
            route,
            lambda req: req.fulfill(path=path, content_type="text/html; charset=utf-8"),
        )
        page.goto(route)
    else:
        page.context.set_offline(True)
        page.set_content(path.read_text(encoding="utf-8"))
    current = next((item for item in items[:18] if item["status"] != "已交付"), None)
    if current:
        assert page.inner_text("#title") == current["name"]
    assert page.locator(".card").count() == 18
    spent = sum(item["spent"] for item in items)
    assert f"实扣 {spent} / {BUDGET['limit']} 积分" in page.inner_text("#spend")
    reserved = sum(item["reserved"] for item in items)
    if reserved:
        assert f"待核 {reserved} 积分" in page.inner_text("#spend")
    assert f"剩余预算 {BUDGET['limit'] - spent - reserved} 积分" in page.inner_text("#spend")
    assert "不自动重试或充值" in page.inner_text("#estimate")
    groups = page.locator("#batches button")
    assert groups.count() == 4
    seen = set()
    for i, size in enumerate([4, 6, 4, 4, 2]):
        if i == 4:
            page.click("#base")
        else:
            groups.nth(i).click()
        cards = page.locator(".card").all()
        assert len(cards) == size
        for card in cards:
            name = card.get_attribute("data-name")
            item = next(row for row in items if row["name"] == name)
            card.click()
            assert page.inner_text("#title") == name
            assert page.inner_text("#stage") == item["status"]
            if item["reserved"]:
                assert "实扣待核" in page.inner_text("#paid")
                assert f"净减 {item['delta']}" in page.inner_text("#paid")
            page.locator("#art").evaluate("el=>el.decode()")
            preview = page.locator("#preview")
            target = item["url"] if filename == "index.html" else None
            assert preview.is_visible() == bool(target)
            assert preview.get_attribute("href") == target
            extras = page.locator("#previews a")
            expected = item["previews"] if target else {}
            assert extras.count() == len(expected)
            for label, route in expected.items():
                a = extras.get_by_text(label, exact=True)
                assert a.is_visible() and a.get_attribute("href") == route != target
            seen.add(name)
    assert len(seen) == 20
    page.click("#active" if current else "#all")
    if current:
        assert page.inner_text("#title") == current["name"]
    for width in [1230, 768, 390, 320]:
        page.set_viewport_size({"width": width, "height": 850})
        page.evaluate("scrollTo(0,0)")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), width
        if "CAPTURE" in os.environ and filename == "index.html":
            page.screenshot(path=str(Path(os.environ["CAPTURE"]) / f"{width}.png"))
        page.click("#steps")
        assert page.locator("#check li").count() == 8
        page.keyboard.press("Escape")
    assert not errors, errors
    print(
        "PASS",
        filename,
        "20 portraits, 4 batches, 8 stages, live and offline links, 4 widths",
    )


if __name__ == "__main__":
    items, _ = load_data()
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch(
            executable_path=os.environ.get("CHROMIUM", "/usr/bin/chromium")
        )
        for name in ["index.html", "MechAssault-Progress.html"]:
            check(browser.new_page(), name, items)
        browser.close()
