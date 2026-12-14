import json
import os
import sys
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))

from app.chat import routes as chat_routes
from app.chat import service
from app.chat import tools
from app.main import app
from app.shared import ai, db


GOOD = {"question": "コーヒーは300円ですか？", "yes": "300円", "no": "ちがう"}


class AskUserTests(unittest.TestCase):
    def rejects(self, args):
        try:
            tools.validate("ask_user", args)
        except tools.ToolError:
            return True
        except Exception:
            return False
        return False

    def make_user(self):
        email = "ask-test-" + str(int(time.time() * 1000)) + "@example.invalid"
        return db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
            ("ask test", email, "x"),
        )

    def card_payload(self, message_id):
        row = db.fetch_one("SELECT payload FROM chat_message WHERE message_id = %s", (message_id,))
        if not row or not row["payload"]:
            return None
        return json.loads(row["payload"]) if isinstance(row["payload"], str) else row["payload"]

    def test_tool_declaration(self):
        decls = {decl["name"]: decl for decl in tools.TOOL_DECLS}
        self.assertIn("ask_user", decls, "ask_user is declared")
        decl = decls.get("ask_user") or {"parameters": {"properties": {}, "required": []}}
        params = decl["parameters"]["properties"]
        self.assertEqual(sorted(params), ["no", "question", "yes"], "ask_user takes question, yes, no")
        self.assertTrue(
            all(params.get(key, {}).get("type") == "string" for key in ("question", "yes", "no")),
            "ask_user params are strings: got=" + str(params),
        )
        self.assertEqual(sorted(decl["parameters"]["required"]), ["no", "question", "yes"])
        self.assertNotIn("ask_user", tools.COMMITMENT_TOOLS, "ask_user is not an execution tool")

    def test_validation(self):
        good = tools.validate("ask_user", GOOD)
        self.assertEqual(sorted(good), ["no", "question", "yes"])
        self.assertEqual(good.get("question"), GOOD["question"])
        self.assertEqual((good.get("yes"), good.get("no")), ("300円", "ちがう"))
        trimmed = tools.validate(
            "ask_user", {"question": "  コーヒーは300円ですか？  ", "yes": " 300円 ", "no": " ちがう "}
        )
        self.assertEqual(trimmed, GOOD, "validate trims whitespace")
        self.assertFalse(self.rejects({**GOOD, "question": "あ" * 200}), "validate accepts a 200 char question")
        self.assertFalse(self.rejects({**GOOD, "yes": "y" * 40, "no": "n" * 40}), "validate accepts 40 char labels")
        self.assertTrue(self.rejects({**GOOD, "question": "   "}), "validate rejects an empty question")
        self.assertTrue(self.rejects({**GOOD, "yes": ""}), "validate rejects an empty yes")
        self.assertTrue(self.rejects({**GOOD, "no": "  "}), "validate rejects an empty no")
        self.assertTrue(self.rejects({"yes": "300円", "no": "ちがう"}), "validate rejects a missing question")
        self.assertTrue(self.rejects({**GOOD, "question": "あ" * 201}), "validate rejects a 201 char question")
        self.assertTrue(self.rejects({**GOOD, "yes": "y" * 41}), "validate rejects 41 char labels")
        self.assertTrue(self.rejects({**GOOD, "no": "n" * 41}), "validate rejects a 41 char no")
        self.assertTrue(self.rejects({**GOOD, "question": 300}), "validate rejects a non-string question")

    def test_question_turn_and_answer_rendering(self):
        user_id = self.make_user()
        try:
            replies = [{"text": None, "calls": [{"name": "ask_user", "args": dict(GOOD)}]}]

            def fake_generate(system, contents, tool_defs=None, timeout=60):
                return replies.pop(0) if replies else {"text": "了解です。", "calls": []}

            with patch.object(ai, "generate", side_effect=fake_generate):
                result = service.handle_turn(user_id, "コーヒー飲んだ")
            self.assertTrue(result.get("ok"), "ask turn reports ok")
            self.assertEqual(result.get("type"), "question", "ask turn reports a question")

            rows = db.fetch_all(
                "SELECT message_id, role, body, payload FROM chat_message WHERE user_id = %s ORDER BY message_id",
                (user_id,),
            )
            cards = [row for row in rows if row["role"] == "assistant"]
            self.assertEqual(len(cards), 1, "ask turn stores one assistant message")
            card = cards[0] if cards else {"body": None, "payload": None}
            payload = card["payload"]
            if isinstance(payload, str):
                payload = json.loads(payload)
            self.assertEqual(card["body"], GOOD["question"], "card body is the question")
            self.assertEqual((payload or {}).get("type"), "question", "card payload type is question")
            self.assertEqual((payload or {}).get("question"), GOOD["question"], "card payload keeps the question")
            self.assertEqual(
                ((payload or {}).get("yes"), (payload or {}).get("no")),
                ("300円", "ちがう"),
                "card payload keeps the labels",
            )
            self.assertTrue("answer" in (payload or {}) and payload["answer"] is None, "card payload starts unanswered")
            self.assertEqual(
                sorted(payload or {}),
                ["answer", "no", "question", "type", "yes"],
                "card payload has exactly the agreed keys",
            )

            card_id = card.get("message_id")
            with patch.object(ai, "generate", side_effect=fake_generate), patch.object(
                chat_routes.auth, "current_user", return_value={"user_id": user_id}
            ), patch.object(chat_routes.csrf, "verify_token", return_value=None):
                replies.append({"text": "記録しました。", "calls": []})
                response = chat_routes.chat_answer(
                    SimpleNamespace(app=app), card_id, choice="yes", csrf_token="test"
                )
                answered = json.loads(response.body)
                self.assertEqual(response.status_code, 200, "answer endpoint accepts a yes")
                self.assertEqual(
                    sorted(answered),
                    ["card_html", "html", "ok"],
                    "answer endpoint returns ok, html, card_html",
                )
                self.assertTrue(answered.get("ok"), "answer endpoint reports ok")
                self.assertTrue(answered.get("card_html"), "answer endpoint renders the card")
                self.assertTrue(answered.get("html"), "answer endpoint renders new rows")
                after = self.card_payload(card_id) or {}
                self.assertEqual(after.get("answer"), "yes", "card payload stores the answer")
                self.assertEqual(after.get("question"), GOOD["question"], "card body stays the question")
                turns = db.fetch_all(
                    "SELECT role, body FROM chat_message WHERE user_id = %s AND message_id > %s ORDER BY message_id",
                    (user_id, card_id),
                )
                self.assertTrue(
                    bool(turns) and turns[0]["role"] == "user" and turns[0]["body"] == GOOD["yes"],
                    "yes label is sent as the user turn: got=" + str(turns[:1]),
                )
                again = chat_routes.chat_answer(
                    SimpleNamespace(app=app), card_id, choice="no", csrf_token="test"
                )
                again_body = json.loads(again.body)
                self.assertEqual(again.status_code, 409, "second answer is refused")
                self.assertEqual(again_body.get("error"), "answered", "second answer reports answered")
                self.assertEqual(self.card_payload(card_id).get("answer"), "yes", "second answer keeps the first answer")
                plain = db.fetch_one(
                    "SELECT message_id FROM chat_message WHERE user_id = %s AND role = 'user' ORDER BY message_id LIMIT 1",
                    (user_id,),
                )
                foreign = chat_routes.chat_answer(
                    SimpleNamespace(app=app), plain["message_id"], choice="yes", csrf_token="test"
                )
                self.assertEqual(foreign.status_code, 409, "non-question row is refused")
        finally:
            db.execute("DELETE FROM ai_usage WHERE user_id = %s", (user_id,))
            db.execute("DELETE FROM chat_message WHERE user_id = %s", (user_id,))
            db.execute("DELETE FROM users WHERE user_id = %s", (user_id,))
            left = db.fetch_one("SELECT COUNT(*) AS n FROM users WHERE user_id = %s", (user_id,))
            self.assertEqual(int(left["n"]), 0, "cleanup leaves no user")


if __name__ == "__main__":
    unittest.main()
