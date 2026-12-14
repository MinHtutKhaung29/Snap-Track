import os
import re
import sys
import unittest
import uuid
from datetime import date
from unittest.mock import patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))

from fastapi.testclient import TestClient

from app.chat import tools
from app.main import app
from app.shared import db


TODAY = date(2026, 11, 24)


class DatedExpenseFlowTests(unittest.TestCase):
    def csrf_token(self, html):
        match = re.search(r'name="csrf_token" value="([^"]+)"', html)
        self.assertIsNotNone(match)
        return match.group(1)

    def submit_expense(self, message, amount, proposed_date, expected_date):
        email = "dated-expense-" + uuid.uuid4().hex + "@example.invalid"
        user_id = db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
            ("dated expense test", email, "x"),
        )
        user = {"user_id": user_id, "name": "dated expense test", "email": email}
        result = {
            "calls": [
                {
                    "name": "record_expense",
                    "args": {
                        "amount": amount,
                        "date": proposed_date,
                        "source": "ランチ",
                        "category_code": "food",
                    },
                }
            ],
            "text": "",
        }
        try:
            client = TestClient(app)
            with patch("app.chat.routes.auth.current_user", return_value=user), patch(
                "app.chat.service.ai.generate", return_value=result
            ), patch.object(tools, "today_jst", return_value=TODAY):
                page = client.get("/chat")
                self.assertEqual(page.status_code, 200)
                posted = client.post(
                    "/chat",
                    data={"message": message, "csrf_token": self.csrf_token(page.text)},
                    follow_redirects=False,
                )
                self.assertEqual(posted.status_code, 303)
                page = client.get("/chat")
                self.assertEqual(page.status_code, 200)

            rows = db.fetch_all(
                "SELECT txn_id, amount, txn_date FROM transactions WHERE user_id = %s ORDER BY txn_id",
                (user_id,),
            )
            self.assertEqual(len(rows), 1)
            self.assertEqual(int(rows[0]["amount"]), amount)
            self.assertEqual(rows[0]["txn_date"], expected_date)
            self.assertIn(expected_date.strftime("%Y年%m月%d日"), page.text)
            return rows[0]["txn_date"]
        finally:
            db.execute("DELETE FROM ai_usage WHERE user_id = %s", (user_id,))
            db.execute("DELETE FROM chat_message WHERE user_id = %s", (user_id,))
            db.execute("DELETE FROM transactions WHERE user_id = %s", (user_id,))
            db.execute("DELETE FROM commitments WHERE user_id = %s", (user_id,))
            db.execute("DELETE FROM users WHERE user_id = %s", (user_id,))

    def test_dated_expenses_save_and_render_the_resolved_date(self):
        fixed_date = date(2026, 11, 20)
        second_date = date(2026, 11, 18)

        fixed_result = self.submit_expense(
            "2026-11-20 ランチ 900円", 900, "2026-11-24", fixed_date
        )
        second_result = self.submit_expense(
            "2026-11-18 ランチ 1200円", 1200, "2026-11-24", second_date
        )

        self.assertNotEqual(fixed_result, second_result)
