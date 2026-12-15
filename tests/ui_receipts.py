import os
import sys
import time

from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PHOTO_DIR = os.path.join(ROOT, "documents", "_extract", "p005", "real")
PHOTO_FILES = ("r02.jpg", "r03.jpg", "r02.jpg")
BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8014"
EMAIL = "receipt-" + str(time.time_ns()) + "@example.com"
PASSWORD = "receipt-password-1"
CARD_TIMEOUT_MS = 30000
UPLOAD_TIMEOUT_MS = 240000


def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
            page.set_default_timeout(CARD_TIMEOUT_MS)
            page.set_default_navigation_timeout(UPLOAD_TIMEOUT_MS)

            page.goto(BASE + "/register", wait_until="domcontentloaded")
            page.locator('input[name="name"]').fill("レシート 太郎")
            page.locator('input[name="email"]').fill(EMAIL)
            page.locator('input[name="password"]').fill(PASSWORD)
            page.locator('input[name="password_confirm"]').fill(PASSWORD)
            with page.expect_navigation(url="**/chat", wait_until="domcontentloaded", timeout=CARD_TIMEOUT_MS):
                page.locator('.form button[type="submit"]').click()

            run_started = time.perf_counter_ns()
            for index, filename in enumerate(PHOTO_FILES, start=1):
                photo_path = os.path.join(PHOTO_DIR, filename)
                page.goto(BASE + "/chat", wait_until="domcontentloaded")
                card_started = time.perf_counter_ns()
                with page.expect_navigation(url="**/receipts", wait_until="domcontentloaded", timeout=UPLOAD_TIMEOUT_MS):
                    page.locator('input[name="photo"]').set_input_files(photo_path)

                cards = page.locator(".pending-receipt-card")
                if not cards.count():
                    print(page.locator("body").inner_text(), flush=True)
                    raise AssertionError("upload was refused; see exact page text above")
                page.wait_for_selector(".pending-receipt-card", state="visible", timeout=CARD_TIMEOUT_MS)
                card = page.locator(".pending-receipt-card").first
                card_id = card.get_attribute("id")
                if not card_id or not card_id.startswith("pending-receipt-"):
                    raise AssertionError("waiting card does not have the contract ID")

                with page.expect_navigation(url="**/receipts?discarded=1", wait_until="domcontentloaded", timeout=CARD_TIMEOUT_MS):
                    card.locator(".receipt-discard").click()
                page.wait_for_selector("#" + card_id, state="detached", timeout=CARD_TIMEOUT_MS)
                print("CARD_" + str(index) + "_MS=" + str((time.perf_counter_ns() - card_started) // 1_000_000), flush=True)

            print("THREE_CARDS_MS=" + str((time.perf_counter_ns() - run_started) // 1_000_000), flush=True)
        finally:
            browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
