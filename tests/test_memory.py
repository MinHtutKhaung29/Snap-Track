import json
import os
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from app.chat import service
from app.chat import tools
from app.shared import ai
from app.shared import db

passed = 0
failed = []


def check(label, ok, detail=""):
    global passed
    passed += 1 if ok else 0
    print(("PASS " if ok else "FAIL ") + label + ("  " + detail if detail else ""))
    if not ok:
        failed.append(label + "  " + detail)


def make_user(tag):
    email = "memory-" + tag + "-" + str(int(time.time() * 1000)) + "@example.invalid"
    return db.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
        ("memory " + tag, email, "x"),
    )


def rejects(name, args):
    try:
        tools.validate(name, args)
    except tools.ToolError as exc:
        return not str(exc).startswith("unknown tool")
    return False


def facts(user_id):
    return db.fetch_all(
        "SELECT topic, value FROM memory_fact WHERE user_id = %s ORDER BY topic", (user_id,)
    )


def last_assistant(user_id):
    row = db.fetch_one(
        "SELECT body, payload FROM chat_message WHERE user_id = %s AND role = 'assistant' "
        "ORDER BY message_id DESC LIMIT 1",
        (user_id,),
    )
    if not row:
        return None, None
    payload = row["payload"]
    if isinstance(payload, str):
        payload = json.loads(payload)
    return row["body"], payload


def turn(user_id, text, call):
    original = ai.generate
    ai.generate = lambda system, contents, defs=None, timeout=60: {"calls": [call], "text": ""}
    try:
        return service.handle_turn(user_id, text)
    finally:
        ai.generate = original


check("unknown topic 給料日 is rejected", rejects("save_fact", {"topic": "給料日", "value": "25"}))
check("blank fact value is rejected", rejects("save_fact", {"topic": "salary_day", "value": "   "}))
check("control character in value is rejected", rejects("save_fact", {"topic": "salary_day", "value": "2\u00075"}))
check("value longer than 64 is rejected", rejects("save_fact", {"topic": "currency", "value": "あ" * 65}))
check("extra argument is rejected", rejects("save_fact", {"topic": "currency", "value": "円", "x": 1}))

day = tools.validate("save_fact", {"topic": "salary_day", "value": "25日"})
check("day value 25日 normalises to 25", day.get("value") == "25", "got=" + str(day.get("value")))
check("day value 0 is rejected", rejects("save_fact", {"topic": "salary_day", "value": "0"}))
check("day value 32 is rejected", rejects("save_fact", {"topic": "salary_day", "value": "32"}))
check("currency is stored as given", tools.validate("save_fact", {"topic": "currency", "value": "日本円"})["value"] == "日本円")

check("empty keyword is rejected", rejects("search_history", {"keyword": "  "}))
check("backwards range is rejected", rejects("search_history", {"keyword": "コンビニ", "from": "2026-11-20", "to": "2026-11-01"}))
check("invalid date is rejected", rejects("search_history", {"keyword": "コンビニ", "from": "2026-13-01"}))
check("keyword only is accepted", tools.validate("search_history", {"keyword": "コンビニ"})["from"] is None)
check("keyword is trimmed", tools.validate("search_history", {"keyword": "  コンビニ "})["keyword"] == "コンビニ")
check("no confirmation card for save_fact", tools.needs_confirmation("save_fact", {"topic": "currency", "value": "円"}, "円でお願い") is None)
check("no confirmation card for search_history", tools.needs_confirmation("search_history", {"keyword": "コンビニ"}, "先月なんて言ったっけ?") is None)

user_a = make_user("a")
user_b = make_user("b")
try:
    saved = tools.execute("save_fact", tools.validate("save_fact", {"topic": "salary_day", "value": "25"}), user_a)
    check("first save writes one fact", len(facts(user_a)) == 1, "rows=" + str(facts(user_a)))
    tools.execute("save_fact", tools.validate("save_fact", {"topic": "salary_day", "value": "31"}), user_a)
    rows = facts(user_a)
    check("second save updates the same topic", len(rows) == 1 and rows[0]["value"] == "31", "rows=" + str(rows))

    tools.execute("save_fact", tools.validate("save_fact", {"topic": "salary_day", "value": "20"}), user_b)
    check("facts are per user", facts(user_b)[0]["value"] == "20", "rows=" + str(facts(user_b)))

    db.execute(
        "INSERT INTO chat_message (user_id, role, body) VALUES (%s, 'user', %s)",
        (user_a, "コンビニでお茶 150円"),
    )
    db.execute(
        "INSERT INTO chat_message (user_id, role, body) VALUES (%s, 'user', %s)",
        (user_b, "コンビニ 秘密の話"),
    )
    db.execute(
        "INSERT INTO chat_message (user_id, role, body) VALUES (%s, 'user', %s)",
        (user_a, "タクシー 50%引き"),
    )
    category = tools.category_for("expense", "food")
    live_txn = db.execute(
        "INSERT INTO transactions (user_id, kind, amount, txn_date, category_id, source, source_kind) "
        "VALUES (%s, 'expense', 648, %s, %s, %s, 'chat')",
        (user_a, tools.today_jst(), category["category_id"], "コンビニ"),
    )
    db.execute(
        "INSERT INTO transactions (user_id, kind, amount, txn_date, category_id, source, source_kind, deleted_at) "
        "VALUES (%s, 'expense', 999, %s, %s, %s, 'chat', NOW())",
        (user_a, tools.today_jst(), category["category_id"], "コンビニ 古い"),
    )

    found = tools.execute("search_history", tools.validate("search_history", {"keyword": "コンビニ"}), user_a)
    bodies = " ".join(row["body"] for row in found["messages"])
    check("search reads own messages", "コンビニでお茶" in bodies, "bodies=" + bodies)
    check("bot echo lines stay out of history", "記録しました" not in bodies, "bodies=" + bodies)
    check("search hides other users' messages", "秘密" not in bodies, "bodies=" + bodies)
    check("search reads matching transactions", [t["txn_id"] for t in found["transactions"]] == [live_txn], "got=" + str(found["transactions"]))
    check("soft-deleted transaction is not returned", all(t["txn_id"] != 0 for t in found["transactions"]))
    db.execute(
        "INSERT INTO chat_message (user_id, role, body) VALUES (%s, 'assistant', %s)",
        (user_a, "記録しました: コンビニ ¥648"),
    )
    wildcard = tools.execute("search_history", tools.validate("search_history", {"keyword": "%"}), user_a)
    wildcard_bodies = " ".join(row["body"] for row in wildcard["messages"])
    check("percent is literal, not a wildcard", "タクシー" in wildcard_bodies and "コンビニでお茶" not in wildcard_bodies, "bodies=" + wildcard_bodies)

    result = turn(user_a, "私の給料日は25日です", {"name": "save_fact", "args": {"topic": "salary_day", "value": "25"}})
    body, payload = last_assistant(user_a)
    check("save_fact turn succeeds", result.get("ok") is True and result.get("type") == "text", "got=" + str(result))
    check("save_fact turn writes the fact", any(row["topic"] == "salary_day" and row["value"] == "25" for row in facts(user_a)), "rows=" + str(facts(user_a)))
    check("save_fact turn shows no confirm card", (payload or {}).get("type") == "text", "payload=" + str(payload))
    check("reply names what was remembered", "給料日" in (body or ""), "body=" + str(body))

    prompt = service.system_prompt(user_a)
    check("remembered fact rides in the prompt", "給料日: 25" in prompt, "prompt=" + prompt[:200])

    result = turn(user_a, "先月なんて言ったっけ?", {"name": "search_history", "args": {"keyword": "コンビニ"}})
    body, payload = last_assistant(user_a)
    check("search_history turn succeeds", result.get("ok") is True, "got=" + str(result))
    check("search answer is plain text, not a money card", (payload or {}).get("type") == "text", "payload=" + str(payload))
    check("search answer names the keyword", "コンビニ" in (body or ""), "body=" + str(body))
finally:
    for user_id in (user_a, user_b):
        db.execute("DELETE FROM memory_fact WHERE user_id = %s", (user_id,))
        db.execute("DELETE FROM chat_message WHERE user_id = %s", (user_id,))
        db.execute("DELETE FROM transactions WHERE user_id = %s", (user_id,))
        db.execute("DELETE FROM ai_usage WHERE user_id = %s", (user_id,))
        db.execute("DELETE FROM users WHERE user_id = %s", (user_id,))

total = passed + len(failed)
print()
print("SCORE " + str(passed) + "/" + str(total))
sys.exit(0 if not failed else 1)
