import json
import os
import re
import sys
import unittest
import uuid
from datetime import date
from unittest import mock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))

from app.chat import service, tools as toolbox
from app.shared import ai, auth, db


def csrf_value(html):
    match = re.search(r'name="csrf_token" value="([^"]+)"', html or "")
    return match.group(1) if match else ""


class UndoExpenseFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fastapi.testclient import TestClient

        from app.main import app

        cls.email = "undo-flow-" + uuid.uuid4().hex + "@example.invalid"
        cls.password = "undo-flow-pass-123"
        cls.user_id = db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
            ("undo flow", cls.email, auth.hash_password(cls.password)),
        )
        cls.category_id = db.fetch_one(
            "SELECT category_id FROM categories WHERE kind = 'expense' AND code = 'food'"
        )["category_id"]
        cls.client = TestClient(app)
        login_token = csrf_value(cls.client.get("/login").text)
        cls.client.post(
            "/login", data={"email": cls.email, "password": cls.password, "csrf_token": login_token}
        )
        cls.token = csrf_value(cls.client.get("/chat").text)

    @classmethod
    def tearDownClass(cls):
        db.execute("DELETE FROM ai_usage WHERE user_id = %s", (cls.user_id,))
        db.execute("DELETE FROM chat_message WHERE user_id = %s", (cls.user_id,))
        db.execute("DELETE FROM transactions WHERE user_id = %s", (cls.user_id,))
        db.execute("DELETE FROM users WHERE user_id = %s", (cls.user_id,))

    def live_totals(self):
        return db.fetch_one(
            "SELECT COALESCE(SUM(amount), 0) AS total, COUNT(*) AS n FROM transactions "
            "WHERE user_id = %s AND kind = 'expense' AND deleted_at IS NULL",
            (self.user_id,),
        )

    def test_dated_expense_card_undo_is_soft_deleted_and_idempotent(self):
        db.execute(
            "INSERT INTO transactions (user_id, kind, amount, txn_date, category_id, source, source_kind) "
            "VALUES (%s, 'expense', 275, %s, %s, %s, 'manual')",
            (self.user_id, date(2026, 12, 9), self.category_id, "別の支出"),
        )
        before = self.live_totals()
        self.assertEqual((int(before["total"]), int(before["n"])), (275, 1))
        txn_date = date(2026, 12, 10)
        call = {
            "calls": [
                {
                    "name": "record_expense",
                    "args": {
                        "amount": 850,
                        "date": txn_date.isoformat(),
                        "category_code": "food",
                        "source": "ランチ",
                    },
                }
            ],
            "text": "",
        }
        with mock.patch.object(ai, "generate", return_value=call), mock.patch.object(
            toolbox, "today_jst", return_value=date(2026, 12, 14)
        ):
            sent = self.client.post(
                "/chat/send",
                data={
                    "message": "2026年12月10日 ランチ 850円",
                    "turn_key": service.new_turn_key(),
                    "csrf_token": self.token,
                },
            )
        self.assertEqual(sent.status_code, 200)
        body = sent.json()
        self.assertTrue(body["ok"])
        self.assertEqual(body["type"], "saved")
        action = re.search(r'action="(/undo/\d+)"', body["html"])
        self.assertIsNotNone(action)
        txn_id = int(action.group(1).rsplit("/", 1)[1])
        txn = db.fetch_one(
            "SELECT kind, amount, txn_date, deleted_at FROM transactions WHERE txn_id = %s AND user_id = %s",
            (txn_id, self.user_id),
        )
        self.assertEqual(txn["kind"], "expense")
        self.assertEqual(int(txn["amount"]), 850)
        self.assertEqual(txn["txn_date"], txn_date)
        after_save = self.live_totals()
        self.assertEqual((int(after_save["total"]), int(after_save["n"])), (1125, 2))

        undone = self.client.post(
            action.group(1), data={"csrf_token": self.token}, follow_redirects=False
        )
        self.assertEqual(undone.status_code, 303)
        self.assertEqual(undone.headers["location"], "/chat")
        row = db.fetch_one("SELECT deleted_at FROM transactions WHERE txn_id = %s", (txn_id,))
        self.assertIsNotNone(row["deleted_at"])
        after_undo = self.live_totals()
        self.assertEqual((int(after_undo["total"]), int(after_undo["n"])), (275, 1))

        again = self.client.post(
            action.group(1), data={"csrf_token": self.token}, follow_redirects=False
        )
        self.assertEqual(again.status_code, 303)
        self.assertEqual(again.headers["location"], "/chat")
        after_again = self.live_totals()
        self.assertEqual((int(after_again["total"]), int(after_again["n"])), (275, 1))
        remaining = db.fetch_all(
            "SELECT amount, txn_date FROM transactions WHERE user_id = %s AND deleted_at IS NULL",
            (self.user_id,),
        )
        self.assertEqual(len(remaining), 1)
        self.assertEqual(int(remaining[0]["amount"]), 275)

        thread = self.client.get("/chat")
        self.assertEqual(thread.status_code, 200)
        self.assertIn("取り消し済み", thread.text)
        self.assertNotIn(action.group(1), thread.text)
        card = db.fetch_one(
            "SELECT body, payload FROM chat_message WHERE user_id = %s AND role = 'assistant' "
            "AND JSON_EXTRACT(payload, '$.txn.txn_id') = %s ORDER BY message_id DESC LIMIT 1",
            (self.user_id, txn_id),
        )
        payload = json.loads(card["payload"]) if isinstance(card["payload"], str) else card["payload"]
        self.assertEqual(payload["type"], "undone")
        self.assertEqual(card["body"], "取り消しました。")


if __name__ == "__main__":
    unittest.main()
