import os
import sys
import time

from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, "documents", "_extract", "ui_images")
FIX = os.path.join(ROOT, "documents", "_extract", "fixtures")
BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8012"
EMAIL = "img-" + str(int(time.time())) + "@example.com"
PW = "image-password-1"

from app.shared import db

results = []


def shot(page, name):
    path = os.path.join(OUT, name)
    page.screenshot(path=path, full_page=True)
    print("SHOT " + name + " " + str(os.path.getsize(path)))


def record(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + ("  " + str(detail) if detail else ""))


def uid(email):
    row = db.fetch_one("SELECT user_id FROM users WHERE email = %s", (email,))
    return row["user_id"] if row else None


def upload(page, path):
    if "/chat" not in page.url:
        page.goto(BASE + "/chat", wait_until="networkidle")
    page.set_input_files('input[name="photo"]', path)
    page.wait_for_url("**/receipts", timeout=240000)
    page.wait_for_load_state("networkidle", timeout=120000)
    page.wait_for_timeout(400)


def logout(page):
    toggle = page.locator("[data-drawer-toggle]")
    if toggle.count() and page.locator("#side[inert]").count():
        toggle.first.click()
        page.wait_for_timeout(300)
    page.locator('form[action="/logout"] button').first.click()


def main():
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        ctx = b.new_context(
            viewport={"width": 390, "height": 844},
            device_scale_factor=2,
            is_mobile=True,
            has_touch=True,
            locale="ja-JP",
        )
        page = ctx.new_page()
        page.set_default_timeout(240000)

        page.goto(BASE + "/register", wait_until="networkidle")
        page.fill('input[name="name"]', "画像 太郎")
        page.fill('input[name="email"]', EMAIL)
        page.fill('input[name="password"]', PW)
        page.fill('input[name="password_confirm"]', PW)
        page.click('.form button[type="submit"]')
        page.wait_for_url("**/chat", timeout=60000)
        uidv = uid(EMAIL)

        upload(page, os.path.join(FIX, "payment_screenshot.png"))
        shot(page, "01-pending.png")
        body = page.content()
        rows = db.fetch_all(
            "SELECT amount, source_kind, receipt_id, category_id FROM transactions "
            "WHERE user_id = %s AND deleted_at IS NULL",
            (uidv,),
        )
        receipt = db.fetch_one("SELECT receipt_id FROM receipts WHERE user_id = %s ORDER BY receipt_id DESC LIMIT 1", (uidv,))
        record("the photo waits for review without a transaction", len(rows) == 0, rows)
        record("the waiting card shows extracted details", receipt is not None and page.locator(f"#pending-receipt-{receipt['receipt_id']}").count() == 1 and "3200" in body)
        record("the chat says the photo awaits review", "確認待ち" in body)
        page.locator(f"#pending-receipt-{receipt['receipt_id']} .receipt-save").click()
        page.wait_for_load_state("networkidle")
        rows_after = db.fetch_all(
            "SELECT amount, source_kind, receipt_id, category_id FROM transactions "
            "WHERE user_id = %s AND deleted_at IS NULL",
            (uidv,),
        )
        record("save creates one linked expense", len(rows_after) == 1 and int(rows_after[0]["amount"]) == 3200 and rows_after[0]["receipt_id"] == receipt["receipt_id"] and rows_after[0]["source_kind"] == "photo", rows_after)
        record("save removes the waiting card", page.locator(f"#pending-receipt-{receipt['receipt_id']}").count() == 0)

        page.reload(wait_until="networkidle")
        rows_after_reload = db.fetch_all(
            "SELECT txn_id FROM transactions WHERE user_id = %s AND deleted_at IS NULL", (uidv,)
        )
        record("a reload keeps exactly one saved row", len(rows_after_reload) == 1, "rows=" + str(len(rows_after_reload)))

        upload(page, os.path.join(FIX, "not_payment.png"))
        shot(page, "02-not-payment.png")
        body = page.content()
        rows = db.fetch_all(
            "SELECT txn_id FROM transactions WHERE user_id = %s AND deleted_at IS NULL", (uidv,)
        )
        record("a non-payment photo adds no row", len(rows) == 1, "rows=" + str(len(rows)))
        record("the chat says it could not read the photo", "写真を自動で記録できませんでした" in body)
        record("no form or retry chip appears", page.locator('.ask input[name="amount"]').count() == 0 and page.locator('.chips').count() == 0)

        page.goto(BASE + "/receipts", wait_until="networkidle")
        record("the receipts page shows no card after save", page.locator(".pending-receipt-card").count() == 0)
        shot(page, "03-receipts.png")

        page.goto(BASE + "/chat", wait_until="networkidle")
        logout(page)
        page.wait_for_url("**/login", timeout=60000)
        stale = page.get_attribute('input[name="csrf_token"]', "value")
        page.fill('input[name="email"]', EMAIL)
        page.fill('input[name="password"]', PW)
        page.click('.form button[type="submit"]')
        page.wait_for_url("**/chat", timeout=60000)
        logout(page)
        page.wait_for_url("**/login", timeout=60000)
        page.fill('input[name="email"]', EMAIL)
        page.fill('input[name="password"]', PW)
        page.evaluate("(t) => { document.querySelector('input[name=csrf_token]').value = t; }", stale)
        page.click('.form button[type="submit"]')
        page.wait_for_load_state("networkidle", timeout=60000)
        record("a token from before logout still works (no 403)", "/chat" in page.url, page.url)

        ctx.close()
        b.close()

    passed = sum(1 for _, ok in results if ok)
    print()
    print("SCORE " + str(passed) + "/" + str(len(results)))
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
