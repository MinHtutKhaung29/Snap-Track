import os
import sys

from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(ROOT, "documents", "_extract", "category-views")
BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8021"
EMAIL = "demo@example.com"
PASSWORD = "ui-test-password-1"


def main():
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for label, viewport, mobile in (("desk", {"width": 1280, "height": 900}, False), ("phone", {"width": 390, "height": 844}, True)):
            ctx = browser.new_context(viewport=viewport, device_scale_factor=2, is_mobile=mobile, locale="ja-JP")
            page = ctx.new_page()
            page.set_default_timeout(60000)
            page.goto(BASE + "/login", wait_until="domcontentloaded")
            page.fill('input[name="email"]', EMAIL)
            page.fill('input[name="password"]', PASSWORD)
            page.click('.form button[type="submit"]')
            page.wait_for_url("**/chat", timeout=60000)
            page.goto(BASE + "/categories", wait_until="domcontentloaded")
            page.wait_for_selector(".view-card-panel")
            page.wait_for_timeout(600)
            page.screenshot(path=os.path.join(OUT, "D1_cards_" + label + ".png"))
            print(label, "cards:", page.locator(".cat-card").count())
            tile = page.locator(".category-quick-btn", has_text="Expense Chart").first
            tile.click()
            page.wait_for_timeout(700)
            page.screenshot(path=os.path.join(OUT, "D2_chart_" + label + ".png"))
            print(label, "chart groups:", page.locator(".bar-chart-group, .chart-group, .month-group").count(), "bars:", page.locator(".bar, .chart-bar").count())
            print(label, "scrollWidth:", page.evaluate("document.documentElement.scrollWidth"))
            tile2 = page.locator(".category-quick-btn", has_text="Add Manually").first
            tile2.click()
            page.wait_for_timeout(500)
            page.screenshot(path=os.path.join(OUT, "D3_manual_" + label + ".png"))
            ctx.close()
        browser.close()
    print("OUT", OUT)


if __name__ == "__main__":
    main()
