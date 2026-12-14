import os
import sys
import time
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))

from app.chat import service
from app.main import app
from app.shared import ai, db


class TestP56DailyAICap(unittest.TestCase):
    def setUp(self):
        email = "p56-{}-{}@example.invalid".format(int(time.time() * 1000000), id(self))
        self.user_id = db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
            ("p5.6 test", email, "x"),
        )
        self.original_cap = ai.settings.ai_daily_cap
        ai.settings.ai_daily_cap = 1

    def tearDown(self):
        ai.settings.ai_daily_cap = self.original_cap
        db.execute("DELETE FROM transactions WHERE user_id = %s", (self.user_id,))
        db.execute("DELETE FROM chat_message WHERE user_id = %s", (self.user_id,))
        db.execute("DELETE FROM ai_usage WHERE user_id = %s", (self.user_id,))
        db.execute("DELETE FROM users WHERE user_id = %s", (self.user_id,))

    def test_cap_blocks_next_ai_call_without_increasing_counter(self):
        today = ai.datetime.now(ai.JST).date()
        db.execute(
            "INSERT INTO ai_usage (user_id, usage_date, call_count) VALUES (%s, %s, %s)",
            (self.user_id, today, ai.settings.ai_daily_cap),
        )

        result = service.handle_turn(self.user_id, "今日 ランチ 850円", "0" * 31 + "1")

        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], "quota")
        self.assertIn("本日のAI利用上限", result.get("message", ""))
        usage = db.fetch_one(
            "SELECT call_count FROM ai_usage WHERE user_id = %s AND usage_date = %s",
            (self.user_id, today),
        )
        self.assertEqual(int(usage["call_count"]), ai.settings.ai_daily_cap)

        client = TestClient(app)
        with (
            patch("app.chat.routes.auth.current_user", return_value={"user_id": self.user_id}),
            patch("app.chat.routes.csrf.verify_token"),
        ):
            response = client.post(
                "/chat/send",
                data={"message": "今日 ランチ 850円", "turn_key": "1" * 32, "csrf_token": "test"},
            )
        self.assertIn("本日のAI利用上限", response.json()["message"])
