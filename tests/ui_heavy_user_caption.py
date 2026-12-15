import json
import os
import sys
import time
import uuid
from datetime import timedelta
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "documents" / "_extract" / "heavy-user-hu3"
BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8036"
PASSWORD = "hu3-live-test-password-1"

from app.chat import tools
from app.receipts import storage
from app.shared import db
from app.shared.config import settings
from tests.test_heavy_user import bottle_fixture, price_tag_fixture, receipt_fixture

checks = []
accounts = []
requests = []
upload_evidence = []
console_errors = []


def record(name, passed, detail=""):
    checks.append({"check": name, "pass": bool(passed), "detail": str(detail)})
    print(("PASS " if passed else "FAIL ") + name + (" " + str(detail) if detail else ""))
    if not passed:
        raise AssertionError(name + (": " + str(detail) if detail else ""))


def user_id(email):
    row = db.fetch_one("SELECT user_id FROM users WHERE email = %s", (email,))
    return row["user_id"] if row else None


def counts(uid):
    return {
        "receipts": int(db.fetch_one("SELECT COUNT(*) AS n FROM receipts WHERE user_id = %s", (uid,))["n"]),
        "transactions": int(db.fetch_one("SELECT COUNT(*) AS n FROM transactions WHERE user_id = %s AND deleted_at IS NULL", (uid,))["n"]),
    }


def account(browser, label):
    email = "hu3-" + label + "-" + uuid.uuid4().hex + "@example.invalid"
    accounts.append(email)
    context = browser.new_context(
        viewport={"width": 390, "height": 844},
        device_scale_factor=2,
        is_mobile=True,
        has_touch=True,
        locale="en-US",
        record_video_dir=str(OUT / "video"),
    )
    page = context.new_page()
    page.set_default_timeout(45000)
    page.on("console", lambda message: console_errors.append(message.type + ": " + message.text) if message.type == "error" else None)
    page.on("pageerror", lambda error: console_errors.append("pageerror: " + str(error)))
    page.on("request", lambda request: requests.append(request))
    page.goto(BASE + "/register", wait_until="domcontentloaded")
    page.fill('input[name="name"]', "HU3 disposable")
    page.fill('input[name="email"]', email)
    page.fill('input[name="password"]', PASSWORD)
    page.fill('input[name="password_confirm"]', PASSWORD)
    page.get_by_role("button", name="登録する").click()
    page.wait_for_url("**/chat", timeout=45000)
    uid = user_id(email)
    record(label + " disposable account registered", uid is not None)
    return context, page, uid


def fixture(name, content):
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return str(path)


def post_requests(start):
    return [request for request in requests[start:] if request.method == "POST"]


def multipart_assertions(page, start, caption, label):
    posts = post_requests(start)
    uploads = [request for request in posts if request.url.endswith("/receipts/upload")]
    chats = [request for request in posts if request.url.endswith("/chat/send")]
    captured = json.loads(page.evaluate("() => sessionStorage.getItem('hu3-formdata') || '{}'") or "{}")
    exact = captured.get("message") == caption if caption is not None else captured.get("message") in (None, "")
    selected = json.loads(page.evaluate("() => sessionStorage.getItem('hu3-selected-file') || '[]'") or "[]")
    photo = bool(captured.get("photo")) or bool(selected and selected[0].get("size", 0) > 0)
    multipart = len(uploads) == 1 and "boundary=" in uploads[0].headers.get("content-type", "")
    record(label + " has one multipart photo request", len(uploads) == 1 and multipart)
    record(label + " multipart message is exact", exact, "message_present=" + str("message" in captured))
    record(label + " multipart includes photo", photo, captured.get("photo"))
    record(label + " has zero chat sends", len(chats) == 0, "chat_posts=" + str(len(chats)))
    return uploads[0] if len(uploads) == 1 else None


def upload(page, image_path):
    page.evaluate("""() => {
      sessionStorage.removeItem('hu3-formdata');
      sessionStorage.removeItem('hu3-selected-file');
      const input = document.querySelector('.cam input[name=photo]');
      input.addEventListener('change', () => sessionStorage.setItem('hu3-selected-file', JSON.stringify(Array.from(input.files || [], file => ({name: file.name, size: file.size})))), {once: true});
      document.querySelector('.cam').addEventListener('formdata', event => {
        const photo = event.formData.get('photo');
        sessionStorage.setItem('hu3-formdata', JSON.stringify({message: event.formData.get('message'), photo: photo && photo.name, keys: Array.from(event.formData.keys())}));
      });
    }""")
    with page.expect_response(lambda response: response.url.endswith("/receipts/upload"), timeout=45000):
        page.locator('input[name="photo"]').set_input_files(image_path)
    page.wait_for_load_state("domcontentloaded", timeout=45000)


def wait_upload_result(page, start, caption, label):
    page.wait_for_function("() => location.pathname === '/receipts' || location.pathname === '/chat'", timeout=45000)
    posts = post_requests(start)
    uploads = [request for request in posts if request.url.endswith("/receipts/upload")]
    chats = [request for request in posts if request.url.endswith("/chat/send")]
    captured = json.loads(page.evaluate("() => sessionStorage.getItem('hu3-formdata') || '{}'") or "{}")
    sent_caption = captured.get("message") == caption if caption is not None else captured.get("message") in (None, "")
    multipart = len(uploads) == 1 and "boundary=" in uploads[0].headers.get("content-type", "")
    selected = json.loads(page.evaluate("() => sessionStorage.getItem('hu3-selected-file') || '[]'") or "[]")
    sent_photo = bool(selected and selected[0].get("size", 0) > 0 and multipart)
    refusal = page.locator("body").inner_text()[:500].encode("unicode_escape").decode("ascii") if page.url.endswith("/chat") else ""
    evidence = {"label": label, "upload_posts": len(uploads), "chat_posts": len(chats), "multipart": multipart, "caption_exact": sent_caption, "photo_field": sent_photo, "captured": captured, "selected_file": selected, "path": page.url, "refusal_text_escaped": refusal}
    upload_evidence.append(evidence)
    print("UPLOAD_DEBUG " + json.dumps(evidence, ensure_ascii=False))
    record(label + " one multipart upload and no chat send", len(uploads) == 1 and multipart and not chats, {"uploads": len(uploads), "chat_sends": len(chats)})
    record(label + " exact caption submitted with selected photo", sent_caption and bool(selected and selected[0].get("size", 0) > 0), {"caption": captured.get("message"), "file": selected})
    if page.url.endswith("/chat"):
        page.screenshot(path=str(OUT / (label.lower().replace(" ", "-") + "-refused.png")), full_page=True)
        raise AssertionError(label + " provider refusal: " + refusal)
    record(label + " upload reached pending review", page.url.endswith("/receipts") and multipart and sent_caption and sent_photo and not chats)


def receipt_for(uid):
    return db.fetch_one("SELECT * FROM receipts WHERE user_id = %s ORDER BY receipt_id DESC LIMIT 1", (uid,))


def linked_transaction(uid, receipt_id):
    return db.fetch_one(
        "SELECT t.*, c.code AS category_code FROM transactions t "
        "JOIN categories c ON c.category_id = t.category_id "
        "WHERE t.user_id = %s AND t.receipt_id = %s AND t.deleted_at IS NULL",
        (uid, receipt_id),
    )


def cleanup():
    for email in accounts:
        uid = user_id(email)
        if uid is None:
            continue
        for row in db.fetch_all("SELECT image_path FROM receipts WHERE user_id = %s", (uid,)):
            try:
                os.remove(storage.absolute_path(row["image_path"]))
            except (OSError, storage.UploadError):
                pass
        for table in ("ai_usage", "chat_message", "transactions", "receipts", "commitments", "memory_fact"):
            db.execute("DELETE FROM " + table + " WHERE user_id = %s", (uid,))
        db.execute("DELETE FROM users WHERE user_id = %s", (uid,))


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    with urlopen(BASE + "/health", timeout=10) as response:
        health = json.loads(response.read().decode("utf-8"))
    record("health endpoint is ready", response.status == 200 and health.get("status") == "ok", health)
    record("app is configured for real provider", settings.ai_mode == "real" and bool(settings.gemini_api_key), "mode=" + settings.ai_mode + " model=" + settings.gemini_model)
    bottle = fixture("bottle-fixture.jpg", bottle_fixture())
    tag = fixture("price-tag-fixture.jpg", price_tag_fixture())
    paid = fixture("payment-fixture.jpg", receipt_fixture("RECEIPT SHOP 2026-12-15 TOTAL 1280"))
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        contexts = []
        try:
            context, page, uid = account(browser, "s01")
            contexts.append(context)
            page.goto(BASE + "/chat", wait_until="domcontentloaded")
            page.locator('#chat-form textarea[name="message"]').fill("200")
            start = len(requests)
            upload(page, bottle)
            wait_upload_result(page, start, "200", "S01")
            page.locator(".pending-receipt-card").first.wait_for(state="visible", timeout=45000)
            multipart_assertions(page, start, "200", "S01")
            receipt = receipt_for(uid)
            before = counts(uid)
            record("S01 one pending receipt and no pre-confirm transaction", receipt is not None and before == {"receipts": 1, "transactions": 0}, before)
            receipt_id = int(receipt["receipt_id"])
            card = page.locator("#pending-receipt-" + str(receipt_id))
            amount = card.locator('input[name="amount"]')
            day = card.locator('input[name="date"]')
            record("S01 exact editable amount and date", amount.input_value() == "200" and day.is_enabled(), "amount=" + amount.input_value() + " date=" + day.input_value())
            image_src = card.locator("img.pending-receipt-image").get_attribute("src") or ""
            record("S01 pending image links to receipt", image_src == "/receipts/" + str(receipt_id) + "/image", image_src)
            page.screenshot(path=str(OUT / "01-s01-pending.png"), full_page=True)
            csrf = card.locator('input[name="csrf_token"]').first.input_value()
            date_value = day.input_value()
            card.get_by_role("button", name="保存する").click()
            card.wait_for(state="detached", timeout=45000)
            saved = linked_transaction(uid, receipt_id)
            record("S01 confirm creates one linked ¥200 food expense", saved is not None and int(saved["amount"]) == 200 and saved["category_code"] == "food" and saved["source_kind"] == "photo", {"amount": saved["amount"] if saved else None, "category": saved["category_code"] if saved else None, "source_kind": saved["source_kind"] if saved else None})
            record("S01 exactly one persisted transaction", counts(uid)["transactions"] == 1, counts(uid))
            replay = page.request.post(
                BASE + "/receipts/" + str(receipt_id) + "/save",
                form={"amount": "200", "date": date_value, "shop": "water", "category_code": "food", "csrf_token": csrf},
            )
            record("S01 confirm replay does not duplicate", replay.status in (200, 303) and counts(uid)["transactions"] == 1, "status=" + str(replay.status) + " " + str(counts(uid)))
            page.reload(wait_until="domcontentloaded")
            record("S01 reload retains one linked row", linked_transaction(uid, receipt_id) is not None and counts(uid)["transactions"] == 1)
            page.screenshot(path=str(OUT / "02-s01-saved.png"), full_page=True)

            context2, page2, uid2 = account(browser, "s04")
            contexts.append(context2)
            page2.goto(BASE + "/chat", wait_until="domcontentloaded")
            page2.locator('#chat-form textarea[name="message"]').fill("I bought this")
            start = len(requests)
            upload(page2, tag)
            wait_upload_result(page2, start, "I bought this", "S04")
            page2.locator(".pending-receipt-card").first.wait_for(state="visible", timeout=45000)
            multipart_assertions(page2, start, "I bought this", "S04")
            receipt2 = receipt_for(uid2)
            before2 = counts(uid2)
            record("S04 one pending receipt and no pre-confirm transaction", receipt2 is not None and before2 == {"receipts": 1, "transactions": 0}, before2)
            receipt_id2 = int(receipt2["receipt_id"])
            card2 = page2.locator("#pending-receipt-" + str(receipt_id2))
            amount2 = card2.locator('input[name="amount"]')
            date2 = card2.locator('input[name="date"]')
            category2 = card2.locator('select[name="category_code"]')
            category2.select_option("daily")
            record("S04 exact amount, editable date, and daily selector", amount2.input_value() == "500" and date2.is_enabled() and category2.input_value() == "daily", {"amount": amount2.input_value(), "date": date2.input_value(), "category": category2.input_value()})
            image_src2 = card2.locator("img.pending-receipt-image").get_attribute("src") or ""
            record("S04 pending image links to receipt", image_src2 == "/receipts/" + str(receipt_id2) + "/image", image_src2)
            edited_date = (tools.today_jst() - timedelta(days=1)).isoformat()
            date2.fill(edited_date)
            csrf2 = card2.locator('input[name="csrf_token"]').first.input_value()
            page2.screenshot(path=str(OUT / "03-s04-editable.png"), full_page=True)
            card2.get_by_role("button", name="保存する").click()
            card2.wait_for(state="detached", timeout=45000)
            saved2 = linked_transaction(uid2, receipt_id2)
            record("S04 confirms one linked ¥500 daily expense with edited date", saved2 is not None and int(saved2["amount"]) == 500 and saved2["category_code"] == "daily" and saved2["txn_date"].isoformat() == edited_date and saved2["source_kind"] == "photo", {"amount": saved2["amount"] if saved2 else None, "date": saved2["txn_date"].isoformat() if saved2 else None, "category": saved2["category_code"] if saved2 else None, "source_kind": saved2["source_kind"] if saved2 else None})
            record("S04 exactly one persisted transaction", counts(uid2)["transactions"] == 1, counts(uid2))
            replay2 = page2.request.post(
                BASE + "/receipts/" + str(receipt_id2) + "/save",
                form={"amount": "500", "date": edited_date, "shop": "store", "category_code": "daily", "csrf_token": csrf2},
            )
            record("S04 confirm replay does not duplicate", replay2.status in (200, 303) and counts(uid2)["transactions"] == 1, "status=" + str(replay2.status) + " " + str(counts(uid2)))
            page2.reload(wait_until="domcontentloaded")
            record("S04 reload retains one linked row", linked_transaction(uid2, receipt_id2) is not None and counts(uid2)["transactions"] == 1)
            page2.screenshot(path=str(OUT / "04-s04-saved.png"), full_page=True)

            context3, page3, uid3 = account(browser, "refusal")
            contexts.append(context3)
            page3.goto(BASE + "/chat", wait_until="domcontentloaded")
            start = len(requests)
            upload(page3, tag)
            page3.wait_for_function("() => location.pathname === '/receipts' || location.pathname === '/chat'", timeout=45000)
            record("photo-only tagged refusal makes no receipt or transaction", page3.url.endswith("/chat") and counts(uid3) == {"receipts": 0, "transactions": 0}, counts(uid3))
            posts3 = post_requests(start)
            record("photo-only refusal is upload-only", sum(request.url.endswith("/receipts/upload") for request in posts3) == 1 and not any(request.url.endswith("/chat/send") for request in posts3))

            context4, page4, uid4 = account(browser, "separate")
            contexts.append(context4)
            page4.goto(BASE + "/chat", wait_until="domcontentloaded")
            start = len(requests)
            upload(page4, bottle)
            page4.wait_for_function("() => location.pathname === '/receipts' || location.pathname === '/chat'", timeout=45000)
            refused = counts(uid4)
            page4.locator('#chat-form textarea[name="message"]').fill("Today lunch 200 yen")
            page4.locator("#send-btn").click()
            page4.wait_for_function("() => document.querySelector('#chat-form').dataset.busy === '0'", timeout=240000)
            page4.wait_for_function("() => document.querySelector('#thread .msg.me') !== null", timeout=45000)
            record("separate bottle upload then text send stay distinct", refused == {"receipts": 0, "transactions": 0} and counts(uid4)["transactions"] == 1, {"after_photo": refused, "after_text": counts(uid4)})
            posts4 = post_requests(start)
            record("separate case has distinct upload and one chat send", sum(request.url.endswith("/receipts/upload") for request in posts4) == 1 and sum(request.url.endswith("/chat/send") for request in posts4) == 1)
            page4.screenshot(path=str(OUT / "05-separate-send.png"), full_page=True)

            context5, page5, uid5 = account(browser, "paid")
            contexts.append(context5)
            page5.goto(BASE + "/chat", wait_until="domcontentloaded")
            start = len(requests)
            upload(page5, paid)
            wait_upload_result(page5, start, None, "Paid photo")
            page5.locator(".pending-receipt-card").first.wait_for(state="visible", timeout=45000)
            posts5 = post_requests(start)
            record("synthetic paid photo uses one upload and no chat send", sum(request.url.endswith("/receipts/upload") for request in posts5) == 1 and not any(request.url.endswith("/chat/send") for request in posts5))
            receipt5 = receipt_for(uid5)
            paid_data = json.loads(receipt5["extracted"]) if isinstance(receipt5["extracted"], str) else receipt5["extracted"]
            before5 = counts(uid5)
            record("paid-photo review remains pending and unsaved", receipt5 is not None and paid_data.get("is_payment") is True and before5 == {"receipts": 1, "transactions": 0}, {"payment": paid_data.get("is_payment"), "amount": paid_data.get("amount"), "rows": before5})
            card5 = page5.locator("#pending-receipt-" + str(receipt5["receipt_id"]))
            record("paid-photo card shows amount and linked image", card5.locator('input[name="amount"]').input_value() == str(paid_data.get("amount")) and card5.locator("img.pending-receipt-image").get_attribute("src") == "/receipts/" + str(receipt5["receipt_id"]) + "/image")
            page5.screenshot(path=str(OUT / "06-paid-photo-review.png"), full_page=True)

            model = settings.gemini_model
            record("real model identified", bool(model), model)
            record("no browser console or page errors", not console_errors, console_errors[:5])
            safe_requests = [
                {"method": request.method, "path": "/" + request.url.split("/", 3)[-1].split("?", 1)[0], "multipart": "boundary=" in request.headers.get("content-type", "")}
                for request in requests
                if request.url.endswith("/receipts/upload") or request.url.endswith("/chat/send")
            ]
            report = {"journey": "heavy-user-caption-live", "base": BASE, "mode": settings.ai_mode, "model": settings.gemini_model, "score": str(sum(check["pass"] for check in checks)) + "/" + str(len(checks)), "checks": checks, "requests": safe_requests, "console": console_errors, "screenshots": [path.name for path in OUT.glob("*.png")], "private_evidence_dir": str(OUT)}
            (OUT / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
            return 0 if all(check["pass"] for check in checks) and not console_errors else 1
        finally:
            for context in contexts:
                try:
                    context.close()
                except Exception:
                    pass
            browser.close()
            cleanup()


if __name__ == "__main__":
    try:
        sys.exit(run())
    except Exception as exc:
        print("LIVE_PROOF_FAILED " + type(exc).__name__ + ": " + str(exc))
        OUT.mkdir(parents=True, exist_ok=True)
        safe_requests = [
            {"method": request.method, "path": "/" + request.url.split("/", 3)[-1].split("?", 1)[0], "multipart": "boundary=" in request.headers.get("content-type", "")}
            for request in requests
            if request.url.endswith("/receipts/upload") or request.url.endswith("/chat/send")
        ]
        checks.append({"check": "live journey terminated", "pass": False, "detail": type(exc).__name__ + ": " + str(exc)})
        failed_report = {"journey": "heavy-user-caption-live", "base": BASE, "mode": settings.ai_mode, "model": settings.gemini_model, "score": str(sum(check["pass"] for check in checks)) + "/" + str(len(checks)), "checks": checks, "requests": safe_requests, "uploads": upload_evidence, "console": console_errors, "screenshots": [path.name for path in OUT.glob("*.png")], "private_evidence_dir": str(OUT)}
        (OUT / "report.json").write_text(json.dumps(failed_report, ensure_ascii=False, indent=2), encoding="utf-8")
        raise
    finally:
        try:
            cleanup()
        except Exception as cleanup_error:
            print("CLEANUP_FAILED " + type(cleanup_error).__name__)
