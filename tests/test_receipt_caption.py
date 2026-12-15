import io
import json
import os
import sys
import unittest
import uuid
from unittest import mock

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))

from app.chat import tools
from app.main import app
from app.receipts import extract, storage
from app.shared import auth, db


class ReceiptCaptionContractTests(unittest.TestCase):
    def test_standalone_amounts_and_purchase_phrase(self):
        self.assertEqual(extract.parse_purchase_caption("¥１２,３００円"), ("amount", 12300))
        self.assertEqual(extract.parse_purchase_caption(" I BOUGHT THIS! "), ("purchase", None))
        self.assertEqual(extract.parse_purchase_caption("10000000"), ("amount", 10000000))
        for text in ("I bought this for 200", "about 200 yen", "200 and 300", "0", "10,00", "10000001", "9" * 5000, ""):
            with self.subTest(text=text):
                self.assertEqual(extract.parse_purchase_caption(text), (None, None))

    def test_proposal_requires_exact_nonpayment_evidence(self):
        valid = {"is_payment": False, "single_payment": False, "evidence_type": "other", "purchase_photo_kind": "single_item", "visible_price": None}
        self.assertTrue(extract.valid_caption_proposal(valid))
        for key, value in (("is_payment", True), ("single_payment", True), ("evidence_type", "receipt"), ("purchase_photo_kind", "ineligible")):
            with self.subTest(key=key):
                self.assertFalse(extract.valid_caption_proposal({**valid, key: value}))
        for value in (True, 1.5, 0, 10000001, None):
            self.assertFalse(extract.valid_yen_amount(value))
        for kind in ([], {}, True, None, 1):
            self.assertFalse(extract.valid_caption_proposal({**valid, "purchase_photo_kind": kind, "visible_price": None}))
        for changes in (
            {"visible_price": "500"},
            {"visible_price": True},
            {"visible_price": 0},
            {"visible_price": 10000001},
            {"visible_price": None},
        ):
            changed = {**valid, "visible_price": 500}
            changed.update(changes)
            if changes["visible_price"] is None:
                changed.pop("visible_price")
            self.assertFalse(extract.valid_caption_proposal(changed))


class ReceiptCaptionUploadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.email = "caption-" + uuid.uuid4().hex + "@example.invalid"
        cls.user_id = db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
            ("caption tester", cls.email, auth.hash_password("caption-test-password-123")),
        )
        cls.user = {"user_id": cls.user_id, "name": "caption tester", "email": cls.email}
        cls.token = "caption-test-csrf"

    @classmethod
    def tearDownClass(cls):
        for row in db.fetch_all("SELECT image_path FROM receipts WHERE user_id = %s", (cls.user_id,)):
            try:
                os.remove(storage.absolute_path(row["image_path"]))
            except (OSError, storage.UploadError):
                pass
        for table in ("ai_usage", "chat_message", "transactions", "receipts"):
            db.execute("DELETE FROM " + table + " WHERE user_id = %s", (cls.user_id,))
        db.execute("DELETE FROM users WHERE user_id = %s", (cls.user_id,))

    def setUp(self):
        for row in db.fetch_all("SELECT image_path FROM receipts WHERE user_id = %s", (self.user_id,)):
            try:
                os.remove(storage.absolute_path(row["image_path"]))
            except (OSError, storage.UploadError):
                pass
        for table in ("ai_usage", "chat_message", "transactions", "receipts"):
            db.execute("DELETE FROM " + table + " WHERE user_id = %s", (self.user_id,))
        self.today = tools.today_jst().isoformat()

    def image_bytes(self, label):
        image = Image.new("RGB", (600, 400), "white")
        draw = ImageDraw.Draw(image)
        draw.rectangle((60, 60, 540, 340), outline="black", width=8)
        draw.text((120, 170), label, fill="black")
        result = io.BytesIO()
        image.save(result, format="JPEG")
        return result.getvalue()

    def extraction(self, **values):
        result = {
            "is_payment": False,
            "single_payment": False,
            "evidence_type": "other",
            "date": None,
            "source": None,
            "amount": None,
            "category_code": "other",
            "purchase_photo_kind": "single_price_tag",
            "visible_price": 500,
        }
        result.update(values)
        return result

    def post_upload(self, photo, message=None, key=None, result=None, model_error=None):
        fields = {"csrf_token": self.token, "upload_key": key or uuid.uuid4().hex}
        if message is not None:
            fields["message"] = message
        generated = mock.patch(
            "app.receipts.routes.ai.generate_raw",
            side_effect=model_error or [json.dumps(result or self.extraction())],
        )
        with generated as call, mock.patch("app.receipts.routes.auth.current_user", return_value=self.user), mock.patch(
            "app.receipts.routes.csrf.verify_token"
        ):
            response = self.client.post(
                "/receipts/upload",
                data=fields,
                files={"photo": ("fixture.jpg", photo, "image/jpeg")},
                follow_redirects=False,
            )
        return response, call

    def test_s01_caption_upload_is_editable_and_saves_only_on_confirmation(self):
        response, call = self.post_upload(self.image_bytes("BOTTLE"), "200", result=self.extraction(purchase_photo_kind="beverage_item", visible_price=None))
        self.assertEqual((response.status_code, response.headers["location"], call.call_count), (303, "/receipts", 1))
        receipt = db.fetch_one("SELECT * FROM receipts WHERE user_id = %s", (self.user_id,))
        self.assertIsNotNone(receipt)
        self.assertEqual(db.fetch_all("SELECT * FROM transactions WHERE user_id = %s", (self.user_id,)), [])
        with mock.patch("app.receipts.routes.auth.current_user", return_value=self.user):
            review = self.client.get("/receipts").text
        self.assertIn('name="amount"', review)
        self.assertIn('name="date" value="' + self.today + '"', review)
        self.assertIn('name="category_code"', review)
        self.assertIn('value="food" selected', review)
        with mock.patch("app.receipts.routes.auth.current_user", return_value=self.user), mock.patch("app.receipts.routes.csrf.verify_token"):
            blank = self.client.post(
                f"/receipts/{receipt['receipt_id']}/save",
                data={"amount": "", "date": self.today, "shop": "", "category_code": "food", "csrf_token": self.token},
                follow_redirects=False,
            )
        self.assertEqual(blank.status_code, 400)
        self.assertEqual(db.fetch_all("SELECT * FROM transactions WHERE user_id = %s", (self.user_id,)), [])
        with mock.patch("app.receipts.routes.auth.current_user", return_value=self.user), mock.patch("app.receipts.routes.csrf.verify_token"):
            saved = self.client.post(
                f"/receipts/{receipt['receipt_id']}/save",
                data={"amount": "200", "date": self.today, "shop": "water", "category_code": "food", "csrf_token": self.token},
                follow_redirects=False,
            )
        self.assertEqual(saved.status_code, 303)
        rows = db.fetch_all("SELECT * FROM transactions WHERE user_id = %s AND deleted_at IS NULL", (self.user_id,))
        self.assertEqual(len(rows), 1)
        self.assertEqual((int(rows[0]["amount"]), rows[0]["source_kind"], rows[0]["receipt_id"]), (200, "photo", receipt["receipt_id"]))

    def test_multi_payment_refuses_caption_and_removes_file(self):
        before = {
            os.path.join(root, name)
            for root, _, names in os.walk(storage.UPLOAD_ROOT)
            for name in names
        }
        for extraction in (
            self.extraction(is_payment=True, single_payment=False, evidence_type="screenshot", purchase_photo_kind="ineligible", visible_price=None),
            self.extraction(is_payment=True, single_payment=False, evidence_type="screenshot", amount=2000, purchase_photo_kind="single_item", visible_price=500),
        ):
            response, call = self.post_upload(self.image_bytes("PAYMENTS"), "I bought this", result=extraction)
            self.assertEqual((response.status_code, response.headers["location"], call.call_count), (303, "/chat", 1))
            self.assertEqual(db.fetch_all("SELECT * FROM receipts WHERE user_id = %s", (self.user_id,)), [])
            self.assertEqual(db.fetch_all("SELECT * FROM transactions WHERE user_id = %s", (self.user_id,)), [])
        after = {
            os.path.join(root, name)
            for root, _, names in os.walk(storage.UPLOAD_ROOT)
            for name in names
        }
        self.assertEqual(after, before)

    def test_unsupported_or_duplicate_caption_does_not_opt_in_and_upload_replay_is_idempotent(self):
        photo = self.image_bytes("PRICE TAG 500")
        key = uuid.uuid4().hex
        unsupported, call = self.post_upload(photo, "I bought this for 200", key=key, result=self.extraction())
        self.assertEqual((unsupported.status_code, unsupported.headers["location"], call.call_count), (303, "/chat", 1))
        duplicate, duplicate_call = self.post_upload(photo, ["I bought this", "200"], result=self.extraction())
        self.assertEqual((duplicate.status_code, duplicate.headers["location"], duplicate_call.call_count), (303, "/chat", 1))
        eligible_key = uuid.uuid4().hex
        first, call = self.post_upload(photo, "I bought this", key=eligible_key, result=self.extraction())
        replay, second_call = self.post_upload(photo, "I bought this", key=eligible_key, result=self.extraction())
        self.assertEqual((first.status_code, first.headers["location"], call.call_count), (303, "/receipts", 1))
        self.assertEqual((replay.status_code, replay.headers["location"], second_call.call_count), (303, "/receipts", 0))
        self.assertEqual(len(db.fetch_all("SELECT * FROM receipts WHERE user_id = %s", (self.user_id,))), 1)
        self.assertEqual(db.fetch_all("SELECT * FROM transactions WHERE user_id = %s", (self.user_id,)), [])

    def test_overlong_numeric_caption_uses_ordinary_paid_upload_path(self):
        paid = {
            "is_payment": True,
            "single_payment": True,
            "evidence_type": "receipt",
            "date": self.today,
            "source": "shop",
            "amount": 680,
            "category_code": "food",
        }
        with mock.patch("app.receipts.routes.extract.read_receipt", wraps=extract.read_receipt) as read_receipt:
            response, call = self.post_upload(self.image_bytes("RECEIPT"), "9" * 5000, result=paid)
        self.assertEqual((response.status_code, response.headers["location"], call.call_count), (303, "/receipts", 1))
        self.assertEqual(read_receipt.call_args.kwargs, {})
        rows = db.fetch_all("SELECT * FROM receipts WHERE user_id = %s", (self.user_id,))
        self.assertEqual(len(rows), 1)
        self.assertEqual(db.fetch_all("SELECT * FROM transactions WHERE user_id = %s", (self.user_id,)), [])

    def test_malformed_purchase_proposals_remove_file_and_create_no_rows(self):
        before = {
            os.path.join(root, name)
            for root, _, names in os.walk(storage.UPLOAD_ROOT)
            for name in names
        }
        malformed = (
            {"purchase_photo_kind": [], "visible_price": 500},
            {"purchase_photo_kind": {}, "visible_price": 500},
            {"purchase_photo_kind": True, "visible_price": 500},
            {"purchase_photo_kind": None, "visible_price": 500},
            {"purchase_photo_kind": "unknown", "visible_price": 500},
            {"purchase_photo_kind": "single_item"},
            {"purchase_photo_kind": "single_item", "visible_price": "500"},
            {"purchase_photo_kind": "single_item", "visible_price": True},
            {"purchase_photo_kind": "single_item", "visible_price": 10000001},
        )
        for fields in malformed:
            with self.subTest(fields=fields):
                result = self.extraction()
                result.update(fields)
                if "visible_price" not in fields:
                    result.pop("visible_price")
                response, call = self.post_upload(self.image_bytes("ITEM"), "I bought this", result=result)
                self.assertEqual((response.status_code, response.headers["location"], call.call_count), (303, "/chat", 1))
                self.assertEqual(db.fetch_all("SELECT * FROM receipts WHERE user_id = %s", (self.user_id,)), [])
                self.assertEqual(db.fetch_all("SELECT * FROM transactions WHERE user_id = %s", (self.user_id,)), [])
        after = {
            os.path.join(root, name)
            for root, _, names in os.walk(storage.UPLOAD_ROOT)
            for name in names
        }
        self.assertEqual(after, before)

    def test_provider_failure_cannot_create_proposal(self):
        response, call = self.post_upload(self.image_bytes("BOTTLE"), "200", model_error=RuntimeError("provider unavailable"))
        self.assertEqual((response.status_code, response.headers["location"], call.call_count), (303, "/chat", 1))
        self.assertEqual(db.fetch_all("SELECT * FROM receipts WHERE user_id = %s", (self.user_id,)), [])
        self.assertEqual(db.fetch_all("SELECT * FROM transactions WHERE user_id = %s", (self.user_id,)), [])

    def test_ordinary_paid_upload_keeps_original_card_and_one_model_call(self):
        paid = {
            "is_payment": True,
            "single_payment": True,
            "evidence_type": "receipt",
            "date": self.today,
            "source": "shop",
            "amount": 680,
            "category_code": "food",
        }
        response, call = self.post_upload(self.image_bytes("RECEIPT"), result=paid)
        self.assertEqual((response.status_code, response.headers["location"], call.call_count), (303, "/receipts", 1))
        rows = db.fetch_all("SELECT * FROM receipts WHERE user_id = %s", (self.user_id,))
        self.assertEqual(len(rows), 1)
        self.assertEqual(db.fetch_all("SELECT * FROM transactions WHERE user_id = %s", (self.user_id,)), [])
        with mock.patch("app.receipts.routes.auth.current_user", return_value=self.user):
            review = self.client.get("/receipts").text
        self.assertIn('name="category_code" value="food"', review)
        self.assertNotIn('<select name="category_code"', review)


if __name__ == "__main__":
    unittest.main()
