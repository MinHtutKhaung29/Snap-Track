import os
import sys

from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(ROOT, "documents", "_extract", "pages-view")
BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8030"
PAGES = [("/chat", "chat"), ("/receipts", "receipts"), ("/commitments", "commitments"), ("/categories", "categories")]


def main():
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=2)
        page = ctx.new_page()
        page.set_default_timeout(60000)
        page.goto(BASE + "/login", wait_until="domcontentloaded")
        page.fill('input[name="email"]', "demo@example.com")
        page.fill('input[name="password"]', "ui-test-password-1")
        page.click('.form button[type="submit"]')
        page.wait_for_url("**/chat", timeout=60000)
        for path, name in PAGES:
            page.goto(BASE + path, wait_until="domcontentloaded")
            page.wait_for_selector("h1.hdr-title")
            page.wait_for_timeout(700)
            page.screenshot(path=os.path.join(OUT, name + "_desk.png"))
            print(name, page.evaluate("document.documentElement.scrollWidth"))
        browser.close()


if __name__ == "__main__":
    main()
