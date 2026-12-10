import os
import sys
import time
import unittest
from contextlib import contextmanager

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))

from app.chat import service
from app.shared import ai, db


@contextmanager
def provider(result):
    original = ai.generate

    def fake(*args, **kwargs):
        if isinstance(result, Exception):
            raise result
        return result

    ai.generate = fake
    try:
        yield
    finally:
        ai.generate = original


class TestP52Safety(unittest.TestCase):
    def setUp(self):
        email = "p52-{}-{}@example.invalid".format(int(time.time() * 1000000), id(self))
        self.user_id = db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
            ("p5.2 test", email, "x"),
        )

    def tearDown(self):
        db.execute("DELETE FROM transactions WHERE user_id = %s", (self.user_id,))
        db.execute("DELETE FROM chat_message WHERE user_id = %s", (self.user_id,))
        db.execute("DELETE FROM ai_usage WHERE user_id = %s", (self.user_id,))
        db.execute("DELETE FROM users WHERE user_id = %s", (self.user_id,))

    def test_malformed_tool_arguments_and_provider_failure_create_no_ledger_rows(self):
        malformed = {"calls": [{"name": "record_expense", "args": "not-an-object"}], "text": ""}
        with provider(malformed):
            result = service.handle_turn(self.user_id, "今日 ランチ 850円", "0" * 31 + "1")

        self.assertTrue(result["ok"])
        self.assertEqual(result["type"], "error")
        self.assertIsNone(result["txn_id"])
        count = db.fetch_one("SELECT COUNT(*) AS n FROM transactions WHERE user_id = %s", (self.user_id,))
        self.assertEqual(int(count["n"]), 0)

        with provider(ai.AIError("provider_unavailable", "private provider detail")):
            failure = service.handle_turn(self.user_id, "今日 ランチ 850円", "0" * 31 + "2")

        self.assertEqual(failure["error"], "provider")
        self.assertTrue(failure["retryable"])
        count = db.fetch_one("SELECT COUNT(*) AS n FROM transactions WHERE user_id = %s", (self.user_id,))
        self.assertEqual(int(count["n"]), 0)
