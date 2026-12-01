import os
import time

from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
BASE = "http://127.0.0.1:8011"
OUT = os.path.join(ROOT, "documents", "_extract", "p4-report")
STAMP = str(int(time.time()))
PASSWORD = "p4-report-pass-1"
TURN_MS = 360000
PHONE = {"width": 390, "height": 844}


def shot(page, name, full=False):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    page.screenshot(path=path, full_page=full)
    print("SHOT " + name + "  " + str(os.path.getsize(path)) + " bytes")


def settle(page, before):
    page.wait_for_function(
        "(n) => document.getElementById('chat-form').dataset.busy === '0' "
        "&& document.querySelectorAll('#thread .thinking').length === 0 "
        "&& document.querySelectorAll('#thread .msg').length > n",
        arg=before,
        timeout=TURN_MS,
    )


def send(page, text):
    before = page.locator("#thread .msg").count()
    page.fill('[name="message"]', text)
    page.press('[name="message"]', "Enter")
    settle(page, before)
    page.wait_for_timeout(300)


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    ctx = browser.new_context(viewport=PHONE, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ja-JP")
    page = ctx.new_page()
    page.set_default_timeout(TURN_MS)
    page.goto(BASE + "/register", wait_until="networkidle")
    page.fill('input[name="name"]', "報告 太郎")
    page.fill('input[name="email"]', "p4-report-" + STAMP + "@example.com")
    page.fill('input[name="password"]', PASSWORD)
    page.fill('input[name="password_confirm"]', PASSWORD)
    page.click('.form button[type="submit"]')
    page.wait_for_url("**/chat", timeout=60000)
    page.wait_for_timeout(600)

    send(page, "今日 コンビニ 400円")
    send(page, "私の給料日は毎月25日です")
    shot(page, "01-fact-light.png")
    send(page, "コンビニで何買ったっけ?")
    shot(page, "02-history-light.png")
    shot(page, "03-thread-light.png", full=True)
    print("HTML-CONTAINS-FACT " + str("覚えました" in page.content()))
    print("HTML-CONTAINS-HISTORY " + str("の記録" in page.content()))

    page.emulate_media(color_scheme="dark")
    page.wait_for_timeout(400)
    shot(page, "04-history-dark.png")
    shot(page, "05-fact-dark.png", full=True)

    browser.close()
