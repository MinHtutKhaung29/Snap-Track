import datetime
import os
import re
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))

from fastapi.testclient import TestClient

from app.main import app


USER = {"user_id": 999999, "name": "テスト", "email": "test@example.com"}

SAVED_MSG = {
    "message_id": 1,
    "role": "assistant",
    "body": "",
    "created_at": datetime.datetime(2026, 11, 29, 12, 0),
    "payload": {
        "type": "saved",
        "txn": {
            "txn_id": 42,
            "kind": "expense",
            "amount": 850,
            "category": "食費",
            "source": "ランチ",
            "date_label": "2026年11月29日",
        },
    },
}

UNDONE_MSG = {
    "message_id": 2,
    "role": "assistant",
    "body": "",
    "created_at": datetime.datetime(2026, 11, 29, 12, 1),
    "payload": {
        "type": "undone",
        "txn": {
            "txn_id": 43,
            "kind": "expense",
            "amount": 500,
            "category": "食費",
            "date_label": "2026年11月29日",
        },
    },
}

PROPOSAL_MSG = {
    "message_id": 3,
    "role": "assistant",
    "body": "提案テキスト",
    "created_at": datetime.datetime(2026, 11, 29, 12, 2),
    "payload": {
        "type": "proposal",
        "status": "pending",
        "preview": {
            "amount": 850,
            "category": "食費",
            "source": "ランチ",
            "is_today": False,
            "date_short": "11/29",
            "reason": None,
        },
    },
}

ANSWER_MSG = {
    "message_id": 4,
    "role": "assistant",
    "body": "",
    "created_at": datetime.datetime(2026, 11, 29, 12, 3),
    "payload": {
        "type": "answer",
        "data": {
            "kind": "expense",
            "from": "2026-11-01",
            "to": "2026-11-29",
            "total": 850,
            "rows": [{"category": "食費", "total": 850, "count": 1}],
        },
    },
}


class ChatChromeTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_question_card_has_no_clickable_choices(self):
        msg = {
            "message_id": 9,
            "role": "assistant",
            "body": "",
            "created_at": datetime.datetime(2026, 11, 29, 12, 4),
            "payload": {
                "type": "question",
                "question": "これは毎月の支払いですか？",
                "yes": "はい",
                "no": "いいえ",
                "answer": None,
            },
        }
        html = self._thread_html(self._get_chat([msg]))
        self.assertIn("これは毎月の支払いですか？", html)
        self.assertIn("チャットで答えてください。", html)
        self.assertNotIn("<button", html)
        self.assertNotIn("data-choice", html)
        self.assertNotIn("data-swipe", html)

    def _get_chat(self, messages, draft=None):
        with (
            patch("app.chat.routes.auth.current_user", return_value=USER),
            patch("app.chat.routes.service.thread", return_value=messages),
            patch("app.chat.routes.service.recoverable_draft", return_value=draft),
            patch("app.chat.routes.db.fetch_all", return_value=[]),
        ):
            res = self.client.get("/chat")
        self.assertEqual(res.status_code, 200)
        return res.text

    def _thread_html(self, html):
        match = re.search(r'<section class="thread" id="thread">(.*?)</section>', html, re.S)
        self.assertIsNotNone(match)
        return match.group(1)

    def _assert_base_chrome(self, html, expect_retry=False):
        self.assertNotIn("data-fill", html)
        self.assertNotIn('class="chip"', html)
        self.assertNotIn("querySelectorAll('.chip')", html)
        self.assertNotIn("取り消す", html)
        self.assertIn('id="composer"', html)
        self.assertIn('action="/receipts/upload"', html)
        self.assertIn('name="photo"', html)
        self.assertIn('id="send-btn"', html)
        self.assertIn('aria-label="送信"', html)
        if expect_retry:
            self.assertIn('data-retry="1"', html)
        else:
            self.assertIn('data-retry="0"', html)

    def test_camera_form_has_separate_hidden_message_carrier(self):
        html = self._get_chat([])
        cam = re.search(r'<form[^>]*class="cam"[^>]*>(.*?)</form>', html, re.S)
        chat_form = re.search(r'<form[^>]*id="chat-form"[^>]*>(.*?)</form>', html, re.S)
        self.assertIsNotNone(cam)
        self.assertIsNotNone(chat_form)
        self.assertRegex(cam.group(1), r'<input(?=[^>]*type="hidden")(?=[^>]*name="message")[^>]*>')
        self.assertRegex(chat_form.group(1), r'<textarea(?=[^>]*name="message")[^>]*>')
        self.assertNotRegex(cam.group(1), r'<textarea[^>]*name="message"')

    def test_empty_chat_has_no_chips_and_keeps_composer(self):
        html = self._get_chat([])
        self._assert_base_chrome(html, expect_retry=False)
        thread_html = self._thread_html(html)
        self.assertEqual(re.findall(r"<button[^>]*>.*?</button>", thread_html, re.S), [])
        self.assertNotIn("<a ", thread_html)

    def test_record_cards_only_have_undo_button_renamed_and_no_links(self):
        html = self._get_chat([SAVED_MSG, UNDONE_MSG, PROPOSAL_MSG, ANSWER_MSG])
        self._assert_base_chrome(html, expect_retry=False)
        thread_html = self._thread_html(html)
        self.assertNotIn("<a ", thread_html)
        self.assertIn('action="/undo/42"', thread_html)
        self.assertEqual(
            re.findall(r"<button[^>]*>.*?</button>", thread_html, re.S),
            ['<button type="submit">元に戻す</button>'],
        )

    def test_retry_button_renders_when_draft_exists(self):
        html = self._get_chat([], draft={"key": "k1", "text": "ランチ 850円"})
        self._assert_base_chrome(html, expect_retry=True)
        self.assertIn('data-retry="1"', html)
        self.assertIn("ランチ 850円", html)

    def test_chat_css_has_no_chip_rules(self):
        res = self.client.get("/static/chat.css")
        self.assertEqual(res.status_code, 200)
        self.assertNotIn(".chip", res.text)
        self.assertNotIn(".intro .ex", res.text)


if __name__ == "__main__":
    unittest.main()
