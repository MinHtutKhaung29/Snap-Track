import os
import sys
import unittest
from datetime import datetime

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))

from app.main import app
from app.shared import db


PAST = {
    "kind": "expense",
    "amount": 1200,
    "date": "2026-11-20",
    "source": "ランチ",
    "category": "食費",
    "date_label": "2026年11月20日（金）",
    "date_short": "11/20",
    "is_today": False,
    "reason": "date_inferred",
}
TODAY = dict(PAST, date="2026-11-26", date_label="2026年11月26日（木）", date_short="11/26", is_today=True, reason=None)
NOAMOUNT = {key: value for key, value in TODAY.items() if key != "amount"}
NOAMOUNT["reason"] = "amount_not_in_message"


class CardTrimTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env = app.state.templates.env
        cls.categories = db.fetch_all(
            "SELECT code, category_name FROM categories WHERE kind = 'expense' ORDER BY sort_order"
        )

    def render(self, preview):
        row = {
            "message_id": 1,
            "role": "assistant",
            "body": "この内容で記録しますか？",
            "payload": {"type": "proposal", "status": "pending", "tool": "record_expense", "preview": preview},
            "created_at": datetime(2026, 11, 26, 12, 34),
        }
        return self.env.get_template("_msg.html").render(
            m=row, csrf_token="test", categories=self.categories, show_time=True
        )

    def test_past_card_trim(self):
        past = self.render(PAST)
        self.assertIn("11/20", past, past[past.find("11/"):][:12])
        self.assertNotIn("2026年", past, "the past card drops the long date")
        self.assertIn("¥1,200", past)
        self.assertIn("食費", past)
        self.assertIn("ランチ", past)
        self.assertIn("11/20", past)
        self.assertIn("日付は推測です", past)
        self.assertNotIn('class="line"', past)
        self.assertNotIn("<button", past)
        self.assertNotIn("<a ", past)
        self.assertNotIn("<details", past)
        self.assertNotIn("data-stamp", past)
        self.assertNotIn("swipe", past)
        self.assertNotIn("data-modal", past)
        self.assertNotIn("直す", past)

    def test_today_card(self):
        today = self.render(TODAY)
        self.assertNotIn("11/26", today)
        self.assertNotIn("2026年", today)
        self.assertIn("¥1,200", today)

    def test_missing_amount_card(self):
        self.assertNotIn("amount", NOAMOUNT)
        noamount = self.render(NOAMOUNT)
        self.assertIn("金額がメッセージにありません", noamount)


if __name__ == "__main__":
    unittest.main()
