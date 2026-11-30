import json
import os
import time

from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
BASE = os.environ.get("REPORT_BASE", "http://127.0.0.1:8010")
OUT = os.path.join(ROOT, "documents", "_extract", "report_20261129")
FIXTURE = os.path.join(ROOT, "documents", "_extract", "fixtures", "payment_screenshot.png")
STAMP = str(int(time.time()))
PASSWORD = "report-password-1"
TURN_MS = 360000

PHONE = {"width": 390, "height": 844}
DESKTOP = {"width": 1280, "height": 900}

RECT_JS = (
    "() => { const el = %s; if (!el) return null;"
    " const r = el.getBoundingClientRect();"
    " return {x: r.left + 16 + window.scrollX, y: r.top + window.scrollY,"
    " dw: document.documentElement.scrollWidth, dh: document.documentElement.scrollHeight}; }"
)

CHAT_MARKS = [
    ("saved card", "document.querySelector('.msg.bot.entry')"),
    ("latest saved card", "Array.from(document.querySelectorAll('.msg.bot.entry')).pop()"),
    ("bill card", "Array.from(document.querySelectorAll('.msg.bot')).find(n => n.textContent.includes('初回'))"),
    ("composer", "document.querySelector('#composer')"),
]

RECEIPT_MARKS = [
    ("amount row", "document.querySelector('.row-hero')"),
    ("date row", "Array.from(document.querySelectorAll('.row')).find(n => n.querySelector('.row-k') && n.querySelector('.row-k').textContent.includes('日付'))"),
    ("shop row", "document.querySelector('.row-shop')"),
    ("category chips", "document.querySelector('.chips')"),
    ("save button", "document.querySelector('#save-form button')"),
]

COMMITMENT_MARKS = [
    ("rent row", "document.querySelector('.item')"),
    ("rent category", "Array.from(document.querySelectorAll('.item .row')).find(n => n.textContent.includes('分類'))"),
]

annotations = {}


def shot(page, name, marks):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    page.screenshot(path=path, full_page=True)
    print("SHOT " + name + "  " + str(os.path.getsize(path)) + " bytes")
    found = []
    for label, expr in marks:
        rect = page.evaluate(RECT_JS % expr)
        if not rect or not rect["dh"]:
            print("  mark missing: " + label)
            continue
        found.append(
            {
                "label": label,
                "x": round(rect["x"] / rect["dw"] * 100, 2),
                "y": round(rect["y"] / rect["dh"] * 100, 2),
            }
        )
    annotations[name] = found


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


def seed(page, tag):
    page.goto(BASE + "/register", wait_until="networkidle")
    page.fill('input[name="name"]', "報告 " + tag)
    page.fill('input[name="email"]', tag + "-" + STAMP + "@example.com")
    page.fill('input[name="password"]', PASSWORD)
    page.fill('input[name="password_confirm"]', PASSWORD)
    page.click('.form button[type="submit"]')
    page.wait_for_url("**/chat", timeout=60000)
    page.wait_for_timeout(500)
    send(page, "今日 ランチ 850円")
    send(page, "ドラッグストア 洗剤 480円")
    send(page, "毎月25日 家賃 80000円")
    send(page, "昨日 コーヒー 330円")
    send(page, "先週の金曜 ランチ 1200円")
    page.wait_for_timeout(400)


with sync_playwright() as pw:
    browser = pw.chromium.launch()

    for scheme in ("light", "dark"):
        ctx = browser.new_context(
            viewport=PHONE,
            device_scale_factor=2,
            is_mobile=True,
            has_touch=True,
            locale="ja-JP",
            color_scheme=scheme,
        )
        page = ctx.new_page()
        page.set_default_timeout(TURN_MS)
        seed(page, "phone-" + scheme)
        shot(page, "phone-chat-" + scheme + ".png", CHAT_MARKS)

        page.goto(BASE + "/chat", wait_until="networkidle")
        page.set_input_files('input[name="photo"]', FIXTURE)
        page.wait_for_url("**/receipts**", timeout=TURN_MS)
        page.wait_for_selector(".row-hero", timeout=TURN_MS)
        page.wait_for_timeout(2500)
        shot(page, "phone-receipts-" + scheme + ".png", RECEIPT_MARKS)

        page.goto(BASE + "/commitments", wait_until="networkidle")
        shot(page, "phone-commitments-" + scheme + ".png", COMMITMENT_MARKS)
        ctx.close()

    ctx = browser.new_context(viewport=DESKTOP, locale="ja-JP", color_scheme="light")
    page = ctx.new_page()
    page.set_default_timeout(TURN_MS)
    seed(page, "desktop")
    shot(page, "desktop-chat.png", CHAT_MARKS)
    ctx.close()
    browser.close()

with open(os.path.join(OUT, "annotations.json"), "w", encoding="utf-8") as fh:
    json.dump(annotations, fh, ensure_ascii=False, indent=1)

print("output: " + OUT)
for name, marks in annotations.items():
    print(name + ": " + str([m["label"] for m in marks]))
