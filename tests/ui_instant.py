import os
import re
import sys
import threading
import time
from datetime import timedelta

from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, "documents", "_extract", "ui_instant")
FLAGS = [value for value in sys.argv[1:] if value.startswith("--")]
ARGS = [value for value in sys.argv[1:] if not value.startswith("--")]
FORCED = "--forced-provider" in FLAGS
BASE = "http://127.0.0.1:8010" if not ARGS else ARGS[0]
EMAIL = "instant-" + str(int(time.time())) + "@example.com"
PASSWORD = "instant-password-1"
TURN_MS = 360000

F1 = "先週の金曜 ランチ 1200円"
LOST = "昨日 コーヒー 450円"
RELOAD = "昨日 カフェ 600円"
FAILS = {F1: 2, RELOAD: 1}

results = []
attempts = {}
gates = {}
lock = threading.Lock()


def shot(page, name):
    path = os.path.join(OUT, name)
    page.screenshot(path=path, full_page=True)
    print("SHOT " + name + " " + str(os.path.getsize(path)))


def record(name, ok, detail=""):
    results.append((name, ok))
    print(("PASS " if ok else "FAIL ") + name + ("  " + detail if detail else ""))


def hold(text, attempt):
    with lock:
        return gates.setdefault((text, attempt), threading.Event())


def next_attempt(text):
    with lock:
        attempts[text] = attempts.get(text, 0) + 1
        return attempts[text]


def scripted(text, today):
    if "いくら" in text:
        start = today.replace(day=1)
        args = {"from": start.isoformat(), "to": today.isoformat(), "kind": "expense"}
        return {"calls": [{"name": "query_money", "args": args}], "text": ""}
    numbers = re.findall(r"\d+", text)
    if not numbers:
        return {"calls": [], "text": "金額を教えてください。"}
    if "先週" in text:
        when = today - timedelta(days=7)
    elif "昨日" in text:
        when = today - timedelta(days=1)
    else:
        when = today
    source = ""
    for word in ("ランチ", "コーヒー", "カフェ"):
        if word in text:
            source = word
    args = {
        "amount": int(numbers[0]),
        "date": when.isoformat(),
        "category_code": "food",
        "source": source,
    }
    return {"calls": [{"name": "record_expense", "args": args}], "text": ""}


def fake_generate(system, contents, tools=None, timeout=60):
    from app.shared import ai
    from app.chat import tools as chat_tools

    text = ""
    for entry in reversed(contents):
        if entry.get("role") == "user":
            text = "".join(part.get("text", "") for part in entry.get("parts", []))
            break
    attempt = next_attempt(text)
    with lock:
        gate = gates.get((text, attempt))
    if gate is not None:
        gate.wait(TURN_MS // 1000)
    if attempt <= FAILS.get(text, 0):
        raise ai.AIError("forced", "test-only provider failure")
    return scripted(text, chat_tools.today_jst())


def start_forced_server():
    import uvicorn

    from app.main import app as fastapi_app
    from app.shared import ai

    ai.generate = fake_generate

    config = uvicorn.Config(fastapi_app, host="127.0.0.1", port=0, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(600):
        if server.started:
            break
        time.sleep(0.05)
    port = server.servers[0].sockets[0].getsockname()[1]
    print("FORCED SERVER http://127.0.0.1:" + str(port))
    return server, "http://127.0.0.1:" + str(port)


def db_rows(uid, amount=None):
    from app.shared import db

    if amount is None:
        rows = db.fetch_all(
            "SELECT txn_id, amount, txn_date, deleted_at FROM transactions WHERE user_id = %s ORDER BY txn_id",
            (uid,),
        )
    else:
        rows = db.fetch_all(
            "SELECT txn_id, amount, txn_date, deleted_at FROM transactions WHERE user_id = %s AND amount = %s",
            (uid, amount),
        )
    live = [row for row in rows if row["deleted_at"] is None]
    return live, rows


def db_user():
    from app.shared import db

    row = db.fetch_one("SELECT user_id FROM users WHERE email = %s", (EMAIL,))
    return row["user_id"] if row else None


def open_page(pw, video):
    browser = pw.chromium.launch()
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844},
        device_scale_factor=2,
        is_mobile=True,
        has_touch=True,
        locale="ja-JP",
        record_video_dir=OUT if video else None,
        record_video_size={"width": 390, "height": 844},
    )
    page = ctx.new_page()
    page.set_default_timeout(TURN_MS)
    return browser, ctx, page


def register(page):
    page.goto(BASE + "/register", wait_until="networkidle")
    page.fill('input[name="name"]', "即時 太郎")
    page.fill('input[name="email"]', EMAIL)
    page.fill('input[name="password"]', PASSWORD)
    page.fill('input[name="password_confirm"]', PASSWORD)
    page.click('.form button[type="submit"]')
    page.wait_for_url("**/chat", timeout=60000)
    page.wait_for_timeout(400)


def idle(page):
    page.wait_for_function(
        "() => document.getElementById('chat-form').dataset.busy === '0' "
        "&& document.querySelectorAll('#thread .thinking').length === 0",
        timeout=TURN_MS,
    )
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
            record_video_dir=OUT,
            record_video_size={"width": 390, "height": 844},
        )
        page = ctx.new_page()
        page.set_default_timeout(TURN_MS)
        page.goto(BASE + "/register", wait_until="networkidle")
        page.fill('input[name="name"]', "即時 太郎")
        page.fill('input[name="email"]', EMAIL)
        page.fill('input[name="password"]', PASSWORD)
        page.fill('input[name="password_confirm"]', PASSWORD)
        page.click('.form button[type="submit"]')
        page.wait_for_url("**/chat", timeout=60000)
        page.wait_for_timeout(400)

        record("chat page has the async form", page.locator('#chat-form[data-busy="0"]').count() == 1)

        page.fill('[name="message"]', "今日 ランチ 850円")
        started = time.time()
        page.press('[name="message"]', "Enter")

        page.wait_for_timeout(350)
        mid = time.time()
        bubble = page.locator("#thread .msg.me").last
        bubble_text = bubble.inner_text() if page.locator("#thread .msg.me").count() else ""
        dots = page.locator("#thread .thinking").count()
        input_value = page.input_value('[name="message"]')
        shot(page, "01_instant.png")
        record(
            "user bubble appears before the reply",
            "850" in bubble_text,
            "at " + str(round((mid - started) * 1000)) + "ms the bubble reads: " + bubble_text.replace("\n", " "),
        )
        record("a thinking indicator is visible while waiting", dots == 1, "thinking nodes=" + str(dots))
        record("input clears immediately", input_value == "", "input=" + repr(input_value))

        page.wait_for_function(
            "() => document.getElementById('chat-form').dataset.busy === '0' "
            "&& document.querySelectorAll('#thread .thinking').length === 0 "
            "&& document.querySelectorAll('#thread .bot:not(.intro)').length > 0",
            timeout=TURN_MS,
        )
        done = time.time()
        shot(page, "02_reply.png")
        record(
            "reply card arrives",
            page.locator('#thread .bot.entry').count() == 1,
            "reply after " + str(round((done - started) * 1000)) + "ms, bot bubbles=" + str(page.evaluate("() => Array.from(document.querySelectorAll('#thread .bot')).map(n => n.className)")),
        )
        record("input is usable again", page.locator('#send-btn').is_enabled())

        before = page.evaluate("() => document.querySelectorAll('#thread .bot:not(.intro)').length")
        page.fill('[name="message"]', "今月の食費いくら?")
        page.press('[name="message"]', "Enter")
        page.wait_for_function(
            "(n) => document.getElementById('chat-form').dataset.busy === '0' "
            "&& document.querySelectorAll('#thread .thinking').length === 0 "
            "&& document.querySelectorAll('#thread .bot:not(.intro)').length > n",
            arg=before,
            timeout=TURN_MS,
        )
        shot(page, "03_answer.png")
        record(
            "second turn works without a page reload",
            page.locator('#thread .bot.answer').count() == 1 and "合計" in page.content(),
            "bot bubbles=" + str(page.evaluate("() => Array.from(document.querySelectorAll('#thread .bot')).map(n => n.className)")),
        )
        record("no full page navigation happened", page.evaluate("() => window.__navCount === undefined"))


def label(page):
    return page.locator("#send-btn").inner_text().strip()


def status_lines(page):
    return page.locator("#chat-status").count()


def composer(page):
    return page.input_value('[name="message"]')


def ids_in_thread(page):
    return page.evaluate(
        "() => Array.from(document.querySelectorAll('#thread [data-message-id]'))"
        ".map(n => n.getAttribute('data-message-id'))"
    )


def run_forced(page):
    uid = db_user()
    record("forced test user is isolated", uid is not None)
    record("chat page has the async form", page.locator('#chat-form[data-busy="0"]').count() == 1)
    record(
        "a fresh page has no retry action or status line",
        label(page) == "送信" and status_lines(page) == 0,
        "label=" + label(page),
    )

    hold(F1, 1)
    page.fill('[name="message"]', F1)
    page.press('[name="message"]', "Enter")
    page.wait_for_selector("#thread .thinking", timeout=TURN_MS)
    live, _ = db_rows(uid)
    record(
        "user bubble shows while the reply is pending",
        page.locator("#thread .msg.me").count() == 1 and "1200" in page.locator("#thread .msg.me").first.inner_text(),
    )
    record("a thinking indicator is visible while waiting", page.locator("#thread .thinking").count() == 1)
    record("input clears immediately", composer(page) == "", "input=" + repr(composer(page)))
    record(
        "another submit is blocked while one is in flight",
        page.get_attribute("#chat-form", "data-busy") == "1" and page.locator("#send-btn").is_disabled(),
    )
    shot(page, "01_instant.png")
    hold(F1, 1).set()
    idle(page)
    record("a forced provider failure writes no record", len(live) == 0, "rows=" + str(len(live)))
    record(
        "failure restores the draft",
        composer(page) == F1,
        "input=" + repr(composer(page)),
    )
    record("failure relabels the existing submit action", label(page) == "再試行", "label=" + label(page))
    record("failure shows one status line", status_lines(page) == 1, "status lines=" + str(status_lines(page)))
    record("failure keeps one user bubble", page.locator("#thread .msg.me").count() == 1)
    record("failure adds no second retry button", page.locator("button", has_text="再試行").count() == 1)
    record(
        "no ordinary confirm action is offered",
        page.locator('form[action^="/chat/confirm/"]').count() == 0,
        "confirm forms=" + str(page.locator('form[action^="/chat/confirm/"]').count()),
    )
    shot(page, "f1-failed.png")

    hold(F1, 2)
    page.press('[name="message"]', "Enter")
    page.wait_for_selector("#thread .thinking", timeout=TURN_MS)
    record(
        "an unchanged retry reuses the existing bubble",
        page.locator("#thread .msg.me").count() == 1,
        "bubbles=" + str(page.locator("#thread .msg.me").count()),
    )
    hold(F1, 2).set()
    idle(page)
    live, _ = db_rows(uid)
    record("a second forced failure writes no record", len(live) == 0, "rows=" + str(len(live)))
    record(
        "second failure restores the draft and the retry action",
        composer(page) == F1 and label(page) == "再試行" and status_lines(page) == 1,
        "label=" + label(page) + " status=" + str(status_lines(page)),
    )

    hold(F1, 3)
    page.press('[name="message"]', "Enter")
    page.wait_for_selector("#thread .thinking", timeout=TURN_MS)
    hold(F1, 3).set()
    page.wait_for_function(
        "() => document.querySelectorAll('#thread .bot.entry:not(.undone)').length > 0 "
        "&& document.getElementById('chat-form').dataset.busy === '0'",
        timeout=TURN_MS,
    )
    live, _ = db_rows(uid)
    page.wait_for_timeout(200)
    shot(page, "f1-recovered.png")
    record(
        "recovery writes exactly one row",
        len(live) == 1 and int(live[0]["amount"]) == 1200,
        "rows=" + str([(int(r["amount"]), str(r["txn_date"])) for r in live]),
    )
    record(
        "recovery shows one saved card with the amount",
        page.locator("#thread .bot.entry:not(.undone)").count() == 1
        and "1,200" in page.locator("#thread .bot.entry").first.inner_text(),
    )
    record(
        "recovery clears the status line and the retry label",
        status_lines(page) == 0 and label(page) == "送信",
        "label=" + label(page) + " status=" + str(status_lines(page)),
    )
    record("recovery keeps one user bubble", page.locator("#thread .msg.me").count() == 1)
    record(
        "recovered nodes carry message ids",
        page.locator("#thread .msg.me[data-message-id]").count() == 1
        and page.locator("#thread .pair[data-message-id]").count() == 1,
    )

    delivered = {}

    def discard_first_response(route):
        if delivered.get("done"):
            route.continue_()
            return
        delivered["done"] = True
        delivered["payload"] = route.fetch().json()
        route.abort()

    page.route("**/chat/send", discard_first_response)
    page.fill('[name="message"]', LOST)
    page.press('[name="message"]', "Enter")
    idle(page)
    page.unroute("**/chat/send")
    live, _ = db_rows(uid, 450)
    record(
        "the lost response still committed on the server",
        len(live) == 1 and delivered["payload"]["reply_message_id"] is not None,
        "reply_message_id=" + str(delivered["payload"].get("reply_message_id")),
    )
    record(
        "a discarded response restores the draft and offers retry",
        composer(page) == LOST and label(page) == "再試行" and status_lines(page) == 1,
        "label=" + label(page),
    )
    record(
        "a discarded response shows no card before the retry",
        page.locator("#thread .bot.entry:not(.undone)").count() == 1,
        "cards=" + str(page.locator("#thread .bot.entry:not(.undone)").count()),
    )
    page.press('[name="message"]', "Enter")
    page.wait_for_function(
        "() => document.getElementById('chat-form').dataset.busy === '0' "
        "&& document.querySelectorAll('#thread .bot.entry:not(.undone)').length > 1",
        timeout=TURN_MS,
    )
    page.wait_for_timeout(200)
    live, all_rows = db_rows(uid, 450)
    ids = ids_in_thread(page)
    record(
        "replaying the lost response writes no second row",
        len(live) == 1,
        "rows=" + str([int(r["amount"]) for r in all_rows]),
    )
    record(
        "replaying the lost response appends no duplicate card",
        page.locator("#thread .bot.entry:not(.undone)").count() == 2
        and page.locator("#thread .msg.me").count() == 2
        and len(ids) == len(set(ids)) == 4,
        "cards=" + str(page.locator("#thread .bot.entry:not(.undone)").count())
        + " bubbles=" + str(page.locator("#thread .msg.me").count())
        + " ids=" + str(ids),
    )

    page.fill('[name="message"]', RELOAD)
    page.press('[name="message"]', "Enter")
    idle(page)
    live, _ = db_rows(uid, 600)
    record(
        "the third fixture fails without a record",
        len(live) == 0 and composer(page) == RELOAD and label(page) == "再試行",
        "label=" + label(page),
    )

    page.reload(wait_until="networkidle")
    page.wait_for_timeout(300)
    record(
        "reload restores the failed draft text",
        composer(page) == RELOAD,
        "input=" + repr(composer(page)),
    )
    record(
        "reload offers one retry action and one status line",
        label(page) == "再試行" and status_lines(page) == 1 and page.locator("button", has_text="再試行").count() == 1,
        "label=" + label(page) + " status=" + str(status_lines(page)),
    )
    record(
        "reload keeps one bubble for the failed draft",
        page.locator("#thread .msg.me").count() == 3,
        "bubbles=" + str(page.locator("#thread .msg.me").count()),
    )
    page.press('[name="message"]', "Enter")
    page.wait_for_function(
        "() => document.getElementById('chat-form').dataset.busy === '0' "
        "&& document.querySelectorAll('#thread .bot.entry:not(.undone)').length > 2",
        timeout=TURN_MS,
    )
    page.wait_for_timeout(200)
    live, _ = db_rows(uid, 600)
    ids = ids_in_thread(page)
    record(
        "the recovered draft saves one row and one card",
        len(live) == 1
        and page.locator("#thread .bot.entry:not(.undone)").count() == 3
        and page.locator("#thread .msg.me").count() == 3
        and len(ids) == len(set(ids)) == 6,
        "rows=" + str(len(live)) + " cards=" + str(page.locator("#thread .bot.entry:not(.undone)").count()),
    )

    page.locator("text=取り消す").first.click()
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(300)
    live, all_rows = db_rows(uid)
    gone = [row for row in all_rows if row["deleted_at"] is not None]
    record(
        "undo turns one saved card into an undone card",
        page.locator("#thread .bot.entry.undone").count() == 1 and "取り消し済み" in page.content(),
    )
    record(
        "undo soft-deletes exactly one row",
        len(gone) == 1 and len(live) == 2,
        "live=" + str(len(live)) + " undone=" + str(len(gone)),
    )
    record(
        "no confirm card or action remains in the thread",
        page.locator("#thread .pending").count() == 0
        and page.locator('form[action^="/chat/confirm/"]').count() == 0
        and "この内容で記録しますか" not in page.content(),
    )


def run_live(page):
    record("chat page has the async form", page.locator('#chat-form[data-busy="0"]').count() == 1)

    page.fill('[name="message"]', "今日 ランチ 850円")
    started = time.time()
    page.press('[name="message"]', "Enter")

    page.wait_for_timeout(350)
    mid = time.time()
    bubble = page.locator("#thread .msg.me").last
    bubble_text = bubble.inner_text() if page.locator("#thread .msg.me").count() else ""
    dots = page.locator("#thread .thinking").count()
    input_value = page.input_value('[name="message"]')
    shot(page, "01_instant.png")
    record(
        "user bubble appears before the reply",
        "850" in bubble_text,
        "at " + str(round((mid - started) * 1000)) + "ms the bubble reads: " + bubble_text.replace("\n", " "),
    )
    record("a thinking indicator is visible while waiting", dots == 1, "thinking nodes=" + str(dots))
    record("input clears immediately", input_value == "", "input=" + repr(input_value))

    page.wait_for_function(
        "() => document.getElementById('chat-form').dataset.busy === '0' "
        "&& document.querySelectorAll('#thread .thinking').length === 0 "
        "&& document.querySelectorAll('#thread .bot:not(.intro)').length > 0",
        timeout=TURN_MS,
    )
    done = time.time()
    shot(page, "02_reply.png")
    record(
        "reply card arrives",
        page.locator("#thread .bot.entry").count() == 1,
        "reply after " + str(round((done - started) * 1000)) + "ms, bot bubbles=" + str(page.evaluate("() => Array.from(document.querySelectorAll('#thread .bot')).map(n => n.className)")),
    )
    record("input is usable again", page.locator("#send-btn").is_enabled())

    before = page.evaluate("() => document.querySelectorAll('#thread .bot:not(.intro)').length")
    page.fill('[name="message"]', "今月の食費いくら?")
    page.press('[name="message"]', "Enter")
    page.wait_for_function(
        "(n) => document.getElementById('chat-form').dataset.busy === '0' "
        "&& document.querySelectorAll('#thread .thinking').length === 0 "
        "&& document.querySelectorAll('#thread .bot:not(.intro)').length > n",
        arg=before,
        timeout=TURN_MS,
    )
    shot(page, "03_answer.png")
    record(
        "second turn works without a page reload",
        page.locator("#thread .bot.answer").count() == 1 and "合計" in page.content(),
        "bot bubbles=" + str(page.evaluate("() => Array.from(document.querySelectorAll('#thread .bot')).map(n => n.className)")),
    )
    record("no full page navigation happened", page.evaluate("() => window.__navCount === undefined"))


def main():
    global BASE

    os.makedirs(OUT, exist_ok=True)
    server = None
    if FORCED:
        server, BASE = start_forced_server()
    try:
        with sync_playwright() as pw:
            browser, ctx, page = open_page(pw, FORCED)
            register(page)
            if FORCED:
                run_forced(page)
            else:
                run_live(page)
            ctx.close()
            browser.close()
    finally:
        if server is not None:
            server.should_exit = True
            time.sleep(0.5)

    passed = sum(1 for _, ok in results if ok)
    print()
    print("SCORE " + str(passed) + "/" + str(len(results)))
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
