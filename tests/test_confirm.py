import json
import threading
import time
import unittest
from contextlib import contextmanager
from types import SimpleNamespace

from fastapi import HTTPException
from fastapi.responses import RedirectResponse

from app.chat import routes, service, tools
from app.main import app as main_app
from app.shared import ai, db
from app.shared.format import jp_date

REFUSAL = "24時間を過ぎた記録は取り消せません。"
TEXT = "今日 ランチ 850円"

passed = 0
failed = []


def check(label, ok, detail=""):
    global passed
    passed += 1 if ok else 0
    print(("PASS " if ok else "FAIL ") + label + ("  " + detail if detail else ""))
    if not ok:
        failed.append(label + "  " + detail)


def make_user(tag):
    email = "confirm-" + tag + "-" + str(int(time.time() * 1000)) + "@example.invalid"
    return db.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
        ("confirm " + tag, email, "x"),
    )


def turn_key(number):
    return "%032x" % number


def record_call(amount, kind="expense", day=None, source="ランチ"):
    category = "food" if kind == "expense" else "salary"
    return {
        "calls": [
            {
                "name": "record_expense" if kind == "expense" else "record_income",
                "args": {
                    "amount": amount,
                    "date": (day or tools.today_jst()).isoformat(),
                    "category_code": category,
                    "source": source,
                },
            }
        ],
        "text": "",
    }


@contextmanager
def provider(value):
    original = ai.generate
    seen = {"calls": 0, "systems": [], "contents": []}

    def fake(system, contents, defs=None, timeout=60):
        seen["calls"] += 1
        seen["systems"].append(system)
        seen["contents"].append(contents)
        if isinstance(value, Exception):
            raise value
        return value

    ai.generate = fake
    try:
        yield seen
    finally:
        ai.generate = original


def count_txns(user_id):
    row = db.fetch_one("SELECT COUNT(*) AS n FROM transactions WHERE user_id = %s", (user_id,))
    return int(row["n"])


def txn_rows(user_id):
    return db.fetch_all(
        "SELECT txn_id, kind, amount, source_kind, deleted_at FROM transactions "
        "WHERE user_id = %s ORDER BY txn_id",
        (user_id,),
    )


def txn_row(txn_id):
    return db.fetch_one("SELECT txn_id, deleted_at FROM transactions WHERE txn_id = %s", (txn_id,))


def messages(user_id):
    return db.fetch_all(
        "SELECT message_id, role, body, payload FROM chat_message WHERE user_id = %s ORDER BY message_id",
        (user_id,),
    )


def payload_of(value):
    if not value:
        return {}
    return json.loads(value) if isinstance(value, str) else value


def turn_payload(user_id, key):
    for row in messages(user_id):
        payload = payload_of(row["payload"])
        if payload.get("type") == "turn" and payload.get("key") == key:
            return payload
    return {}


def count_refusals(user_id):
    row = db.fetch_one(
        "SELECT COUNT(*) AS n FROM chat_message WHERE user_id = %s AND role = 'assistant' AND body = %s",
        (user_id, REFUSAL),
    )
    return int(row["n"])


def make_legacy_proposal(user_id, amount, source):
    payload = {
        "type": "proposal",
        "tool": "record_expense",
        "raw_args": {
            "amount": amount,
            "date": tools.today_jst().isoformat(),
            "category_code": "food",
            "source": source,
        },
        "preview": {
            "kind": "expense",
            "amount": amount,
            "date": tools.today_jst().isoformat(),
            "source": source,
            "category": "食費",
            "date_label": jp_date(tools.today_jst()),
            "reason": "date_inferred",
        },
        "status": "pending",
    }
    return db.execute(
        "INSERT INTO chat_message (user_id, role, body, payload) VALUES (%s, %s, %s, %s)",
        (user_id, "assistant", "この内容で記録しますか？", json.dumps(payload, ensure_ascii=False)),
    )


def make_txn(user_id, amount, source, created_at_sql):
    category = tools.category_for("expense", "food")
    sql = (
        "INSERT INTO transactions (user_id, kind, amount, txn_date, category_id, source, source_kind, created_at) "
        "VALUES (%s, 'expense', %s, %s, %s, %s, 'chat', " + created_at_sql + ")"
    )
    return db.execute(sql, (user_id, amount, tools.today_jst(), category["category_id"], source))


class FakeRequest:
    def __init__(self, uid=None, token=None, path="/chat"):
        self.session = {}
        if uid:
            self.session["uid"] = uid
        if token:
            self.session["_csrf"] = token
        self.url = SimpleNamespace(path=path)
        self.app = SimpleNamespace(state=SimpleNamespace(templates=main_app.state.templates))


def send_json(uid, text, key="", token="tok"):
    return routes.chat_send_json(FakeRequest(uid, token), message=text, turn_key=key, csrf_token=token)


def send_form(uid, text, key="", token="tok"):
    return routes.chat_send(FakeRequest(uid, token), message=text, turn_key=key, csrf_token=token)


def body_of(response):
    return json.loads(response.body.decode("utf-8"))


CONFIRM_SCRIPT = r'''users = [make_user("fail"), make_user("gate"), make_user("roll"), make_user("race"), make_user("iso"), make_user("edge")]
fail_user, gate_user, roll_user, race_user, iso_user, edge_user = users

try:
    key = turn_key(1)
    with provider(ai.AIError("http_500", "upstream secret detail")) as seen:
        broken = service.handle_turn(fail_user, TEXT, key)
    check("provider failure is reported as retryable", broken.get("error") == "provider" and broken.get("retryable") is True, "got=" + str(broken))
    check("provider failure carries no raw detail", "secret" not in json.dumps(broken), "got=" + str(broken))
    check("provider failure writes no transaction", count_txns(fail_user) == 0, "count=" + str(count_txns(fail_user)))
    rows = messages(fail_user)
    check("provider failure keeps only the anchor", len(rows) == 1 and rows[0]["role"] == "user", "rows=" + str([(r["role"], r["body"]) for r in rows]))
    check("provider failure marks the anchor failed", turn_payload(fail_user, key).get("state") == "failed", "payload=" + str(turn_payload(fail_user, key)))
    check("provider failure reports the anchor id", broken.get("user_message_id") == rows[0]["message_id"], "got=" + str(broken))
    check("the model is called once per attempt", seen["calls"] == 1, "calls=" + str(seen["calls"]))
    prompt_text = json.dumps(seen["contents"], ensure_ascii=False) + seen["systems"][0]
    check("the model never receives the user id", str(fail_user) not in prompt_text, "prompt=" + prompt_text[:200])
    check("the model never receives the turn key", key not in prompt_text, "prompt=" + prompt_text[:200])

    with provider(record_call(850)):
        saved = service.handle_turn(fail_user, TEXT, key)
    check("retry with the same key saves", saved.get("ok") is True and saved.get("type") == "saved", "got=" + str(saved))
    check("retry writes one transaction", count_txns(fail_user) == 1, "count=" + str(count_txns(fail_user)))
    check("retry keeps one user row", len([r for r in messages(fail_user) if r["role"] == "user"]) == 1, "rows=" + str(len(messages(fail_user))))
    check("retry writes one final reply", len([r for r in messages(fail_user) if r["role"] == "assistant"]) == 1, "rows=" + str(len(messages(fail_user))))
    check("the saved row is source_kind chat", txn_rows(fail_user)[0]["source_kind"] == "chat", "row=" + str(txn_rows(fail_user)))
    check("the anchor is done with a reply id", turn_payload(fail_user, key).get("state") == "done" and turn_payload(fail_user, key).get("reply_id") == saved.get("reply_message_id"), "payload=" + str(turn_payload(fail_user, key)))
    reply_id = saved.get("reply_message_id")
    txn_id = saved.get("txn_id")
    check("the reply carries the saved card", payload_of([r for r in messages(fail_user) if r["message_id"] == reply_id][0]["payload"]).get("txn", {}).get("txn_id") == txn_id, "reply=" + str(reply_id))

    with provider(ai.AIError("http_500", "late failure")) as replay_seen:
        replay = service.handle_turn(fail_user, TEXT, key)
    check("replay returns the same reply", replay.get("reply_message_id") == reply_id, "got=" + str(replay))
    check("replay returns the same transaction", replay.get("txn_id") == txn_id and replay.get("replayed") is True, "got=" + str(replay))
    check("replay calls no model", replay_seen["calls"] == 0, "calls=" + str(replay_seen["calls"]))
    check("replay writes nothing", count_txns(fail_user) == 1 and len(messages(fail_user)) == 2, "txns=" + str(count_txns(fail_user)) + " rows=" + str(len(messages(fail_user))))
    check("a late provider failure cannot clobber success", replay.get("ok") is True and turn_payload(fail_user, key).get("state") == "done", "got=" + str(replay))
    check("late failure guard refuses to mark done failed", service.fail_turn(fail_user, saved.get("user_message_id")) is False, "guard")
    check("the committed reply survives the late failure", payload_of([r for r in messages(fail_user) if r["message_id"] == reply_id][0]["payload"]).get("type") == "saved", "reply payload")

    undone = service.undo_transaction(fail_user, txn_id)
    check("undo applies to the turn transaction", undone == "undone", "got=" + str(undone))
    with provider(ai.AIError("http_500", "no model on replay")):
        after_undo = service.handle_turn(fail_user, TEXT, key)
    check("replay after undo reports undone", after_undo.get("type") == "undone" and after_undo.get("reply_message_id") == reply_id, "got=" + str(after_undo))
    check("replay after undo writes nothing", count_txns(fail_user) == 1 and len(messages(fail_user)) == 2, "txns=" + str(count_txns(fail_user)))

    second_key = turn_key(2)
    with provider(record_call(850)):
        twice = service.handle_turn(fail_user, TEXT, second_key)
    check("same text with a new key writes again", count_txns(fail_user) == 2, "count=" + str(count_txns(fail_user)))
    check("the second turn is a different row", twice.get("txn_id") != txn_id, "got=" + str(twice.get("txn_id")))
    check("the second turn has its own anchor", twice.get("user_message_id") != saved.get("user_message_id"), "got=" + str(twice.get("user_message_id")))

    before_conflict = count_txns(fail_user)
    rows_before = len(messages(fail_user))
    with provider(record_call(999)) as conflict_seen:
        conflict = service.handle_turn(fail_user, "今日 ランチ 999円", second_key)
    check("same key with different text conflicts", conflict.get("ok") is False and conflict.get("error") == "conflict", "got=" + str(conflict))
    check("conflict writes nothing", count_txns(fail_user) == before_conflict and len(messages(fail_user)) == rows_before, "txns=" + str(count_txns(fail_user)))
    check("conflict calls no model", conflict_seen["calls"] == 0, "calls=" + str(conflict_seen["calls"]))

    with provider(record_call(999)):
        forged_amount = service.handle_turn(gate_user, TEXT, turn_key(11))
    check("a made-up amount writes nothing", count_txns(gate_user) == 0, "count=" + str(count_txns(gate_user)))
    gate_reply = [r for r in messages(gate_user) if r["role"] == "assistant"]
    check("a made-up amount answers once", len(gate_reply) == 1 and bool(gate_reply[0]["body"]), "rows=" + str(len(gate_reply)))

    with provider(record_call(850)):
        future = service.handle_turn(gate_user, "来月 ランチ 850円", turn_key(12))
    check("an unusable date writes nothing", count_txns(gate_user) == 0, "count=" + str(count_txns(gate_user)))
    check("an unusable date is answered without a save", future.get("ok") is True and future.get("txn_id") is None and bool(future.get("reply_message_id")), "got=" + str(future))

    with provider(record_call(850)):
        missing = service.handle_turn(gate_user, "ランチ食べた", turn_key(13))
    check("a missing amount writes nothing", count_txns(gate_user) == 0, "count=" + str(count_txns(gate_user)))
    missing_reply = [r for r in messages(gate_user) if r["role"] == "assistant"][-1]["body"]
    check("a missing amount asks for the amount", "金額" in missing_reply, "body=" + str(missing_reply))

    with provider(record_call(1200, kind="income", source="給料")):
        income = service.handle_turn(gate_user, "今日 給料 1200円", turn_key(14))
    check("income saves in the same turn", income.get("ok") is True and income.get("type") == "saved", "got=" + str(income))
    income_row = txn_rows(gate_user)[-1]
    check("income keeps its kind and amount", income_row["kind"] == "income" and int(income_row["amount"]) == 1200, "row=" + str(income_row))

    with provider(record_call(850)):
        roll_key = turn_key(21)
        original_insert = service.insert_reply

        def boom(cur, user_id, body, payload):
            raise RuntimeError("reply insert failed")

        service.insert_reply = boom
        raised = False
        try:
            service.handle_turn(roll_user, TEXT, roll_key)
        except RuntimeError:
            raised = True
        finally:
            service.insert_reply = original_insert
    check("a failure after the ledger insert raises", raised is True, "raised=" + str(raised))
    check("the rollback leaves no transaction", count_txns(roll_user) == 0, "count=" + str(count_txns(roll_user)))
    check("the rollback leaves no reply row", len([r for r in messages(roll_user) if r["role"] == "assistant"]) == 0, "rows=" + str(len(messages(roll_user))))
    check("the rollback leaves the anchor not done", turn_payload(roll_user, roll_key).get("state") != "done", "payload=" + str(turn_payload(roll_user, roll_key)))
    with provider(record_call(850)):
        recovered = service.handle_turn(roll_user, TEXT, roll_key)
    check("the same key completes after a rollback", recovered.get("ok") is True and count_txns(roll_user) == 1, "got=" + str(recovered))

    race_key = turn_key(31)
    results = []
    lock = threading.Lock()

    def race():
        with provider(record_call(850)):
            outcome = service.handle_turn(race_user, TEXT, race_key)
        with lock:
            results.append(outcome)

    threads = [threading.Thread(target=race) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    check("concurrent same-key attempts write one transaction", count_txns(race_user) == 1, "count=" + str(count_txns(race_user)))
    check("concurrent same-key attempts keep one anchor and one reply", len(messages(race_user)) == 2, "rows=" + str(len(messages(race_user))))
    check("both concurrent attempts answer", all(item.get("ok") is True for item in results), "got=" + str(results))
    check("both concurrent attempts share one reply", len({item.get("reply_message_id") for item in results}) == 1, "got=" + str(results))

    iso_key = turn_key(41)
    with provider(record_call(850)):
        owner_turn = service.handle_turn(iso_user, TEXT, iso_key)
    check("the owner's turn saves", owner_turn.get("ok") is True, "got=" + str(owner_turn))
    legacy = make_legacy_proposal(iso_user, 850, "二重送信テスト")
    forged = service.confirm(iso_user, legacy, {"amount": "", "date": "", "category_code": ""})
    check("a forged legacy confirm reports no save", not forged, "got=" + str(forged))
    forged_override = service.confirm(iso_user, legacy, {"amount": "1", "date": "2020-01-01", "category_code": "food"})
    check("a forged legacy confirm with overrides reports no save", not forged_override, "got=" + str(forged_override))
    check("a forged legacy confirm writes nothing", count_txns(iso_user) == 1, "count=" + str(count_txns(iso_user)))
    legacy_payload = payload_of([r for r in messages(iso_user) if r["message_id"] == legacy][0]["payload"])
    check("a forged legacy confirm leaves the card pending", legacy_payload.get("type") == "proposal" and legacy_payload.get("status") == "pending", "payload=" + str(legacy_payload))

    other = make_user("other")
    users.append(other)
    foreign = service.confirm(other, legacy, {})
    check("another user cannot confirm the card", not foreign, "got=" + str(foreign))
    with provider(record_call(850, source="他人")):
        foreign_turn = service.handle_turn(other, TEXT, iso_key)
    check("a shared key does not replay another user's turn", foreign_turn.get("user_message_id") != owner_turn.get("user_message_id"), "got=" + str(foreign_turn))
    check("a shared key writes the other user's own row", count_txns(other) == 1 and count_txns(iso_user) == 1, "counts=" + str(count_txns(other)) + "/" + str(count_txns(iso_user)))
    check("undo ignores another user's transaction", service.undo_transaction(other, owner_turn.get("txn_id")) == "ignored", "guard")

    old_txn = make_txn(edge_user, 1000, "古い記録", "NOW() - INTERVAL 25 HOUR")
    old_result = service.undo_transaction(edge_user, old_txn)
    check("old undo is refused", old_result == "expired", "got=" + str(old_result))
    check("old row keeps deleted_at NULL", txn_row(old_txn)["deleted_at"] is None)
    check("old undo appends one refusal message", count_refusals(edge_user) == 1, "count=" + str(count_refusals(edge_user)))

    fresh_txn = make_txn(edge_user, 1200, "新しい記録", "NOW()")
    fresh_result = service.undo_transaction(edge_user, fresh_txn)
    check("fresh undo is applied", fresh_result == "undone", "got=" + str(fresh_result))
    check("fresh row gets deleted_at", txn_row(fresh_txn)["deleted_at"] is not None)
    check("fresh undo adds no refusal", count_refusals(edge_user) == 1, "count=" + str(count_refusals(edge_user)))
    again = service.undo_transaction(edge_user, fresh_txn)
    check("second undo is ignored", again == "ignored", "got=" + str(again))
    check("second undo adds no refusal", count_refusals(edge_user) == 1, "count=" + str(count_refusals(edge_user)))

    route_user = make_user("route")
    users.append(route_user)
    stray_user = make_user("stray")
    users.append(stray_user)
    db.execute(
        "INSERT INTO chat_message (user_id, role, body) VALUES (%s, 'user', %s)",
        (stray_user, "よそのユーザーの発言"),
    )
    route_key = turn_key(51)
    with provider(record_call(850)):
        response = send_json(route_user, TEXT, route_key)
    payload = body_of(response)
    check("send route answers ok", response.status_code == 200 and payload.get("ok") is True, "got=" + str(response.status_code) + " " + str(payload.get("ok")))
    check("send route reports the saved type", payload.get("type") == "saved" and payload.get("error") is None, "got=" + str(payload.get("type")))
    check("send route returns both row ids", bool(payload.get("user_message_id")) and bool(payload.get("reply_message_id")), "got=" + str(payload.get("user_message_id")) + "/" + str(payload.get("reply_message_id")))
    check("send route returns the key for retry", payload.get("turn_key") == route_key and payload.get("retryable") is False, "got=" + str(payload.get("turn_key")))
    html = payload.get("html") or ""
    check("send route renders the user bubble", TEXT in html, "html=" + html[:200])
    check("send route renders the saved card", "記録しました" in html and "850" in html, "html=" + html[:200])
    check("send route renders only the owned rows", html.count('class="msg me"') == 1 and html.count('class="msg bot') == 1, "html=" + html[:300])
    check("send route leaves other users' rows out", "よそのユーザーの発言" not in html, "html=" + html[:300])

    with provider(ai.AIError("http_500", "no model on replay")):
        replay_response = send_json(route_user, TEXT, route_key)
    replay_payload = body_of(replay_response)
    check("send route replays the same ids", replay_payload.get("user_message_id") == payload.get("user_message_id") and replay_payload.get("reply_message_id") == payload.get("reply_message_id"), "got=" + str(replay_payload.get("reply_message_id")))
    check("send route replay stays ok", replay_response.status_code == 200 and replay_payload.get("ok") is True, "got=" + str(replay_response.status_code))

    conflict_response = send_json(route_user, "今日 ランチ 999円", route_key)
    check("send route answers 409 on conflict", conflict_response.status_code == 409, "got=" + str(conflict_response.status_code))
    check("conflict response writes nothing", count_txns(route_user) == 1, "count=" + str(count_txns(route_user)))

    failure_key = turn_key(52)
    with provider(ai.AIError("http_500", "raw provider secret")):
        failure_response = send_json(route_user, "今日 コーヒー 300円", failure_key)
    failure_payload = body_of(failure_response)
    check("send route reports a retryable provider failure", failure_payload.get("ok") is False and failure_payload.get("error") == "provider" and failure_payload.get("retryable") is True, "got=" + str(failure_payload.get("error")))
    check("failure response hides provider details", "secret" not in json.dumps(failure_payload, ensure_ascii=False), "got=" + str(failure_payload))
    check("failure response has no reply id", failure_payload.get("reply_message_id") is None, "got=" + str(failure_payload.get("reply_message_id")))
    check("failure response keeps the user bubble", "コーヒー 300円" in (failure_payload.get("html") or ""), "html=" + str(failure_payload.get("html"))[:200])

    page = routes.chat_page(FakeRequest(route_user, "tok"))
    context = page.context
    check("chat page hands a fresh turn key", service.valid_turn_key(context.get("turn_key")), "got=" + str(context.get("turn_key")))
    check("chat page keeps a brand new key apart from used keys", context.get("turn_key") not in (route_key, failure_key, turn_key(54)), "got=" + str(context.get("turn_key")))
    check("chat page recovers the failed draft", (context.get("draft") or {}).get("text") == "今日 コーヒー 300円", "got=" + str(context.get("draft")))
    check("chat page recovers the failed key", (context.get("draft") or {}).get("key") == failure_key, "got=" + str(context.get("draft")))

    no_session = send_json(None, TEXT, turn_key(53))
    check("send route needs a session", no_session.status_code == 401, "got=" + str(no_session.status_code))
    bad_csrf = False
    try:
        routes.chat_send_json(FakeRequest(route_user, None), message=TEXT, turn_key="", csrf_token="")
    except HTTPException as exc:
        bad_csrf = exc.status_code == 403
    check("send route rejects a bad csrf token", bad_csrf, "guard")
    form_csrf = False
    try:
        routes.chat_send(FakeRequest(route_user, None), message=TEXT, turn_key="", csrf_token="")
    except HTTPException as exc:
        form_csrf = exc.status_code == 403
    check("form route rejects a bad csrf token", form_csrf, "guard")

    form_response = send_form(route_user, "昨日 ランチ 1000円", turn_key(54))
    check("form route redirects to chat", isinstance(form_response, RedirectResponse) and form_response.status_code == 303 and form_response.headers["location"] == "/chat", "got=" + str(getattr(form_response, "status_code", "")))
    no_session_form = send_form(None, TEXT, "")
    check("form route sends a stranger to login", isinstance(no_session_form, RedirectResponse) and no_session_form.headers["location"] == "/login", "got=" + str(getattr(no_session_form, "headers", "")))

    with provider(record_call(500, source="タクシー")):
        send_json(route_user, "今日 タクシー 500円", turn_key(55))

    page = routes.chat_page(FakeRequest(route_user, "tok"))
    check("chat page drops an older failure after a newer send", page.context.get("draft") is None, "got=" + str(page.context.get("draft")))

    no_page = routes.chat_page(FakeRequest(None, None))
    check("chat page sends a stranger to login", isinstance(no_page, RedirectResponse) and no_page.headers["location"] == "/login", "got=" + str(getattr(no_page, "status_code", "")))
finally:
    for user_id in users:
        for table in ("chat_message", "transactions", "memory_fact", "ai_usage"):
            db.execute("DELETE FROM " + table + " WHERE user_id = %s", (user_id,))
        db.execute("DELETE FROM users WHERE user_id = %s", (user_id,))
    left = db.fetch_one("SELECT COUNT(*) AS n FROM users WHERE user_id IN (" + ",".join(["%s"] * len(users)) + ")", tuple(users))
    print("cleanup: users left=" + str(int(left["n"])))

total = passed + len(failed)
print()
print("SCORE " + str(passed) + "/" + str(total))
'''


class ConfirmTests(unittest.TestCase):
    def test_confirm_flow(self):
        global passed, failed
        passed = 0
        failed = []
        exec(CONFIRM_SCRIPT, globals())
        self.assertEqual(failed, [], str(failed))
