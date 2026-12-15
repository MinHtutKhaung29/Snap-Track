import io
import os
import sys
import time
import unittest

import anyio
from PIL import Image
from starlette.datastructures import Headers

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))

from app.chat import tools
from app.receipts import extract, routes, storage
from app.shared import config, db


def make_jpeg(size):
    output = io.BytesIO()
    Image.new("RGB", size, "white").save(output, "JPEG")
    return output.getvalue()


def make_body(data, key):
    boundary = "----P54UploadBoundary"
    parts = [
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"csrf_token\"\r\n\r\ntok\r\n".encode(),
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"upload_key\"\r\n\r\n{key}\r\n".encode(),
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"receipt.jpg\"\r\nContent-Type: image/jpeg\r\n\r\n".encode(),
        data,
        b"\r\n",
        f"--{boundary}--\r\n".encode(),
    ]
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


class FakeRequest:
    def __init__(self, uid, body, content_type):
        self.session = {"uid": uid, "_csrf": "tok"}
        self._body = body
        self.headers = Headers({"content-type": content_type, "content-length": str(len(body))})

    async def stream(self):
        yield self._body


class TestReceiptsUploadRefusals(unittest.TestCase):
    def setUp(self):
        self.user_id = db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
            ("receipt refusal test", f"receipt-refusal-{int(time.time() * 1000)}@example.invalid", "x"),
        )
        self.original_cap = getattr(config.settings, "upload_max_bytes", None)
        config.settings.upload_max_bytes = 64 * 1024
        self.original_extract = extract.read_receipt
        extract.read_receipt = lambda relative: {
            "is_payment": True,
            "single_payment": True,
            "evidence_type": "receipt",
            "date": tools.today_jst().isoformat(),
            "source": "Test shop",
            "amount": 680,
            "category_code": "food",
        }

    def tearDown(self):
        extract.read_receipt = self.original_extract
        if self.original_cap is None:
            delattr(config.settings, "upload_max_bytes")
        else:
            config.settings.upload_max_bytes = self.original_cap
        for row in db.fetch_all("SELECT image_path FROM receipts WHERE user_id = %s", (self.user_id,)):
            try:
                os.remove(storage.absolute_path(row["image_path"]))
            except (OSError, storage.UploadError):
                pass
        db.execute("DELETE FROM transactions WHERE user_id = %s", (self.user_id,))
        db.execute("DELETE FROM receipts WHERE user_id = %s", (self.user_id,))
        db.execute("DELETE FROM chat_message WHERE user_id = %s", (self.user_id,))
        db.execute("DELETE FROM ai_usage WHERE user_id = %s", (self.user_id,))
        db.execute("DELETE FROM users WHERE user_id = %s", (self.user_id,))

    def upload(self, data, key):
        body, content_type = make_body(data, key)
        return anyio.run(anyio.to_thread.run_sync, routes.upload, FakeRequest(self.user_id, body, content_type))

    def assert_refused_without_rows(self, response):
        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["location"], "/chat")
        self.assertEqual(len(db.fetch_all("SELECT * FROM receipts WHERE user_id = %s", (self.user_id,))), 0)
        self.assertEqual(len(db.fetch_all("SELECT * FROM transactions WHERE user_id = %s", (self.user_id,))), 0)

    def test_empty_body_is_refused_without_rows(self):
        self.assert_refused_without_rows(self.upload(b"", "%032x" % 1))

    def test_non_image_bytes_are_refused_without_rows(self):
        self.assert_refused_without_rows(self.upload(b"random bytes, not an image", "%032x" % 2))

    def test_file_over_size_limit_is_refused_without_rows(self):
        oversized = b"x" * (config.settings.upload_max_bytes + 1)
        self.assert_refused_without_rows(self.upload(oversized, "%032x" % 3))

    def test_image_smaller_than_200_pixels_is_refused_without_rows(self):
        self.assert_refused_without_rows(self.upload(make_jpeg((100, 100)), "%032x" % 4))

    def test_valid_400_by_400_jpeg_is_accepted(self):
        jpeg = make_jpeg((400, 400))
        self.assertLessEqual(len(jpeg), config.settings.upload_max_bytes)
        response = self.upload(jpeg, "%032x" % 5)
        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["location"], "/receipts")
        self.assertEqual(len(db.fetch_all("SELECT * FROM receipts WHERE user_id = %s", (self.user_id,))), 1)
        self.assertEqual(len(db.fetch_all("SELECT * FROM transactions WHERE user_id = %s", (self.user_id,))), 0)
