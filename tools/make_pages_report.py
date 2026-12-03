import base64
import datetime
import json
import os
import sys
import time
import urllib.request

from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SHOTS = os.path.join(ROOT, "documents", "_extract", "pages")
REPORT = os.path.join(ROOT, "docs", "reports", "2026-12-03-app-pages.html")
BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8012"
EMAIL = "pages-" + str(int(time.time())) + "@example.com"
PASSWORD = "ui-test-password-1"

PRIVATE = [
    ("/chat", "Chat", "One text box, the thread above it."),
    ("/receipts", "Receipts", "Every saved purchase, newest first."),
    ("/commitments", "Commitments", "Bills and dates the app remembers."),
    ("/categories", "Categories", "Monthly spending per category."),
]
PUBLIC = [
    ("/login", "Login", "Sign in with email and password."),
    ("/register", "Register", "First-time account creation."),
]
SEEDS = ["今日 ランチ 850円", "先週の金曜 コンビニ 480円", "今月の食費いくつ?"]
NOTES = []

FINDINGS = [
    (
        "カテゴリ: fixed today, the month total is back on top",
        "The section used to be named <code>.cat</code>, which <code>chat.css:30</code> already styles as a little "
        "<code>inline-flex</code> dot for chat cards, and <code>base.html</code> loads that file on every page. "
        "The section became one centred row. It is now <code>.cat-page</code>, and the browser measures the total at "
        "y=68 with the cards starting at y=110.",
    ),
    (
        "Header and sidebar now show the same camera logo",
        "Both spots use <code>/static/logo-small.png</code> — 28px in the page header, 24px beside the wordmark. "
        "The sidebar used to show a plain line drawing, so the brand read as two different things.",
    ),
    (
        "カテゴリ: soft cards in the style your friends' prototype sketched",
        "Cards take the lighter treatment from PR #11 — bigger radius, soft palette-tinted shadow, an icon chip, "
        "the amount on the right, and a thin limit bar under each row. Our own colours, spacing and dark mode are unchanged.",
    ),
    (
        "写真: empty on purpose, not a fault",
        "This throwaway account only typed purchases, never used the camera. The page says so itself: "
        "「写真はチャットのカメラから送られます」.",
    ),
    (
        "チャット: the grey words in the box are a placeholder",
        "「今日 ランチ 850円」 is the fixed hint text in <code>chat.html</code> line 51, so nothing was left behind after sending.",
    ),
]


def health():
    with urllib.request.urlopen(BASE + "/health", timeout=15) as res:
        return json.loads(res.read().decode())


def shot(page, name):
    path = os.path.join(SHOTS, name)
    page.screenshot(path=path, full_page=True)
    print("SHOT " + name + " " + str(os.path.getsize(path)))
    return path


def send(page, text):
    before = page.locator("#thread .msg").count()
    page.fill('[name="message"]', text)
    page.click("#send-btn", timeout=90000)
    page.wait_for_function(
        "(n) => { var f = document.getElementById('chat-form'); return f.dataset.busy === '0'"
        " && document.querySelectorAll('#thread .thinking').length === 0"
        " && document.querySelectorAll('#thread .msg').length > n; }",
        arg=before,
        timeout=90000,
    )
    page.wait_for_selector("#chat-form[data-busy='0']")


def open_page(context, path):
    page = context.new_page()
    page.set_default_timeout(60000)
    page.goto(BASE + path, wait_until="domcontentloaded")
    page.wait_for_selector("h1.hdr-title")
    return page


def capture(context, prefix, pages):
    rows = []
    for path, label, note in pages:
        page = open_page(context, path)
        name = prefix + "_" + label.lower() + ".png"
        shot(page, name)
        rows.append((label, page.inner_text("h1.hdr-title"), path, note, name))
        page.close()
    return rows


def data_uri(name):
    with open(os.path.join(SHOTS, name), "rb") as fh:
        return "data:image/png;base64," + base64.b64encode(fh.read()).decode()


def card(label, heading, path, note, name, kind):
    return (
        "<figure class='" + kind + "'><img src='" + data_uri(name) + "' alt='" + label + "'>"
        "<figcaption><b>" + heading + "</b><span>" + path + "</span><p>" + note + "</p>"
        "</figcaption></figure>"
    )


STYLE = """
body{margin:0;padding:32px;background:#f4f2ee;color:#1d1c1a;font:16px/1.55 -apple-system,Segoe UI,Roboto,sans-serif}
h1{font-size:30px;margin:0 0 8px}h2{font-size:20px;margin:38px 0 14px}
.sub{color:#6b6560;margin:0 0 22px}
.grid{display:flex;flex-wrap:wrap;gap:20px;align-items:flex-start}
figure{margin:0;background:#fff;border-radius:14px;padding:12px;box-shadow:0 1px 3px rgba(0,0,0,.12)}
figure.phone{width:300px}figure.desktop{width:100%;max-width:840px}
figure img{width:100%;display:block;border-radius:8px;border:1px solid #e4e0da}
figcaption{padding-top:10px;font-size:14px}
figcaption b{display:block}figcaption span{color:#8a8480;font-family:ui-monospace,monospace;font-size:12px}
figcaption p{margin:4px 0 0;color:#4a4644}
table{border-collapse:collapse;background:#fff;border-radius:10px;overflow:hidden;font-size:14px}
td,th{padding:9px 16px;text-align:left;border-bottom:1px solid #eee;vertical-align:top}
th{background:#faf8f5;font-weight:600;white-space:nowrap}
.notes{background:#fff7e6;border:1px solid #f0d9a8;border-radius:10px;padding:12px 12px 12px 28px}
"""


def main():
    os.makedirs(SHOTS, exist_ok=True)
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    info = health()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        phone = browser.new_context(
            viewport={"width": 390, "height": 844}, device_scale_factor=2,
            is_mobile=True, has_touch=True, locale="ja-JP",
        )
        page = phone.new_page()
        page.set_default_timeout(60000)
        page.goto(BASE + "/register", wait_until="domcontentloaded")
        page.wait_for_selector('input[name="email"]')
        page.fill('input[name="name"]', "テスト 太郎")
        page.fill('input[name="email"]', EMAIL)
        page.fill('input[name="password"]', PASSWORD)
        page.fill('input[name="password_confirm"]', PASSWORD)
        page.click('.form button[type="submit"]')
        page.wait_for_url("**/chat", timeout=60000)
        page.wait_for_selector("#chat-form[data-busy='0']")
        for text in SEEDS:
            try:
                send(page, text)
            except Exception as exc:
                NOTES.append("The message 「" + text + "」 did not finish: " + str(exc)[:180])
                break
        page.close()
        phone_rows = capture(phone, "phone", PRIVATE)
        state = phone.storage_state()

        desktop = browser.new_context(storage_state=state, viewport={"width": 1280, "height": 900})
        desktop_rows = capture(desktop, "desktop", PRIVATE)

        public = browser.new_context(
            viewport={"width": 390, "height": 844}, device_scale_factor=2,
            is_mobile=True, has_touch=True,
        )
        public_rows = capture(public, "public", PUBLIC)
        browser.close()

    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    facts = [
        ("Screens taken", stamp),
        ("App served from", BASE),
        ("Database", "connected, " + str(info.get("tables")) + " tables"),
        ("Model the app calls", str(info.get("model"))),
        ("Test account", EMAIL),
        ("Messages used to fill the pages", " / ".join(SEEDS)),
    ]
    rows = "".join("<tr><th>" + k + "</th><td>" + v + "</td></tr>" for k, v in facts)
    parts = ["<h2>What changed today</h2><ul class='notes'>"]
    parts += ["<li><b>" + t + "</b> " + d + "</li>" for t, d in FINDINGS]
    parts.append("</ul><h2>Logged in, phone</h2><div class='grid'>")
    parts += [card(l, h, p, n, f, "phone") for l, h, p, n, f in phone_rows]
    parts.append("</div><h2>Logged in, desktop</h2><div class='grid'>")
    parts += [card(l, h, p, n, f, "desktop") for l, h, p, n, f in desktop_rows]
    parts.append("</div><h2>Signed out, phone</h2><div class='grid'>")
    parts += [card(l, h, p, n, f, "phone") for l, h, p, n, f in public_rows]
    parts.append("</div>")
    if NOTES:
        parts.append("<h2>What did not go to plan</h2><ul class='notes'>")
        parts += ["<li>" + n + "</li>" for n in NOTES]
        parts.append("</ul>")
    html = (
        "<!doctype html><html lang='en'><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<title>Snap &amp; Track pages " + stamp + "</title><style>" + STYLE + "</style>"
        "<h1>Snap &amp; Track: the app right now</h1>"
        "<p class='sub'>Real browser screenshots of the running app. Nothing here is a mockup.</p>"
        "<table>" + rows + "</table>" + "".join(parts) + "</html>"
    )
    with open(REPORT, "w", encoding="utf-8") as fh:
        fh.write(html)
    print("REPORT " + REPORT + " " + str(os.path.getsize(REPORT)) + " bytes")


if __name__ == "__main__":
    main()
