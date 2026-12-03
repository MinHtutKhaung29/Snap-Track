import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))

from fastapi.testclient import TestClient

from app.categories import routes as category_routes
from app.main import app

ALICE = {"user_id": 101, "name": "アリス", "email": "alice@example.com"}
BOB = {"user_id": 202, "name": "ボブ", "email": "bob@example.com"}

SPEND = {
    ALICE["user_id"]: [{"code": "food", "category_name": "食費", "spent": 1200}],
    BOB["user_id"]: [{"code": "food", "category_name": "食費", "spent": 7500}],
}


class CategoryUserFilterTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def _page_for(self, user):
        seen = []

        def fake_fetch_all(sql, params):
            if "AS month" in sql:
                return [{"month": 12, "total": SPEND[params[0]][0]["spent"]}]
            if "ORDER BY t.txn_date DESC" in sql:
                return []
            seen.append((sql, params))
            return SPEND[params[0]]

        with (
            patch("app.categories.routes.auth.current_user", return_value=user),
            patch("app.categories.routes.db.fetch_all", side_effect=fake_fetch_all),
        ):
            res = self.client.get("/categories")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(seen), 1)
        return res.text, seen[0]

    def test_each_user_sees_only_own_total(self):
        alice_html, (alice_sql, alice_params) = self._page_for(ALICE)
        bob_html, (bob_sql, bob_params) = self._page_for(BOB)

        self.assertIn("t.user_id = %s", alice_sql)
        self.assertIn("t.user_id = %s", bob_sql)
        self.assertEqual(alice_params[0], ALICE["user_id"])
        self.assertEqual(bob_params[0], BOB["user_id"])
        self.assertEqual(len(alice_params), 3)

        self.assertIn("¥1,200", alice_html)
        self.assertNotIn("¥7,500", alice_html)
        self.assertIn("¥7,500", bob_html)
        self.assertNotIn("¥1,200", bob_html)


if __name__ == "__main__":
    unittest.main()
