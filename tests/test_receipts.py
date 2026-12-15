import io
import json
import os
import re
import sys
import time
import unittest
from contextlib import contextmanager
from types import SimpleNamespace

import anyio
from PIL import Image
from starlette.datastructures import Headers
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))

from app.chat import service, tools
from app.main import app as main_app
from app.receipts import extract, routes as receipt_routes, storage
from app.shared import auth, db


def make_jpeg():
    buf = io.BytesIO()
    Image.new("RGB", (240, 240), "white").save(buf, "JPEG")
    return buf.getvalue()


def multipart_body(fields, file_field=None, boundary="----SnapTrackBoundary"):
    parts = []
    for name, value in fields.items():
        parts.append(
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
            f"{value}\r\n".encode("utf-8")
        )
    if file_field is not None:
        name, filename, content_type, data = file_field
        parts.append(
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'
            f"Content-Type: {content_type}\r\n\r\n".encode("utf-8")
            + data
            + b"\r\n"
        )
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


class FakeRequest:
    def __init__(self, uid=None, token="tok", path="/receipts/upload", body=b"", content_type=""):
        self.session = {}
        if uid is not None:
            self.session["uid"] = uid
        if token is not None:
            self.session["_csrf"] = token
        self._body = body
        raw_headers = {}
        if content_type:
            raw_headers["content-type"] = content_type
            raw_headers["content-length"] = str(len(body))
        self.headers = Headers(raw_headers)
        self.url = SimpleNamespace(path=path)
        self.query_params = {}
        self.app = SimpleNamespace(state=SimpleNamespace(templates=main_app.state.templates))

    async def stream(self):
        if self._body:
            yield self._body


@contextmanager
def mock_extractor(result):
    original = extract.read_receipt

    def fake(relative_path):
        if isinstance(result, Exception):
            raise result
        return result

    extract.read_receipt = fake
    try:
        yield
    finally:
        extract.read_receipt = original


def run_upload(req):
    return anyio.run(anyio.to_thread.run_sync, receipt_routes.upload, req)


def upload_key(n):
    return "%032x" % n


class TestReceipts(unittest.TestCase):
    def setUp(self):
        self.users = []
        self.files = []
        self.jpeg = make_jpeg()
        self.today = tools.today_jst().isoformat()

    def tearDown(self):
        for rel in self.files:
            try:
                os.remove(storage.absolute_path(rel))
            except (OSError, storage.UploadError):
                pass
        for uid in self.users:
            for row in db.fetch_all("SELECT image_path FROM receipts WHERE user_id = %s", (uid,)):
                try:
                    os.remove(storage.absolute_path(row["image_path"]))
                except (OSError, storage.UploadError):
                    pass
            db.execute("DELETE FROM transactions WHERE user_id = %s", (uid,))
            db.execute("DELETE FROM receipts WHERE user_id = %s", (uid,))
            db.execute("DELETE FROM chat_message WHERE user_id = %s", (uid,))
            db.execute("DELETE FROM ai_usage WHERE user_id = %s", (uid,))
            db.execute("DELETE FROM users WHERE user_id = %s", (uid,))

    def make_user(self, tag):
        email = f"rcpt-{tag}-{int(time.time() * 1000)}-{len(self.users)}@example.invalid"
        uid = db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
            ("rcpt " + tag, email, "x"),
        )
        self.users.append(uid)
        return uid

    def post_photo(self, uid, key, token="tok"):
        return self.post_photo_data(uid, key, self.jpeg, token)

    def post_photo_data(self, uid, key, data, token="tok"):
        body, ctype = multipart_body(
            {"csrf_token": token, "upload_key": key},
            file_field=("photo", "receipt.jpg", "image/jpeg", data),
        )
        req = FakeRequest(uid=uid, token=token, path="/receipts/upload", body=body, content_type=ctype)
        return run_upload(req)

    def assert_upload_refusal_message(self, uid, expected):
        messages = [
            "写真を選んでください。",
            "画像ファイルではありません。",
            "画像が大きすぎます（12 MiBまで）",
            "画像が小さすぎます。",
        ]
        body = db.fetch_one("SELECT body FROM chat_message WHERE user_id = %s", (uid,))["body"]
        self.assertEqual(body, expected)
        for message in messages:
            if message != expected:
                self.assertNotEqual(body, message)

    def test_empty_upload_has_own_refusal_message(self):
        uid = self.make_user("empty-upload")
        self.post_photo_data(uid, upload_key(40), b"")
        self.assert_upload_refusal_message(uid, "写真を選んでください。")

    def test_non_image_upload_has_own_refusal_message(self):
        uid = self.make_user("invalid-image")
        self.post_photo_data(uid, upload_key(41), b"not an image")
        self.assert_upload_refusal_message(uid, "画像ファイルではありません。")

    def test_oversized_upload_has_own_refusal_message(self):
        uid = self.make_user("oversized-upload")
        original_max = receipt_routes.settings.upload_max_bytes
        receipt_routes.settings.upload_max_bytes = len(self.jpeg) - 1
        try:
            self.post_photo(uid, upload_key(42))
        finally:
            receipt_routes.settings.upload_max_bytes = original_max
        self.assert_upload_refusal_message(uid, "画像が大きすぎます（12 MiBまで）")

    def test_small_image_has_own_refusal_message(self):
        uid = self.make_user("small-image")
        image = io.BytesIO()
        Image.new("RGB", (100, 100), "white").save(image, "JPEG")
        self.post_photo_data(uid, upload_key(43), image.getvalue())
        self.assert_upload_refusal_message(uid, "画像が小さすぎます。")

    def clear_result(self):
        return {
            "is_payment": True,
            "single_payment": True,
            "evidence_type": "receipt",
            "date": self.today,
            "source": "セブン-イレブン",
            "amount": 680,
            "category_code": "food",
        }

    def test_clear_photo_waits_for_review_then_saves_once(self):
        uid = self.make_user("clear")
        with mock_extractor(self.clear_result()):
            res = self.post_photo(uid, upload_key(1))
        self.assertEqual(res.status_code, 303)
        self.assertEqual(res.headers.get("location"), "/receipts")

        receipts = db.fetch_all("SELECT * FROM receipts WHERE user_id = %s", (uid,))
        self.assertEqual(len(receipts), 1)
        self.assertEqual(receipts[0]["read_status"], "done")
        self.assertEqual(receipts[0]["upload_key"], upload_key(1))
        self.assertTrue(os.path.exists(storage.absolute_path(receipts[0]["image_path"])))
        self.assertEqual(len(db.fetch_all("SELECT * FROM transactions WHERE user_id = %s", (uid,))), 0)

        msgs = db.fetch_all("SELECT * FROM chat_message WHERE user_id = %s", (uid,))
        self.assertEqual(len(msgs), 1)
        self.assertEqual(msgs[0]["role"], "assistant")
        self.assertIn("確認待ち", msgs[0]["body"])
        payload = json.loads(msgs[0]["payload"]) if isinstance(msgs[0]["payload"], str) else msgs[0]["payload"]
        self.assertEqual(payload.get("type"), "text")

        rcpt_res = receipt_routes.queue(FakeRequest(uid=uid, token="tok", path="/receipts"))
        rcpt_html = rcpt_res.body.decode("utf-8")
        self.assertEqual(rcpt_res.status_code, 200)
        self.assertIn("確認待ち", rcpt_html)
        self.assertIn(f"/receipts/{receipts[0]['receipt_id']}/image", rcpt_html)
        self.assertIn(f'action="/receipts/{receipts[0]["receipt_id"]}/save"', rcpt_html)
        self.assertIn(f'action="/receipts/{receipts[0]["receipt_id"]}/discard"', rcpt_html)

        save_request = FakeRequest(uid=uid, token="tok", path=f"/receipts/{receipts[0]['receipt_id']}/save")
        saved = receipt_routes.save(
            save_request, receipts[0]["receipt_id"], amount="680", date=self.today,
            shop="セブン-イレブン", category_code="food", csrf_token="tok"
        )
        self.assertEqual(saved.status_code, 303)
        txns = db.fetch_all("SELECT * FROM transactions WHERE user_id = %s", (uid,))
        self.assertEqual(len(txns), 1)
        self.assertEqual(txns[0]["source_kind"], "photo")
        self.assertEqual(txns[0]["receipt_id"], receipts[0]["receipt_id"])
        self.assertEqual(int(txns[0]["amount"]), 680)

    def test_users_cannot_read_each_others_receipt_data_or_images(self):
        user_a = self.make_user("isolation-a")
        user_b = self.make_user("isolation-b")
        password = "isolation-password"
        db.execute(
            "UPDATE users SET password_hash = %s WHERE user_id IN (%s, %s)",
            (auth.hash_password(password), user_a, user_b),
        )
        relative, _, _ = storage.save_receipt_image(self.jpeg)
        self.files.append(relative)
        receipt_a = db.execute(
            "INSERT INTO receipts (user_id, image_path, read_status) VALUES (%s, %s, 'done')",
            (user_a, relative),
        )
        receipt_b = db.execute(
            "INSERT INTO receipts (user_id, image_path, read_status) VALUES (%s, %s, 'done')",
            (user_b, relative),
        )
        category_id = db.fetch_one("SELECT category_id FROM categories WHERE code = 'food' AND kind = 'expense'")["category_id"]
        for receipt_id, source in (
            (receipt_a, "A PRIVATE MERCHANT"),
            (receipt_b, "A PRIVATE MERCHANT VIA B RECEIPT"),
        ):
            db.execute(
                "INSERT INTO transactions (user_id, kind, amount, txn_date, category_id, source, receipt_id, source_kind) "
                "VALUES (%s, 'expense', 680, %s, %s, %s, %s, 'photo')",
                (user_a, self.today, category_id, source, receipt_id),
            )

        def login_as(email):
            client = TestClient(main_app)
            form = client.get("/login")
            token = re.search(r'name="csrf_token" value="([^"]+)"', form.text).group(1)
            response = client.post(
                "/login",
                data={"email": email, "password": password, "csrf_token": token},
                follow_redirects=False,
            )
            self.assertEqual(response.status_code, 303)
            return client

        client_a = login_as(db.fetch_one("SELECT email FROM users WHERE user_id = %s", (user_a,))["email"])
        client_b = login_as(db.fetch_one("SELECT email FROM users WHERE user_id = %s", (user_b,))["email"])

        alice_page = client_a.get("/receipts")
        bob_page = client_b.get("/receipts")
        self.assertEqual(alice_page.status_code, 200)
        self.assertEqual(bob_page.status_code, 200)
        self.assertIn("A PRIVATE MERCHANT", alice_page.text)
        self.assertNotIn("A PRIVATE MERCHANT", bob_page.text)
        self.assertNotIn("A PRIVATE MERCHANT VIA B RECEIPT", bob_page.text)
        image_response = client_b.get(f"/receipts/{receipt_a}/image", follow_redirects=False)
        self.assertEqual(image_response.status_code, 303)
        self.assertEqual(image_response.headers.get("location"), "/receipts")

    def test_same_upload_key_twice_is_idempotent(self):
        uid = self.make_user("dup")
        key = upload_key(2)
        with mock_extractor(self.clear_result()):
            first = self.post_photo(uid, key)
            second = self.post_photo(uid, key)
        self.assertEqual(first.status_code, 303)
        self.assertEqual(first.headers.get("location"), "/receipts")
        self.assertEqual(second.status_code, 303)
        self.assertEqual(second.headers.get("location"), "/receipts")

        receipts = db.fetch_all("SELECT * FROM receipts WHERE user_id = %s", (uid,))
        txns = db.fetch_all("SELECT * FROM transactions WHERE user_id = %s", (uid,))
        msgs = db.fetch_all("SELECT * FROM chat_message WHERE user_id = %s", (uid,))
        self.assertEqual(len(receipts), 1)
        self.assertEqual(len(txns), 0)
        self.assertEqual(len(msgs), 1)

    def test_saving_a_receipt_twice_creates_only_one_expense(self):
        uid = self.make_user("save-twice")
        with mock_extractor(self.clear_result()):
            self.post_photo(uid, upload_key(3))
        receipt = db.fetch_one("SELECT receipt_id FROM receipts WHERE user_id = %s", (uid,))
        receipt_id = receipt["receipt_id"]
        for _ in range(2):
            response = receipt_routes.save(
                FakeRequest(uid=uid, token="tok", path=f"/receipts/{receipt_id}/save"),
                receipt_id, amount="680", date=self.today, shop="セブン-イレブン",
                category_code="food", csrf_token="tok"
            )
            self.assertEqual(response.status_code, 303)
        txns = db.fetch_all("SELECT * FROM transactions WHERE user_id = %s AND receipt_id = %s", (uid, receipt_id))
        self.assertEqual(len(txns), 1)

    def test_foreign_user_cannot_save_or_discard_receipt(self):
        owner = self.make_user("owner")
        other = self.make_user("other")
        with mock_extractor(self.clear_result()):
            self.post_photo(owner, upload_key(4))
        receipt = db.fetch_one("SELECT receipt_id FROM receipts WHERE user_id = %s", (owner,))
        receipt_id = receipt["receipt_id"]
        save_response = receipt_routes.save(
            FakeRequest(uid=other, token="tok", path=f"/receipts/{receipt_id}/save"),
            receipt_id, amount="680", date=self.today, shop="セブン-イレブン",
            category_code="food", csrf_token="tok"
        )
        discard_response = receipt_routes.discard(
            FakeRequest(uid=other, token="tok", path=f"/receipts/{receipt_id}/discard"),
            receipt_id, csrf_token="tok"
        )
        self.assertEqual(save_response.status_code, 303)
        self.assertEqual(discard_response.status_code, 303)
        self.assertEqual(len(db.fetch_all("SELECT * FROM transactions WHERE receipt_id = %s", (receipt_id,))), 0)
        self.assertIsNone(db.fetch_one("SELECT discarded_at FROM receipts WHERE receipt_id = %s", (receipt_id,))["discarded_at"])

    def test_discard_marks_receipt_without_creating_expense(self):
        uid = self.make_user("discard")
        with mock_extractor(self.clear_result()):
            self.post_photo(uid, upload_key(5))
        receipt = db.fetch_one("SELECT receipt_id FROM receipts WHERE user_id = %s", (uid,))
        receipt_id = receipt["receipt_id"]
        for _ in range(2):
            response = receipt_routes.discard(
                FakeRequest(uid=uid, token="tok", path=f"/receipts/{receipt_id}/discard"),
                receipt_id, csrf_token="tok"
            )
            self.assertEqual(response.status_code, 303)
        self.assertIsNotNone(db.fetch_one("SELECT discarded_at FROM receipts WHERE receipt_id = %s", (receipt_id,))["discarded_at"])
        self.assertEqual(len(db.fetch_all("SELECT * FROM transactions WHERE receipt_id = %s", (receipt_id,))), 0)

    def test_multi_payment_and_unpaid_write_zero_rows_and_one_text(self):
        cases = [
            ("multi", dict(self.clear_result(), single_payment=False, amount=None), "複数の支払いが写っています。"),
            ("unpaid", dict(self.clear_result(), is_payment=False), "支払いの写真ではありませんでした。"),
        ]
        for idx, (tag, result, message) in enumerate(cases, start=10):
            uid = self.make_user(tag)
            saved_paths = []
            orig_save = storage.save_receipt_image

            def spy_save(data):
                rel, size, dims = orig_save(data)
                saved_paths.append(rel)
                self.files.append(rel)
                return rel, size, dims

            storage.save_receipt_image = spy_save
            try:
                with mock_extractor(result):
                    res = self.post_photo(uid, upload_key(idx))
            finally:
                storage.save_receipt_image = orig_save

            self.assertEqual(res.status_code, 303, msg=tag)
            self.assertEqual(res.headers.get("location"), "/chat", msg=tag)
            self.assertEqual(len(db.fetch_all("SELECT * FROM receipts WHERE user_id = %s", (uid,))), 0, msg=tag)
            self.assertEqual(len(db.fetch_all("SELECT * FROM transactions WHERE user_id = %s", (uid,))), 0, msg=tag)
            msgs = db.fetch_all("SELECT * FROM chat_message WHERE user_id = %s", (uid,))
            self.assertEqual(len(msgs), 1, msg=tag)
            payload = json.loads(msgs[0]["payload"]) if isinstance(msgs[0]["payload"], str) else msgs[0]["payload"]
            self.assertEqual(payload.get("type"), "text", msg=tag)
            self.assertEqual(msgs[0]["body"], message, msg=tag)
            self.assertEqual(len(saved_paths), 1, msg=tag)
            self.assertFalse(os.path.exists(storage.absolute_path(saved_paths[0])), msg=tag)

    def test_unreadable_extract_raises_writes_zero_rows_and_no_500(self):
        uid = self.make_user("err")
        saved_paths = []
        orig_save = storage.save_receipt_image

        def spy_save(data):
            rel, size, dims = orig_save(data)
            saved_paths.append(rel)
            self.files.append(rel)
            return rel, size, dims

        storage.save_receipt_image = spy_save
        try:
            with mock_extractor(RuntimeError("vision down")):
                res = self.post_photo(uid, upload_key(20))
        finally:
            storage.save_receipt_image = orig_save

        self.assertEqual(res.status_code, 303)
        self.assertEqual(res.headers.get("location"), "/chat")
        self.assertEqual(len(db.fetch_all("SELECT * FROM receipts WHERE user_id = %s", (uid,))), 0)
        self.assertEqual(len(db.fetch_all("SELECT * FROM transactions WHERE user_id = %s", (uid,))), 0)
        msgs = db.fetch_all("SELECT * FROM chat_message WHERE user_id = %s", (uid,))
        self.assertEqual(len(msgs), 1)
        payload = json.loads(msgs[0]["payload"]) if isinstance(msgs[0]["payload"], str) else msgs[0]["payload"]
        self.assertEqual(payload.get("type"), "text")
        self.assertEqual(len(saved_paths), 1)
        self.assertFalse(os.path.exists(storage.absolute_path(saved_paths[0])))

    def test_injected_failure_in_insert_reply_rolls_back_and_removes_file(self):
        uid = self.make_user("rollback")
        saved_paths = []
        orig_save = storage.save_receipt_image
        orig_reply = service.insert_reply

        def spy_save(data):
            rel, size, dims = orig_save(data)
            saved_paths.append(rel)
            self.files.append(rel)
            return rel, size, dims

        def boom(*args, **kwargs):
            raise RuntimeError("injected reply failure")

        storage.save_receipt_image = spy_save
        service.insert_reply = boom
        try:
            with mock_extractor(self.clear_result()):
                with self.assertRaises(RuntimeError):
                    self.post_photo(uid, upload_key(30))
        finally:
            storage.save_receipt_image = orig_save
            service.insert_reply = orig_reply

        self.assertEqual(len(db.fetch_all("SELECT * FROM receipts WHERE user_id = %s", (uid,))), 0)
        self.assertEqual(len(db.fetch_all("SELECT * FROM transactions WHERE user_id = %s", (uid,))), 0)
        self.assertEqual(len(db.fetch_all("SELECT * FROM chat_message WHERE user_id = %s", (uid,))), 0)
        self.assertEqual(len(saved_paths), 1)
        self.assertFalse(os.path.exists(storage.absolute_path(saved_paths[0])))


if __name__ == "__main__":
    unittest.main()
