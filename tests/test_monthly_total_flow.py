import os
import re
import sys
import unittest
import uuid
from datetime import date, timedelta
from unittest import mock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))

from app.chat import service, tools as toolbox
from app.shared import ai, auth, db


class MonthlyTotalFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fastapi.testclient import TestClient

        from app.main import app

        cls.email = "monthly-total-" + uuid.uuid4().hex + "@example.invalid"
        cls.user_id = db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
            ("monthly total", cls.email, auth.hash_password("monthly-total-pass-123")),
        )
        cls.category_id = db.fetch_one(
            "SELECT category_id FROM categories WHERE kind = 'expense' AND code = 'food'"
        )["category_id"]
        cls.client = TestClient(app)
        cls.user = {"user_id": cls.user_id, "name": "monthly total", "email": cls.email}
        cls.token = "monthly-total-test-token"

    @classmethod
    def tearDownClass(cls):
        db.execute("DELETE FROM ai_usage WHERE user_id = %s", (cls.user_id,))
        db.execute("DELETE FROM chat_message WHERE user_id = %s", (cls.user_id,))
        db.execute("DELETE FROM transactions WHERE user_id = %s", (cls.user_id,))
        db.execute("DELETE FROM users WHERE user_id = %s", (cls.user_id,))

    def test_monthly_chat_total_matches_current_month_sql_sum(self):
        today = toolbox.today_jst()
        month_start = today.replace(day=1)
        if month_start.month == 12:
            next_month = date(month_start.year + 1, 1, 1)
        else:
            next_month = date(month_start.year, month_start.month + 1, 1)
        month_end = next_month - timedelta(days=1)
        older_date = month_start - timedelta(days=1)

        db.execute(
            "INSERT INTO transactions (user_id, kind, amount, txn_date, category_id, source, source_kind) "
            "VALUES (%s, 'expense', 1200, %s, %s, %s, 'manual')",
            (self.user_id, today, self.category_id, "今月の支出"),
        )
        db.execute(
            "INSERT INTO transactions (user_id, kind, amount, txn_date, category_id, source, source_kind) "
            "VALUES (%s, 'expense', 7500, %s, %s, %s, 'manual')",
            (self.user_id, older_date, self.category_id, "先月の支出"),
        )
        expected = db.fetch_one(
            "SELECT COALESCE(SUM(amount), 0) AS total FROM transactions "
            "WHERE user_id = %s AND deleted_at IS NULL AND kind = 'expense' "
            "AND txn_date BETWEEN %s AND %s",
            (self.user_id, month_start, month_end),
        )
        expected_total = int(expected["total"])
        call = {
            "calls": [
                {
                    "name": "query_money",
                    "args": {
                        "from": month_start.isoformat(),
                        "to": month_end.isoformat(),
                        "kind": "expense",
                    },
                }
            ],
            "text": "",
        }
        with mock.patch.object(ai, "generate", return_value=call), mock.patch(
            "app.chat.routes.auth.current_user", return_value=self.user
        ), mock.patch("app.chat.routes.csrf.verify_token"):
            response = self.client.post(
                "/chat/send",
                data={
                    "message": "今月の合計はいくら?",
                    "turn_key": service.new_turn_key(),
                    "csrf_token": self.token,
                },
            )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body["ok"])
        self.assertEqual(body["type"], "answer")
        self.assertEqual(expected_total, 1200)
        shown = re.search(r"¥([\d,]+)", body["html"])
        self.assertIsNotNone(shown)
        self.assertEqual(int(shown.group(1).replace(",", "")), expected_total)


if __name__ == "__main__":
    unittest.main()
