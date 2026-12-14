import os
import sys
import time
import unittest
from types import SimpleNamespace

import anyio
from fastapi import HTTPException
from starlette.datastructures import Headers

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))

from app.main import app
from app.receipts import routes
from app.shared import db


class FakeRequest:
    def __init__(self, user_id, body):
        self.session = {"uid": user_id}
        self.headers = Headers(
            {
                "content-type": "multipart/form-data; boundary=bound",
                "content-length": str(len(body)),
            }
        )
        self._body = body
        self.app = SimpleNamespace(state=SimpleNamespace(templates=app.state.templates))

    async def stream(self):
        yield self._body


class TestP53Csrf(unittest.TestCase):
    def setUp(self):
        email = "p53-{}-{}@example.invalid".format(int(time.time() * 1000000), id(self))
        self.user_id = db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
            ("p5.3 test", email, "x"),
        )

    def tearDown(self):
        db.execute("DELETE FROM chat_message WHERE user_id = %s", (self.user_id,))
        db.execute("DELETE FROM users WHERE user_id = %s", (self.user_id,))

    def test_malformed_upload_without_csrf_is_rejected_without_writing(self):
        body = b"".join(
            (
                b"--bound\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"x.jpg\"\r\n"
                b"Content-Type: image/jpeg\r\n\r\nx\r\n"
            )
            for _ in range(3)
        ) + b"--bound--\r\n"
        request = FakeRequest(self.user_id, body)
        before = db.fetch_one("SELECT COUNT(*) AS n FROM chat_message WHERE user_id = %s", (self.user_id,))

        with self.assertRaises(HTTPException) as raised:
            anyio.run(anyio.to_thread.run_sync, routes.upload, request)

        after = db.fetch_one("SELECT COUNT(*) AS n FROM chat_message WHERE user_id = %s", (self.user_id,))
        self.assertEqual(raised.exception.status_code, 403)
        self.assertEqual(int(after["n"]), int(before["n"]))
