import json
import os
import sys
import time
import unittest
from contextlib import contextmanager
from types import SimpleNamespace

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from app.chat import routes, service, tools
from app.commitments import store as commitment_store
from app.main import app as main_app
from app.shared import ai, db
from app.shared.format import jp_date


def make_user(tag):
    email = "corr-" + tag + "-" + str(int(time.time() * 1000000)) + "@example.invalid"
    return db.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
        ("corr " + tag, email, "x"),
    )


def cleanup_users(user_ids):
    for user_id in user_ids:
        for table in ("chat_message", "transactions", "commitments", "receipts", "memory_fact", "ai_usage"):
            db.execute("DELETE FROM " + table + " WHERE user_id = %s", (user_id,))
        db.execute("DELETE FROM users WHERE user_id = %s", (user_id,))


def turn_key(number):
    return "%032x" % number


def record_call(amount, kind="expense", day=None, source="ランチ", category_code=None):
    category = category_code or ("food" if kind == "expense" else "salary")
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


def correct_call(fields, **kwargs):
    args = {"fields": list(fields)}
    args.update(kwargs)
    return {
        "calls": [
            {
                "name": "correct_expense",
                "args": args,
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


def body_of(response):
    return json.loads(response.body.decode("utf-8"))


def payload_of(value):
    if not value:
        return {}
    return json.loads(value) if isinstance(value, str) else value


def count_txns(user_id):
    row = db.fetch_one("SELECT COUNT(*) AS n FROM transactions WHERE user_id = %s", (user_id,))
    return int(row["n"])


def txn_row(txn_id):
    return db.fetch_one(
        "SELECT t.txn_id, t.user_id, t.kind, t.amount, t.txn_date, t.category_id, t.source, "
        "t.memo, t.receipt_id, t.commitment_id, t.source_kind, t.deleted_at, t.created_at, "
        "c.code AS category_code, c.category_name "
        "FROM transactions t JOIN categories c ON c.category_id = t.category_id "
        "WHERE t.txn_id = %s",
        (txn_id,),
    )


def message_row(message_id):
    row = db.fetch_one(
        "SELECT message_id, user_id, role, body, payload, created_at FROM chat_message WHERE message_id = %s",
        (message_id,),
    )
    if row is not None:
        row["payload"] = payload_of(row["payload"])
    return row


def saved_card_count(user_id):
    row = db.fetch_one(
        "SELECT COUNT(*) AS n FROM chat_message WHERE user_id = %s AND role = 'assistant' "
        "AND JSON_UNQUOTE(JSON_EXTRACT(payload, '$.type')) = 'saved'",
        (user_id,),
    )
    return int(row["n"])


class CorrectionTest(unittest.TestCase):
    def setUp(self):
        self.users = []
        self.seq = 1

    def tearDown(self):
        cleanup_users(self.users)

    def new_user(self, tag):
        uid = make_user(tag)
        self.users.append(uid)
        return uid

    def next_key(self):
        key = turn_key(self.seq)
        self.seq += 1
        return key

    def save_initial_expense(self, uid, amount=850, source="ランチ", category_code="food"):
        with provider(record_call(amount, source=source, category_code=category_code)):
            saved = service.handle_turn(uid, "今日 " + source + " " + str(amount) + "円", self.next_key())
        self.assertTrue(saved.get("ok"))
        self.assertEqual(saved.get("type"), "saved")
        return saved

    def test_single_field_patches(self):
        uid = self.new_user("single")
        saved = self.save_initial_expense(uid, amount=850, source="ランチ", category_code="food")
        card_id = saved["reply_message_id"]
        txn_id = saved["txn_id"]
        before = txn_row(txn_id)

        with provider(correct_call(["amount"], amount=900)):
            res = service.handle_turn(uid, "金額が違う、900円に直して", self.next_key())
        self.assertTrue(res["ok"])
        self.assertEqual(res["type"], "text")
        self.assertEqual(res["refresh_message_id"], card_id)
        self.assertEqual(res["txn_id"], txn_id)
        self.assertEqual(count_txns(uid), 1)
        self.assertEqual(saved_card_count(uid), 1)
        after_amt = txn_row(txn_id)
        self.assertEqual(int(after_amt["amount"]), 900)
        self.assertEqual(after_amt["source"], "ランチ")
        self.assertEqual(after_amt["category_code"], "food")
        self.assertEqual(after_amt["kind"], before["kind"])
        self.assertEqual(after_amt["txn_date"], before["txn_date"])
        self.assertEqual(after_amt["receipt_id"], before["receipt_id"])
        self.assertEqual(after_amt["created_at"], before["created_at"])
        card = message_row(card_id)
        self.assertEqual(card["payload"]["type"], "saved")
        self.assertEqual(card["payload"]["txn"]["amount"], 900)
        self.assertIn("900", card["body"])
        ack = message_row(res["reply_message_id"])
        self.assertEqual(ack["body"], "記録を直しました。")
        self.assertEqual(ack["payload"], {"type": "text"})

        with provider(correct_call(["source"], source="スタバ")):
            res_shop = service.handle_turn(uid, "店名が間違い、スタバに変更", self.next_key())
        self.assertTrue(res_shop["ok"])
        self.assertEqual(res_shop["refresh_message_id"], card_id)
        self.assertEqual(count_txns(uid), 1)
        after_shop = txn_row(txn_id)
        self.assertEqual(int(after_shop["amount"]), 900)
        self.assertEqual(after_shop["source"], "スタバ")
        self.assertEqual(after_shop["category_code"], "food")
        self.assertEqual(message_row(card_id)["payload"]["txn"]["source"], "スタバ")

        with provider(correct_call(["category_code"], category_code="daily")):
            res_cat = service.handle_turn(uid, "カテゴリを日用品に変更して", self.next_key())
        self.assertTrue(res_cat["ok"])
        self.assertEqual(res_cat["refresh_message_id"], card_id)
        self.assertEqual(count_txns(uid), 1)
        after_cat = txn_row(txn_id)
        self.assertEqual(int(after_cat["amount"]), 900)
        self.assertEqual(after_cat["source"], "スタバ")
        self.assertEqual(after_cat["category_code"], "daily")
        self.assertEqual(message_row(card_id)["payload"]["txn"]["category"], "日用品")

    def test_two_named_fields_patch_both(self):
        uid = self.new_user("two")
        saved = self.save_initial_expense(uid, amount=850, source="ランチ", category_code="food")
        card_id = saved["reply_message_id"]
        txn_id = saved["txn_id"]

        with provider(correct_call(["amount", "source"], amount=1200, source="カフェ")):
            res = service.handle_turn(uid, "金額とお店が違う、1200円とカフェに直して", self.next_key())
        self.assertTrue(res["ok"])
        self.assertEqual(res["refresh_message_id"], card_id)
        self.assertEqual(count_txns(uid), 1)
        row = txn_row(txn_id)
        self.assertEqual(int(row["amount"]), 1200)
        self.assertEqual(row["source"], "カフェ")
        self.assertEqual(row["category_code"], "food")
        card = message_row(card_id)
        self.assertEqual(card["payload"]["txn"]["amount"], 1200)
        self.assertEqual(card["payload"]["txn"]["source"], "カフェ")

    def test_missing_value_asks_one_question_no_write(self):
        uid = self.new_user("missing")
        saved = self.save_initial_expense(uid, amount=850, source="ランチ", category_code="food")
        txn_id = saved["txn_id"]

        with provider(correct_call(["amount", "source"], source="スタバ")):
            res = service.handle_turn(uid, "金額と店名が違う、店名はスタバ", self.next_key())
        self.assertTrue(res["ok"])
        self.assertEqual(res["type"], "text")
        self.assertIsNone(res.get("refresh_message_id"))
        self.assertEqual(count_txns(uid), 1)
        row = txn_row(txn_id)
        self.assertEqual(int(row["amount"]), 850)
        self.assertEqual(row["source"], "ランチ")
        reply = message_row(res["reply_message_id"])
        self.assertIn("金額", reply["body"])

        with provider(record_call(850, source="ランチ")):
            fallback = service.handle_turn(uid, "金額が違う", self.next_key())
        self.assertTrue(fallback["ok"])
        self.assertIsNone(fallback.get("refresh_message_id"))
        self.assertEqual(count_txns(uid), 1)
        self.assertIn("金額", message_row(fallback["reply_message_id"])["body"])

        en_uid = self.new_user("missing_en")
        self.save_initial_expense(en_uid, amount=850, source="ランチ", category_code="food")
        with provider(record_call(900, source="ランチ")):
            en_fallback = service.handle_turn(en_uid, "wrong amount 900", self.next_key())
        self.assertTrue(en_fallback["ok"])
        self.assertIsNone(en_fallback.get("refresh_message_id"))
        self.assertEqual(count_txns(en_uid), 1)

    def test_old_amount_echoed_refused(self):
        uid = self.new_user("same")
        saved = self.save_initial_expense(uid, amount=850, source="ランチ", category_code="food")
        txn_id = saved["txn_id"]

        with provider(correct_call(["amount"], amount=850)):
            res = service.handle_turn(uid, "金額を850円に直して", self.next_key())
        self.assertTrue(res["ok"])
        self.assertEqual(res["type"], "error")
        self.assertIsNone(res.get("refresh_message_id"))
        self.assertEqual(count_txns(uid), 1)
        self.assertEqual(int(txn_row(txn_id)["amount"]), 850)

    def test_model_invented_amount_refused(self):
        uid = self.new_user("invented")
        saved = self.save_initial_expense(uid, amount=850, source="ランチ", category_code="food")
        txn_id = saved["txn_id"]

        with provider(correct_call(["amount"], amount=999)):
            res = service.handle_turn(uid, "金額が違う、900円にして", self.next_key())
        self.assertTrue(res["ok"])
        self.assertEqual(res["type"], "error")
        self.assertIsNone(res.get("refresh_message_id"))
        self.assertEqual(count_txns(uid), 1)
        self.assertEqual(int(txn_row(txn_id)["amount"]), 850)

        with provider(correct_call(["amount"], amount=999)):
            res_no_num = service.handle_turn(uid, "金額が違う", self.next_key())
        self.assertTrue(res_no_num["ok"])
        self.assertEqual(res_no_num["type"], "error")
        self.assertIsNone(res_no_num.get("refresh_message_id"))
        self.assertEqual(int(txn_row(txn_id)["amount"]), 850)

    def test_undone_commitment_old_and_foreign_refused(self):
        uid = self.new_user("undone")
        saved_old = self.save_initial_expense(uid, amount=500, source="古い", category_code="food")
        saved = self.save_initial_expense(uid, amount=850, source="ランチ", category_code="food")
        self.assertEqual(service.undo_transaction(uid, saved["txn_id"]), "undone")

        with provider(correct_call(["amount"], amount=900)):
            res_undone = service.handle_turn(uid, "金額を900円に直して", self.next_key())
        self.assertTrue(res_undone["ok"])
        self.assertIsNone(res_undone.get("refresh_message_id"))
        self.assertEqual(message_row(res_undone["reply_message_id"])["body"], "直せる記録が見つかりませんでした。")
        self.assertEqual(int(txn_row(saved_old["txn_id"])["amount"]), 500)

        cmt_user = self.new_user("cmt")
        self.save_initial_expense(cmt_user, amount=400, source="前の支出", category_code="food")
        category = tools.category_for("expense", "utility")
        with db.cursor(commit=True) as cur:
            created = commitment_store.create_commitment(
                cur,
                cmt_user,
                {
                    "kind": "bill",
                    "title": "電気代",
                    "amount": 6000,
                    "total_amount": None,
                    "months": None,
                    "due_day": tools.today_jst().day,
                    "start_date": tools.today_jst(),
                    "category_id": category["category_id"],
                    "category_name": category["category_name"],
                },
            )
            paid = commitment_store.mark_paid(
                cur,
                cmt_user,
                created["id"],
                created["next_due_date"],
                0,
                "chat",
            )
            service.insert_reply(
                cur,
                cmt_user,
                "支払いを記録しました: " + service.describe(paid),
                {"type": "saved", "txn": paid},
            )

        with provider(correct_call(["amount"], amount=7000)):
            res_cmt = service.handle_turn(cmt_user, "金額を7000円に直して", self.next_key())
        self.assertTrue(res_cmt["ok"])
        self.assertIsNone(res_cmt.get("refresh_message_id"))
        self.assertEqual(message_row(res_cmt["reply_message_id"])["body"], "直せる記録が見つかりませんでした。")
        self.assertEqual(int(txn_row(paid["txn_id"])["amount"]), 6000)

        old_user = self.new_user("old24h")
        old_saved = self.save_initial_expense(old_user, amount=850, source="ランチ", category_code="food")
        db.execute(
            "UPDATE transactions SET created_at = NOW() - INTERVAL 25 HOUR WHERE txn_id = %s",
            (old_saved["txn_id"],),
        )
        with provider(correct_call(["amount"], amount=900)):
            res_old = service.handle_turn(old_user, "金額を900円に直して", self.next_key())
        self.assertTrue(res_old["ok"])
        self.assertIsNone(res_old.get("refresh_message_id"))
        self.assertEqual(message_row(res_old["reply_message_id"])["body"], "直せる記録が見つかりませんでした。")
        self.assertEqual(int(txn_row(old_saved["txn_id"])["amount"]), 850)

        owner = self.new_user("owner")
        foreign = self.new_user("foreign")
        owner_saved = self.save_initial_expense(owner, amount=850, source="本人", category_code="food")
        with provider(correct_call(["amount"], amount=900)):
            res_foreign = service.handle_turn(foreign, "金額を900円に直して", self.next_key())
        self.assertTrue(res_foreign["ok"])
        self.assertIsNone(res_foreign.get("refresh_message_id"))
        self.assertEqual(message_row(res_foreign["reply_message_id"])["body"], "直せる記録が見つかりませんでした。")
        self.assertEqual(int(txn_row(owner_saved["txn_id"])["amount"]), 850)

    def test_retry_and_reload_stability(self):
        uid = self.new_user("retry")
        saved = self.save_initial_expense(uid, amount=850, source="ランチ", category_code="food")
        card_id = saved["reply_message_id"]
        txn_id = saved["txn_id"]

        corr_key = self.next_key()
        with provider(correct_call(["amount"], amount=950)):
            first_resp = send_json(uid, "金額が違う、950円に直して", corr_key)
        self.assertEqual(first_resp.status_code, 200)
        first = body_of(first_resp)
        self.assertTrue(first["ok"])
        self.assertEqual(first["refresh_message_id"], card_id)
        self.assertIn('data-message-id="' + str(card_id) + '"', first["html"])
        self.assertIn("950", first["html"])
        self.assertIn("記録を直しました。", first["html"])
        self.assertEqual(count_txns(uid), 1)
        self.assertEqual(saved_card_count(uid), 1)

        with provider(ai.AIError("http_500", "no model on replay")) as replay_seen:
            replay_resp = send_json(uid, "金額が違う、950円に直して", corr_key)
        self.assertEqual(replay_seen["calls"], 0)
        self.assertEqual(replay_resp.status_code, 200)
        replay = body_of(replay_resp)
        self.assertTrue(replay["ok"])
        self.assertEqual(replay["refresh_message_id"], card_id)
        self.assertEqual(replay["reply_message_id"], first["reply_message_id"])
        self.assertIn('data-message-id="' + str(card_id) + '"', replay["html"])
        self.assertIn("950", replay["html"])
        self.assertIn("記録を直しました。", replay["html"])
        self.assertEqual(count_txns(uid), 1)
        self.assertEqual(saved_card_count(uid), 1)

        page = routes.chat_page(FakeRequest(uid, "tok"))
        cards = [m for m in page.context["messages"] if (m.get("payload") or {}).get("type") == "saved"]
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0]["message_id"], card_id)
        self.assertEqual(cards[0]["payload"]["txn"]["txn_id"], txn_id)
        self.assertEqual(cards[0]["payload"]["txn"]["amount"], 950)

    def test_tool_validation_rejects_extra_and_invalid_inputs(self):
        with self.assertRaises(tools.ToolError):
            tools.validate("correct_expense", {"fields": []})
        with self.assertRaises(tools.ToolError):
            tools.validate("correct_expense", {"fields": ["amount", "amount"], "amount": 500})
        with self.assertRaises(tools.ToolError):
            tools.validate("correct_expense", {"fields": ["amount"], "amount": 500, "source": "余分"})
        with self.assertRaises(tools.ToolError):
            tools.validate("correct_expense", {"fields": ["amount"], "amount": 500, "txn_id": 1})
        with self.assertRaises(tools.ToolError):
            tools.validate("correct_expense", {"fields": ["source"], "source": "スタバ\n"})
        with self.assertRaises(tools.ToolError):
            tools.validate("correct_expense", {"fields": ["source"], "source": "a" * 121})
        with self.assertRaises(tools.ToolError):
            tools.validate("correct_expense", {"fields": ["category_code"], "category_code": "salary"})
        with self.assertRaises(tools.ToolError):
            tools.validate("correct_expense", {"fields": ["amount"], "amount": 0})
        with self.assertRaises(tools.ToolError):
            tools.validate("correct_expense", {"fields": ["amount"], "amount": 10_000_001})

        ok = tools.validate("correct_expense", {"fields": ["source"], "source": "  スタバ  "})
        self.assertEqual(ok["source"], "スタバ")

    def test_no_tool_correction_text_never_claims_success(self):
        uid = self.new_user("notool")
        saved = self.save_initial_expense(uid, amount=850, source="ランチ", category_code="food")
        card_id = saved["reply_message_id"]
        txn_id = saved["txn_id"]

        with provider({"calls": [], "text": "900円に修正しました。"}):
            res = service.handle_turn(uid, "金額が違う", self.next_key())
        self.assertTrue(res["ok"])
        self.assertEqual(res["type"], "text")
        self.assertIsNone(res.get("refresh_message_id"))
        reply = message_row(res["reply_message_id"])
        self.assertNotIn("修正しました", reply["body"])
        self.assertEqual(reply["body"], "新しい金額を教えてください。")
        self.assertEqual(
            reply["payload"].get("correction_request"),
            {"message_id": card_id, "txn_id": txn_id, "fields": ["amount"]},
        )
        self.assertEqual(count_txns(uid), 1)
        self.assertEqual(int(txn_row(txn_id)["amount"]), 850)

    def test_question_then_answer_patches_same_txn(self):
        uid = self.new_user("qna")
        saved = self.save_initial_expense(uid, amount=850, source="ランチ", category_code="food")
        card_id = saved["reply_message_id"]
        txn_id = saved["txn_id"]

        with provider({"calls": [], "text": "直しました"}):
            ask_amt = service.handle_turn(uid, "金額が違う", self.next_key())
        self.assertEqual(
            message_row(ask_amt["reply_message_id"])["payload"].get("correction_request"),
            {"message_id": card_id, "txn_id": txn_id, "fields": ["amount"]},
        )
        with provider({"calls": [], "text": ""}):
            ans_amt = service.handle_turn(uid, "920円", self.next_key())
        self.assertTrue(ans_amt["ok"])
        self.assertEqual(ans_amt["refresh_message_id"], card_id)
        self.assertEqual(ans_amt["txn_id"], txn_id)
        self.assertEqual(message_row(ans_amt["reply_message_id"])["body"], "記録を直しました。")
        self.assertEqual(count_txns(uid), 1)
        self.assertEqual(int(txn_row(txn_id)["amount"]), 920)
        self.assertEqual(message_row(card_id)["payload"]["txn"]["amount"], 920)

        with provider({"calls": [], "text": ""}):
            ask_cat = service.handle_turn(uid, "カテゴリが違う", self.next_key())
        self.assertEqual(
            message_row(ask_cat["reply_message_id"])["payload"].get("correction_request"),
            {"message_id": card_id, "txn_id": txn_id, "fields": ["category_code"]},
        )
        with provider({"calls": [], "text": ""}):
            ans_cat = service.handle_turn(uid, "日用品", self.next_key())
        self.assertTrue(ans_cat["ok"])
        self.assertEqual(ans_cat["refresh_message_id"], card_id)
        self.assertEqual(count_txns(uid), 1)
        self.assertEqual(txn_row(txn_id)["category_code"], "daily")
        self.assertEqual(message_row(card_id)["payload"]["txn"]["category"], "日用品")

        with provider({"calls": [], "text": ""}):
            ask_src = service.handle_turn(uid, "店名が間違い", self.next_key())
        self.assertEqual(
            message_row(ask_src["reply_message_id"])["payload"].get("correction_request"),
            {"message_id": card_id, "txn_id": txn_id, "fields": ["source"]},
        )
        with provider({"calls": [], "text": ""}):
            ans_src = service.handle_turn(uid, "ドトール", self.next_key())
        self.assertTrue(ans_src["ok"])
        self.assertEqual(ans_src["refresh_message_id"], card_id)
        self.assertEqual(count_txns(uid), 1)
        self.assertEqual(txn_row(txn_id)["source"], "ドトール")
        self.assertEqual(message_row(card_id)["payload"]["txn"]["source"], "ドトール")

    def test_echoing_old_amount_reasks_and_binds_the_answer(self):
        uid = self.new_user("retry-amt")
        saved = self.save_initial_expense(uid, amount=850)
        with provider({"calls": [], "text": ""}):
            service.handle_turn(uid, "金額が違う", self.next_key())
        with provider(record_call(850)):
            rejected = service.handle_turn(uid, "850円", self.next_key())
        self.assertEqual(count_txns(uid), 1)
        self.assertEqual(message_row(rejected["reply_message_id"])["body"], "現在の金額と同じです。新しい金額を教えてください。")
        self.assertEqual(
            message_row(rejected["reply_message_id"])["payload"].get("correction_request"),
            {"message_id": saved["reply_message_id"], "txn_id": saved["txn_id"], "fields": ["amount"]},
        )
        with provider(record_call(920)):
            fixed = service.handle_turn(uid, "920円", self.next_key())
        self.assertTrue(fixed["ok"])
        self.assertEqual(count_txns(uid), 1)
        self.assertEqual(int(txn_row(saved["txn_id"])["amount"]), 920)
        self.assertEqual(fixed["refresh_message_id"], saved["reply_message_id"])

    def test_bare_amount_without_request_still_inserts(self):
        uid = self.new_user("bare")
        first = self.save_initial_expense(uid, amount=850, source="ランチ", category_code="food")

        with provider(record_call(920, source="コーヒー")):
            second = service.handle_turn(uid, "920円", self.next_key())
        self.assertTrue(second["ok"])
        self.assertEqual(second["type"], "saved")
        self.assertIsNone(second.get("refresh_message_id"))
        self.assertNotEqual(second["txn_id"], first["txn_id"])
        self.assertEqual(count_txns(uid), 2)
        self.assertEqual(int(txn_row(first["txn_id"])["amount"]), 850)
        self.assertEqual(int(txn_row(second["txn_id"])["amount"]), 920)

    def test_record_expense_on_followup_patches_same_txn(self):
        uid = self.new_user("followup_save")
        saved = self.save_initial_expense(uid, amount=850, source="ランチ", category_code="food")
        card_id = saved["reply_message_id"]
        txn_id = saved["txn_id"]

        with provider({"calls": [], "text": "新しい金額を教えてください。"}):
            ask = service.handle_turn(uid, "金額が違う", self.next_key())
        self.assertEqual(
            message_row(ask["reply_message_id"])["payload"].get("correction_request"),
            {"message_id": card_id, "txn_id": txn_id, "fields": ["amount"]},
        )

        with provider(record_call(900, source="ランチ")):
            ans = service.handle_turn(uid, "900円", self.next_key())
        self.assertTrue(ans["ok"])
        self.assertEqual(ans["type"], "text")
        self.assertEqual(ans["refresh_message_id"], card_id)
        self.assertEqual(ans["txn_id"], txn_id)
        self.assertEqual(message_row(ans["reply_message_id"])["body"], "記録を直しました。")
        self.assertEqual(count_txns(uid), 1)
        self.assertEqual(int(txn_row(txn_id)["amount"]), 900)
        self.assertEqual(message_row(card_id)["payload"]["txn"]["amount"], 900)

        with provider({"calls": [], "text": ""}):
            ask_again = service.handle_turn(uid, "金額が違う", self.next_key())
        self.assertEqual(
            message_row(ask_again["reply_message_id"])["payload"].get("correction_request"),
            {"message_id": card_id, "txn_id": txn_id, "fields": ["amount"]},
        )
        with provider(record_call(950, kind="income", source="給料")):
            ans_income = service.handle_turn(uid, "950円", self.next_key())
        self.assertTrue(ans_income["ok"])
        self.assertEqual(ans_income["refresh_message_id"], card_id)
        self.assertEqual(ans_income["txn_id"], txn_id)
        self.assertEqual(count_txns(uid), 1)
        self.assertEqual(int(txn_row(txn_id)["amount"]), 950)


if __name__ == "__main__":
    unittest.main(verbosity=2)
