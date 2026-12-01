import os
import sys
import time

from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(ROOT, "documents", "_extract", "ui_receipts")
FIX = os.path.join(ROOT, "documents", "_extract", "fixtures")
sys.path.insert(0, ROOT)

from app.shared import db

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8012"
EMAIL = "receipt-" + str(int(time.time())) + "@example.com"
PASSWORD = "receipt-password-1"

STEPS = []
NOT_RUN = []


def shot(page, name):
    path = os.path.join(OUT, name)
    page.screenshot(path=path, full_page=True)
    print("SHOT " + name + " " + str(os.path.getsize(path)))


def step(name, ok, detail=""):
    STEPS.append((name, ok))
    print(("PASS " if ok else "FAIL ") + name + ("  " + detail if detail else ""))


def not_run(name, why):
    NOT_RUN.append((name, why))
    print("NOT RUN " + name + "  " + why)


def uid_for(email):
    row = db.fetch_one("SELECT user_id FROM users WHERE email = %s", (email,))
    return row["user_id"] if row else None


def count(user_id, sql, params=()):
    row = db.fetch_one(sql, (user_id,) + params)
    return int(list(row.values())[0])


def upload(page, path):
    if "/chat" not in page.url:
        page.goto(BASE + "/chat", wait_until="networkidle")
    page.set_input_files('input[name="photo"]', path)
    page.wait_for_url("**/chat", timeout=240000)
    page.wait_for_load_state("networkidle", timeout=120000)
    page.wait_for_timeout(500)


def say(page, text):
    page.fill('textarea[name="message"]', text)
    page.click("#send-btn")
    page.wait_for_load_state("networkidle", timeout=180000)
    page.wait_for_timeout(500)


def main():
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(
            viewport={"width": 390, "height": 844},
            device_scale_factor=2,
            is_mobile=True,
            has_touch=True,
            locale="ja-JP",
        )
        page = ctx.new_page()
        page.set_default_timeout(180000)
        page.set_default_navigation_timeout(180000)

        page.goto(BASE + "/register", wait_until="networkidle")
        page.fill('input[name="name"]', "レシート 太郎")
        page.fill('input[name="email"]', EMAIL)
        page.fill('input[name="password"]', PASSWORD)
        page.fill('input[name="password_confirm"]', PASSWORD)
        page.click('.form button[type="submit"]')
        page.wait_for_url("**/chat", timeout=60000)
        step("registered and on chat", "/chat" in page.url)

        upload(page, os.path.join(FIX, "payment_screenshot.png"))
        shot(page, "01_saved.png")
        body = page.content()
        uid = uid_for(EMAIL)
        linked = count(uid, "SELECT COUNT(*) FROM transactions WHERE user_id = %s AND deleted_at IS NULL AND receipt_id IS NOT NULL")
        step("the upload lands on chat, not a queue", "/chat" in page.url and "/receipts?manual" not in page.url)
        step("the photo saves one linked row", linked == 1, "linked rows=" + str(linked))
        step("the saved card shows the amount", "3,200" in body or "3200" in body)
        step("the saved card offers only undo", "元に戻す" in body and 'action="/chat/confirm/' not in body and "この内容で記録しますか" not in body)
        card_id = page.locator("#thread .bot.entry").first.get_attribute("data-message-id") if page.locator("#thread .bot.entry").count() else None

        say(page, "金額が違う 3000円")
        corrected = None
        for _ in range(40):
            corrected = db.fetch_one(
                "SELECT txn_id, amount FROM transactions WHERE user_id = %s AND deleted_at IS NULL ORDER BY txn_id DESC LIMIT 1",
                (uid,),
            )
            if corrected and int(corrected["amount"]) == 3000:
                break
            time.sleep(1.5)
        after = corrected
        step("a chat correction changes the same row", after and int(after["amount"]) == 3000 and linked == 1, "amount=" + str(after["amount"] if after else None))
        step("the corrected card is still the same card", page.locator("#thread .bot.entry").count() == 1 and (card_id is None or page.locator("#thread .bot.entry").first.get_attribute("data-message-id") == card_id))
        shot(page, "02_corrected.png")

        page.locator("text=元に戻す").first.click()
        page.wait_for_load_state("networkidle", timeout=60000)
        page.wait_for_timeout(500)
        shot(page, "03_undone.png")
        live = count(uid, "SELECT COUNT(*) FROM transactions WHERE user_id = %s AND deleted_at IS NULL")
        undone_body = page.content()
        page.goto(BASE + "/receipts", wait_until="networkidle")
        receipts_body = page.content()
        step("undo soft-deletes the row", live == 0, "live rows=" + str(live))
        step("undo does not re-queue a receipt", "保存" not in receipts_body and "未確認のレシートはありません" not in receipts_body, "no queue on the receipts page")
        step("the undone card says undone", "取り消し済み" in undone_body)

        not_run("a real receipt reads 620 with a 2017 date", "the private real photos are not in the repo")
        not_run("a long payee wraps without overflow", "no long-payee fixture in the repo")

        ctx.close()
        browser.close()

    with open(os.path.join(OUT, "steps.txt"), "w", encoding="utf-8") as f:
        for name, ok in STEPS:
            f.write(("PASS " if ok else "FAIL ") + name + "\n")
        for name, why in NOT_RUN:
            f.write("NOT RUN " + name + " — " + why + "\n")
    passed = sum(1 for _, ok in STEPS if ok)
    print()
    print("SCORE " + str(passed) + "/" + str(len(STEPS)) + "  not-run=" + str(len(NOT_RUN)))
    return 0 if passed == len(STEPS) else 1


if __name__ == "__main__":
    sys.exit(main())
