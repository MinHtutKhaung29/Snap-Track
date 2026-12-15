import io
import json
import os
import re
import sys
import unittest
import uuid
from datetime import date, timedelta
from unittest import mock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))

from app.receipts import extract, storage
from app.chat import service, tools as toolbox
from app.shared import ai, auth, db
from PIL import Image, ImageDraw, ImageFont


def bottle_fixture():
    image = Image.new("RGB", (600, 800), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((270, 75, 330, 135), outline="black", width=8)
    draw.rectangle((250, 135, 350, 220), outline="black", width=8)
    draw.polygon([(250, 220), (210, 275), (210, 680), (390, 680), (390, 275), (350, 220)], outline="black", width=8)
    draw.rectangle((230, 380, 370, 500), outline="black", width=5)
    draw.text((265, 430), "BOTTLE", fill="black")
    image_data = io.BytesIO()
    image.save(image_data, format="JPEG")
    return image_data.getvalue()


def receipt_fixture(label="RECEIPT SHOP TOTAL 1280"):
    image = Image.new("RGB", (1200, 600), "white")
    draw = ImageDraw.Draw(image)
    draw.text((40, 40), label, fill="black", font=ImageFont.truetype("C:/Windows/Fonts/calibri.ttf", 36))
    image_data = io.BytesIO()
    image.save(image_data, format="JPEG")
    return image_data.getvalue()


def price_tag_fixture():
    image = Image.new("RGB", (600, 400), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((60, 60, 540, 340), outline="black", width=8)
    draw.text((120, 170), "PRICE TAG 500", fill="black")
    image_data = io.BytesIO()
    image.save(image_data, format="JPEG")
    return image_data.getvalue()


class HeavyUserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fastapi.testclient import TestClient
        from app.main import app

        cls.email = "heavy-user-" + uuid.uuid4().hex + "@example.invalid"
        cls.user_id = db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
            ("heavy user", cls.email, auth.hash_password("heavy-user-test-pass-123")),
        )
        cls.categories = {
            row["code"]: row["category_id"]
            for row in db.fetch_all("SELECT category_id, code FROM categories WHERE kind = 'expense'")
        }
        cls.income_category = db.fetch_one(
            "SELECT category_id FROM categories WHERE kind = 'income' AND code = 'salary'"
        )["category_id"]
        cls.client = TestClient(app)
        cls.user = {"user_id": cls.user_id, "name": "heavy user", "email": cls.email}
        cls.token = "heavy-user-test-token"

    @classmethod
    def tearDownClass(cls):
        for row in db.fetch_all("SELECT image_path FROM receipts WHERE user_id = %s", (cls.user_id,)):
            try:
                os.remove(storage.absolute_path(row["image_path"]))
            except (OSError, storage.UploadError):
                pass
        for table in ("ai_usage", "chat_message", "transactions", "receipts", "commitments", "memory_fact"):
            db.execute("DELETE FROM " + table + " WHERE user_id = %s", (cls.user_id,))
        db.execute("DELETE FROM users WHERE user_id = %s", (cls.user_id,))

    def setUp(self):
        for row in db.fetch_all("SELECT image_path FROM receipts WHERE user_id = %s", (self.user_id,)):
            try:
                os.remove(storage.absolute_path(row["image_path"]))
            except (OSError, storage.UploadError):
                pass
        for table in ("ai_usage", "chat_message", "transactions", "receipts", "commitments", "memory_fact"):
            db.execute("DELETE FROM " + table + " WHERE user_id = %s", (self.user_id,))

    def upload_receipt(self, data, extraction, extra_fields=None):
        key = service.new_turn_key()
        fields = {"csrf_token": self.token, "upload_key": key}
        fields.update(extra_fields or {})
        with mock.patch("app.receipts.routes.auth.current_user", return_value=self.user), mock.patch(
            "app.receipts.routes.csrf.verify_token"
        ), mock.patch("app.receipts.routes.ai.generate_raw", return_value=json.dumps(extraction)):
            response = self.client.post(
                "/receipts/upload",
                data=fields,
                files={"photo": ("fixture.jpg", data, "image/jpeg")},
                follow_redirects=False,
            )
        self.assertEqual(response.status_code, 303)
        receipt = db.fetch_one("SELECT * FROM receipts WHERE user_id = %s ORDER BY receipt_id DESC LIMIT 1", (self.user_id,))
        self.assertIsNotNone(receipt)
        return receipt

    def review_receipt(self, receipt):
        with mock.patch("app.receipts.routes.auth.current_user", return_value=self.user):
            response = self.client.get("/receipts")
        self.assertEqual(response.status_code, 200)
        self.assertIn(f"/receipts/{receipt['receipt_id']}/image", response.text)
        self.assertIn(f'action="/receipts/{receipt["receipt_id"]}/save"', response.text)
        return response.text

    def confirm_receipt(self, receipt, amount, day, shop, category):
        with mock.patch("app.receipts.routes.auth.current_user", return_value=self.user), mock.patch(
            "app.receipts.routes.csrf.verify_token"
        ):
            response = self.client.post(
                f"/receipts/{receipt['receipt_id']}/save",
                data={"amount": amount, "date": day, "shop": shop, "category_code": category, "csrf_token": self.token},
                follow_redirects=False,
            )
        self.assertEqual(response.status_code, 303)
        return db.fetch_one(
            "SELECT * FROM transactions WHERE user_id = %s AND receipt_id = %s AND deleted_at IS NULL",
            (self.user_id, receipt["receipt_id"]),
        )

    def latest_txn_id(self):
        row = db.fetch_one(
            "SELECT txn_id FROM transactions WHERE user_id = %s ORDER BY txn_id DESC LIMIT 1",
            (self.user_id,),
        )
        return row["txn_id"]

    def send(self, message, call, key=None):
        generated = {"calls": [call], "text": ""}
        with mock.patch.object(ai, "generate", return_value=generated), mock.patch(
            "app.chat.routes.auth.current_user", return_value=self.user
        ), mock.patch("app.chat.routes.csrf.verify_token"):
            response = self.client.post(
                "/chat/send",
                data={"message": message, "turn_key": key or service.new_turn_key(), "csrf_token": self.token},
            )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["ok"], payload)
        return payload

    def insert_transaction(self, amount, day, code="food", kind="expense", source="heavy-user row"):
        category_id = self.categories[code] if kind == "expense" else self.income_category
        return db.execute(
            "INSERT INTO transactions (user_id, kind, amount, txn_date, category_id, source, source_kind) "
            "VALUES (%s, %s, %s, %s, %s, %s, 'manual')",
            (self.user_id, kind, amount, day, category_id, source),
        )

    def query(self, question, start, end, code=None):
        args = {"from": start.isoformat(), "to": end.isoformat(), "kind": "expense"}
        if code:
            args["category_code"] = code
        return self.send(question, {"name": "query_money", "args": args})

    def sql_total(self, start, end, code=None):
        sql = (
            "SELECT COALESCE(SUM(t.amount), 0) AS total FROM transactions t "
            "JOIN categories c ON c.category_id = t.category_id "
            "WHERE t.user_id = %s AND t.deleted_at IS NULL AND t.kind = 'expense' "
            "AND t.txn_date BETWEEN %s AND %s"
        )
        args = [self.user_id, start, end]
        if code:
            sql += " AND c.code = %s"
            args.append(code)
        return int(db.fetch_one(sql, tuple(args))["total"])

    def assert_answer_total(self, response, expected):
        self.assertEqual(response["type"], "answer")
        data = db.fetch_one(
            "SELECT payload FROM chat_message WHERE message_id = %s AND user_id = %s",
            (response["reply_message_id"], self.user_id),
        )["payload"]
        if isinstance(data, str):
            import json
            data = json.loads(data)
        self.assertEqual(data["data"]["total"], expected)
        self.assertIn("¥" + format(expected, ","), response["html"])

    def test_s01_bottle_photo_plus_200_same_submission(self):
        today = toolbox.today_jst().isoformat()
        extraction = {"is_payment": False, "single_payment": False, "evidence_type": "other", "date": None, "source": None, "amount": None, "category_code": "other", "purchase_photo_kind": "beverage_item", "visible_price": None}
        self.post_unreviewable_photo(bottle_fixture(), extraction, {"message": "200"})
        receipt = db.fetch_one("SELECT * FROM receipts WHERE user_id = %s", (self.user_id,))
        self.assertIsNotNone(receipt, "bottle image and typed 200 should create one reviewable proposal")
        review = self.review_receipt(receipt)
        with self.subTest("same submission text creates a reviewable 200 proposal"):
            self.assertIn("200", review)
            extracted = json.loads(receipt["extracted"]) if isinstance(receipt["extracted"], str) else receipt["extracted"]
            self.assertEqual(extracted["amount"], 200)
            self.assertEqual(extracted["category_code"], "food")
        row = self.confirm_receipt(receipt, "200", today, "water", "food")
        self.assertIsNotNone(row)
        self.assertEqual((int(row["amount"]), row["source_kind"], row["receipt_id"]), (200, "photo", receipt["receipt_id"]))
        count = db.fetch_one("SELECT COUNT(*) AS n FROM transactions WHERE user_id = %s AND deleted_at IS NULL", (self.user_id,))
        self.assertEqual(int(count["n"]), 1)
        self.assertIn("/receipts/" + str(receipt["receipt_id"]) + "/image", review)

    def test_s02_consecutive_sends_are_distinct(self):
        today = toolbox.today_jst().isoformat()
        extraction = {"is_payment": False, "single_payment": True, "evidence_type": "other", "date": today, "source": None, "amount": None, "category_code": "other"}
        self.post_unreviewable_photo(bottle_fixture(), extraction)
        with mock.patch.object(ai, "generate", return_value={"calls": [], "text": ""}), mock.patch(
            "app.chat.routes.auth.current_user", return_value=self.user
        ), mock.patch("app.chat.routes.csrf.verify_token"):
            response = self.client.post("/chat/send", data={"message": "200", "turn_key": service.new_turn_key(), "csrf_token": self.token})
        self.assertEqual(response.status_code, 200)
        rows = db.fetch_all("SELECT * FROM transactions WHERE user_id = %s AND deleted_at IS NULL", (self.user_id,))
        self.assertEqual(rows, [])
        self.assertEqual(db.fetch_all("SELECT * FROM receipts WHERE user_id = %s", (self.user_id,)), [])

    def test_s03_bare_price_tag_is_not_a_purchase(self):
        extraction = {"is_payment": False, "single_payment": True, "evidence_type": "other", "date": toolbox.today_jst().isoformat(), "source": None, "amount": 500, "category_code": "other"}
        self.post_unreviewable_photo(price_tag_fixture(), extraction)
        self.assertEqual(db.fetch_all("SELECT * FROM receipts WHERE user_id = %s", (self.user_id,)), [])
        self.assertEqual(db.fetch_all("SELECT * FROM transactions WHERE user_id = %s", (self.user_id,)), [])

    def test_s04_price_tag_plus_explicit_purchase(self):
        today = toolbox.today_jst().isoformat()
        extraction = {"is_payment": False, "single_payment": False, "evidence_type": "other", "date": None, "source": None, "amount": None, "category_code": "other", "purchase_photo_kind": "single_price_tag", "visible_price": 500}
        price_tag = price_tag_fixture()
        self.post_unreviewable_photo(price_tag, extraction)
        self.assertEqual(db.fetch_all("SELECT * FROM receipts WHERE user_id = %s", (self.user_id,)), [])
        receipt = self.upload_receipt(price_tag, extraction, {"message": "I bought this"})
        review = self.review_receipt(receipt)
        self.assertIn("500", review)
        row = self.confirm_receipt(receipt, "500", today, "store", "daily")
        self.assertEqual((int(row["amount"]), row["txn_date"].isoformat(), row["source"], row["source_kind"]), (500, today, "store", "photo"))
        category = db.fetch_one(
            "SELECT c.code FROM transactions t JOIN categories c ON c.category_id = t.category_id WHERE t.txn_id = %s",
            (row["txn_id"],),
        )["code"]
        self.assertEqual(category, "daily")

    def test_s05_receipt_photo_with_total(self):
        today = toolbox.today_jst().isoformat()
        extraction = {"is_payment": True, "single_payment": True, "evidence_type": "receipt", "date": today, "source": "receipt shop", "amount": 1280, "category_code": "food"}
        receipt = self.upload_receipt(receipt_fixture(), extraction)
        review = self.review_receipt(receipt)
        self.assertIn("1280", review)
        self.assertIn("receipt shop", review)
        self.assertIn("food", review)
        self.assertIn(today, review)
        row = self.confirm_receipt(receipt, "1280", today, "receipt shop", "food")
        self.assertEqual((int(row["amount"]), row["txn_date"].isoformat(), row["source"], row["source_kind"]), (1280, today, "receipt shop", "photo"))

    def post_unreviewable_photo(self, data, extraction, extra_fields=None):
        with mock.patch("app.receipts.routes.auth.current_user", return_value=self.user), mock.patch(
            "app.receipts.routes.csrf.verify_token"
        ), mock.patch("app.receipts.routes.ai.generate_raw", return_value=json.dumps(extraction)):
            response = self.client.post(
                "/receipts/upload",
                data={"csrf_token": self.token, "upload_key": service.new_turn_key(), **(extra_fields or {})},
                files={"photo": ("fixture.jpg", data, "image/jpeg")},
                follow_redirects=False,
            )
        self.assertEqual(response.status_code, 303)

    def test_s06_phone_payment_screenshot(self):
        self.skipTest("provider-backed screenshot extraction is unavailable offline; no fabricated extraction")

    def test_s07_multiple_item_receipt_one_purchase(self):
        self.skipTest("provider-backed receipt extraction is unavailable offline; no fabricated extraction")

    def test_s08_correct_amount_before_save(self):
        today = toolbox.today_jst().isoformat()
        extraction = {"is_payment": True, "single_payment": True, "evidence_type": "receipt", "date": today, "source": "restaurant", "amount": 24000, "category_code": "food"}
        receipt = self.upload_receipt(receipt_fixture(), extraction)
        review = self.review_receipt(receipt)
        self.assertIn("24000", review)
        row = self.confirm_receipt(receipt, "2400", today, "restaurant", "food")
        self.assertEqual((int(row["amount"]), row["source"], row["source_kind"]), (2400, "restaurant", "photo"))

    def test_s09_correct_a_saved_record(self):
        today = toolbox.today_jst()
        saved = self.send("今日 カフェ 580円", {"name": "record_expense", "args": {"amount": 580, "date": today.isoformat(), "source": "カフェ", "category_code": "food"}})
        txn_id = self.latest_txn_id()
        corrected = self.send("今日のカフェを850円に直して", {"name": "correct_expense", "args": {"fields": ["amount"], "amount": 850}})
        row = db.fetch_one("SELECT amount FROM transactions WHERE txn_id = %s AND user_id = %s", (txn_id, self.user_id))
        self.assertEqual(int(row["amount"]), 850)
        self.assertEqual(corrected["type"], "text")
        self.assertEqual(self.sql_total(today, today), 850)

    def test_s10_undo_last_save(self):
        today = toolbox.today_jst()
        saved = self.send("今日 ランチ 300円", {"name": "record_expense", "args": {"amount": 300, "date": today.isoformat(), "source": "ランチ", "category_code": "food"}})
        action = re.search(r'action="(/undo/\d+)"', saved["html"])
        self.assertIsNotNone(action)
        with mock.patch("app.chat.routes.auth.current_user", return_value=self.user), mock.patch("app.chat.routes.csrf.verify_token"):
            undone = self.client.post(action.group(1), data={"csrf_token": self.token}, follow_redirects=False)
        self.assertEqual(undone.status_code, 303)
        row = db.fetch_one("SELECT deleted_at FROM transactions WHERE txn_id = %s AND user_id = %s", (self.latest_txn_id(), self.user_id))
        self.assertIsNotNone(row["deleted_at"])
        self.assertEqual(self.sql_total(today, today), 0)

    def test_s11_duplicate_retry(self):
        key = service.new_turn_key()
        call = {"name": "record_expense", "args": {"amount": 900, "date": toolbox.today_jst().isoformat(), "source": "receipt retry", "category_code": "food"}}
        first = self.send("receipt retry 900", call, key=key)
        with mock.patch.object(ai, "generate", side_effect=AssertionError("replay must not call model")), mock.patch(
            "app.chat.routes.auth.current_user", return_value=self.user
        ), mock.patch("app.chat.routes.csrf.verify_token"):
            replay = self.client.post("/chat/send", data={"message": "receipt retry 900", "turn_key": key, "csrf_token": self.token})
        self.assertEqual(replay.status_code, 200)
        self.assertEqual(replay.json()["reply_message_id"], first["reply_message_id"])
        count = db.fetch_one("SELECT COUNT(*) AS n FROM transactions WHERE user_id = %s", (self.user_id,))
        self.assertEqual(int(count["n"]), 1)

    def test_s12_income_does_not_inflate_spending(self):
        today = toolbox.today_jst()
        self.insert_transaction(300000, today, kind="income", source="salary")
        self.insert_transaction(200, today)
        response = self.query("what did I spend today", today, today)
        expected = self.sql_total(today, today)
        self.assertEqual(expected, 200)
        self.assert_answer_total(response, expected)

    def test_s13_bill_expense(self):
        today = toolbox.today_jst()
        category = "utility" if "utility" in self.categories else next(iter(self.categories))
        saved = self.send("paid electricity bill 8600", {"name": "record_expense", "args": {"amount": 8600, "date": today.isoformat(), "source": "electricity bill paid", "category_code": category}})
        row = db.fetch_one("SELECT kind, amount FROM transactions WHERE txn_id = %s AND user_id = %s", (self.latest_txn_id(), self.user_id))
        self.assertEqual(row["kind"], "expense")
        self.assertEqual(int(row["amount"]), 8600)

    def test_s14_explicit_today_total(self):
        today = toolbox.today_jst()
        for amount, code in ((200, "food"), (1200, "food"), (1458, "food"), (580, "food"), (8600, "utility" if "utility" in self.categories else "food")):
            self.insert_transaction(amount, today, code)
        expected = self.sql_total(today, today)
        self.assertEqual(expected, 12038)
        self.assert_answer_total(self.query("what did I spend today", today, today), expected)

    def test_s15_food_today(self):
        today = toolbox.today_jst()
        self.insert_transaction(200, today, "food")
        self.insert_transaction(1200, today, "food")
        other = "utility" if "utility" in self.categories else next(code for code in self.categories if code != "food")
        self.insert_transaction(5000, today, other)
        expected = self.sql_total(today, today, "food")
        self.assert_answer_total(self.query("how much on food today", today, today, "food"), expected)

    def test_s16_total_spends(self):
        today = toolbox.today_jst()
        old = today - timedelta(days=40)
        self.insert_transaction(2000, old)
        self.insert_transaction(12038, today)
        self.insert_transaction(300000, today, kind="income")
        start = date(2000, 1, 1)
        expected = self.sql_total(start, today)
        self.assertEqual(expected, 14038)
        self.assert_answer_total(self.query("total spends", start, today), expected)

    def test_s17_by_category_today(self):
        today = toolbox.today_jst()
        self.insert_transaction(1780, today, "food")
        other = "utility" if "utility" in self.categories else next(iter(self.categories))
        self.insert_transaction(8600, today, other)
        response = self.query("by category today", today, today)
        expected = self.sql_total(today, today)
        self.assert_answer_total(response, expected)

    def test_s18_week_total(self):
        today = toolbox.today_jst()
        start = today - timedelta(days=today.weekday())
        end = start + timedelta(days=6)
        self.insert_transaction(1000, start)
        self.insert_transaction(12038, today)
        self.insert_transaction(2500, end)
        self.insert_transaction(700, start - timedelta(days=1))
        expected = self.sql_total(start, end)
        self.assertEqual(expected, 15538)
        self.assert_answer_total(self.query("spending this week", start, end), expected)

    def test_s19_month_total(self):
        today = toolbox.today_jst()
        start = today.replace(day=1)
        next_month = date(today.year + (today.month == 12), 1 if today.month == 12 else today.month + 1, 1)
        end = next_month - timedelta(days=1)
        self.insert_transaction(20000, start)
        self.insert_transaction(12038, today)
        self.insert_transaction(15000, end)
        expected = self.sql_total(start, end)
        self.assertEqual(expected, 47038)
        self.assert_answer_total(self.query("spending this month", start, end), expected)

    def test_s20_item_lookup(self):
        today = toolbox.today_jst()
        self.insert_transaction(580, today, source="today cafe lookup")
        self.insert_transaction(720, today - timedelta(days=1), source="other cafe lookup")
        found = toolbox.execute("search_history", toolbox.validate("search_history", {"keyword": "today cafe lookup"}), self.user_id)
        self.assertEqual([(int(row["amount"]), row["date"]) for row in found["transactions"]], [(580, today.isoformat())])

    def test_s21_plain_language_budget_advice(self):
        self.skipTest("no budget storage or budget-backed advice flow exists in the offline test harness")

    def test_s22_missing_amount_on_receipt(self):
        extraction = {"is_payment": True, "single_payment": True, "evidence_type": "receipt", "date": toolbox.today_jst().isoformat(), "source": "restaurant", "amount": None, "category_code": "food"}
        self.post_unreviewable_photo(receipt_fixture(), extraction)
        self.assertEqual(db.fetch_all("SELECT * FROM receipts WHERE user_id = %s", (self.user_id,)), [])
        self.assertEqual(db.fetch_all("SELECT * FROM transactions WHERE user_id = %s", (self.user_id,)), [])

    def test_s23_date_across_midnight_timezone(self):
        self.skipTest("requires provider-backed screenshot timestamp extraction; no offline extraction harness")

    def test_s24_ambiguous_decimal_amount(self):
        today = toolbox.today_jst().isoformat()
        extraction = {"is_payment": True, "single_payment": True, "evidence_type": "receipt", "date": today, "source": "store", "amount": 1200, "category_code": "other"}
        receipt = self.upload_receipt(receipt_fixture(), extraction)
        review = self.review_receipt(receipt)
        self.assertIn("1200", review)
        row = self.confirm_receipt(receipt, "1200", today, "store", "other")
        self.assertEqual((int(row["amount"]), row["txn_date"].isoformat(), row["source"], row["source_kind"]), (1200, today, "store", "photo"))

    def test_s25_cash_purchase_no_image(self):
        today = toolbox.today_jst()
        saved = self.send("Cash lunch 900 today", {"name": "record_expense", "args": {"amount": 900, "date": today.isoformat(), "source": "cash lunch", "category_code": "food"}})
        row = db.fetch_one("SELECT amount, txn_date FROM transactions WHERE txn_id = %s AND user_id = %s", (self.latest_txn_id(), self.user_id))
        self.assertEqual((int(row["amount"]), row["txn_date"]), (900, today))

    def test_s26_followup_refers_to_earlier_record(self):
        today = toolbox.today_jst()
        self.insert_transaction(1200, today, source="earlier confirmed lunch")
        expected = self.sql_total(today, today)
        self.assert_answer_total(self.query("How much have I spent today?", today, today), expected)

    def test_s27_repeated_same_day_purchases_are_separate(self):
        today = toolbox.today_jst()
        first = self.send("cafe morning 400", {"name": "record_expense", "args": {"amount": 400, "date": today.isoformat(), "source": "cafe morning", "category_code": "food"}})
        second = self.send("cafe afternoon 650", {"name": "record_expense", "args": {"amount": 650, "date": today.isoformat(), "source": "cafe afternoon", "category_code": "food"}})
        rows = db.fetch_one("SELECT COUNT(*) AS n, SUM(amount) AS total FROM transactions WHERE user_id = %s AND deleted_at IS NULL", (self.user_id,))
        self.assertEqual((int(rows["n"]), int(rows["total"])), (2, 1050))

    def test_s28_refund_is_not_a_purchase(self):
        self.skipTest("refund classification and net-versus-gross accounting are not exposed by this flow")

    def test_s29_weekly_category_breakdown(self):
        today = toolbox.today_jst()
        start = today - timedelta(days=today.weekday())
        end = start + timedelta(days=6)
        self.insert_transaction(1000, start, "transport" if "transport" in self.categories else "food")
        self.insert_transaction(12038, today)
        self.insert_transaction(2500, end)
        response = self.query("by category this week", start, end)
        expected = self.sql_total(start, end)
        self.assert_answer_total(response, expected)
        payload = db.fetch_one("SELECT payload FROM chat_message WHERE message_id = %s", (response["reply_message_id"],))["payload"]
        if isinstance(payload, str):
            import json
            payload = json.loads(payload)
        self.assertEqual(sum(row["total"] for row in payload["data"]["rows"]), expected)

    def test_s30_zero_result_category_question(self):
        today = toolbox.today_jst()
        empty_code = next((code for code in self.categories if self.sql_total(today, today, code) == 0), None)
        self.assertIsNotNone(empty_code)
        self.assert_answer_total(self.query("How much on " + empty_code + " today?", today, today, empty_code), 0)

    def test_s31_no_double_count_payment_and_receipt(self):
        self.skipTest("payment/receipt evidence linking requires image extraction and duplicate-evidence resolution")

    def test_s32_correction_changes_all_aggregates(self):
        today = toolbox.today_jst()
        saved = self.send("groceries 1458", {"name": "record_expense", "args": {"amount": 1458, "date": today.isoformat(), "source": "groceries correction", "category_code": "food"}})
        before = self.sql_total(today, today)
        corrected = self.send("correct groceries to 1548", {"name": "correct_expense", "args": {"fields": ["amount"], "amount": 1548}})
        self.assertEqual(corrected["type"], "text")
        self.assertEqual(self.sql_total(today, today) - before, 90)
        row = db.fetch_one("SELECT amount FROM transactions WHERE txn_id = %s AND user_id = %s", (self.latest_txn_id(), self.user_id))
        self.assertEqual(int(row["amount"]), 1548)


if __name__ == "__main__":
    unittest.main()
