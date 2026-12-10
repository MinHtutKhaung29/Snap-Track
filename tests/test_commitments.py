import json
import os
import re
import sys
import threading
import time
import unittest
import uuid
from datetime import date, timedelta
from unittest import mock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))

from app.chat import service, tools as toolbox
from app.commitments import store
from app.shared import ai, db


def make_user(label):
    email = "cmt-" + label + "-" + str(int(time.time() * 1000)) + "-" + uuid.uuid4().hex + "@example.invalid"
    return db.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
        ("commitment " + label, email, "x"),
    )


def count_rows(sql, params):
    return int(db.fetch_one(sql, params)["n"])


def csrf_value(html):
    match = re.search(r'name="csrf_token" value="([^"]+)"', html or "")
    return match.group(1) if match else ""


class CommitmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.user_id = make_user("owner")
        cls.other_id = make_user("other")
        cls.category_id = db.fetch_one(
            "SELECT category_id FROM categories WHERE kind = 'expense' AND code = 'food'"
        )["category_id"]

    @classmethod
    def tearDownClass(cls):
        for uid in (cls.user_id, cls.other_id):
            db.execute("DELETE FROM chat_message WHERE user_id = %s", (uid,))
            db.execute("DELETE FROM transactions WHERE user_id = %s", (uid,))
            db.execute("DELETE FROM commitments WHERE user_id = %s", (uid,))
            db.execute("DELETE FROM users WHERE user_id = %s", (uid,))
        left = count_rows(
            "SELECT (SELECT COUNT(*) FROM users WHERE user_id IN (%s, %s)) + "
            "(SELECT COUNT(*) FROM commitments WHERE user_id IN (%s, %s)) + "
            "(SELECT COUNT(*) FROM transactions WHERE user_id IN (%s, %s)) + "
            "(SELECT COUNT(*) FROM chat_message WHERE user_id IN (%s, %s)) AS n",
            (cls.user_id, cls.other_id) * 4,
        )
        if left:
            raise AssertionError("leftover fixture rows: " + str(left))

    def create_bill(self, user_id, title, amount, due_day, start_date, as_of=None):
        spec = {
            "kind": "bill",
            "title": title,
            "amount": amount,
            "total_amount": None,
            "months": None,
            "due_day": due_day,
            "start_date": start_date,
            "category_id": self.category_id,
            "category_name": "食費",
        }
        if as_of is not None:
            with mock.patch.object(store, "today_jst", return_value=as_of):
                with db.cursor(commit=True) as cur:
                    return store.create_commitment(cur, user_id, spec)
        with db.cursor(commit=True) as cur:
            return store.create_commitment(cur, user_id, spec)

    def create_installment(self, user_id, title, total, months, due_day, start_date, as_of=None):
        spec = {
            "kind": "installment",
            "title": title,
            "amount": total // months,
            "total_amount": total,
            "months": months,
            "due_day": due_day,
            "start_date": start_date,
            "category_id": self.category_id,
            "category_name": "食費",
        }
        if as_of is not None:
            with mock.patch.object(store, "today_jst", return_value=as_of):
                with db.cursor(commit=True) as cur:
                    return store.create_commitment(cur, user_id, spec)
        with db.cursor(commit=True) as cur:
            return store.create_commitment(cur, user_id, spec)

    def pay(self, user_id, commitment_id, as_of):
        with db.cursor(commit=True) as cur:
            return store.mark_paid(cur, user_id, commitment_id, as_of=as_of)

    def commitment_row(self, commitment_id):
        return db.fetch_one(
            "SELECT paid_count, status, start_date, next_due_date, due_day FROM commitments WHERE commitment_id = %s",
            (commitment_id,),
        )

    def txn_count(self, user_id):
        return count_rows(
            "SELECT COUNT(*) AS n FROM transactions WHERE user_id = %s AND deleted_at IS NULL",
            (user_id,),
        )

    def test_due_date_clamping_january_february_march(self):
        bill = self.create_bill(self.user_id, "家賃 31日", 85000, 31, date(2027, 1, 1), as_of=date(2027, 1, 1))
        self.assertEqual(bill["next_due_date"], date(2027, 1, 31))
        january = self.pay(self.user_id, bill["id"], date(2027, 1, 31))
        self.assertEqual(january["next_due_date"], "2027-02-28")
        february = self.pay(self.user_id, bill["id"], date(2027, 2, 28))
        self.assertEqual(february["next_due_date"], "2027-03-31")
        row = self.commitment_row(bill["id"])
        self.assertEqual(row["due_day"], 31)
        self.assertEqual(row["next_due_date"], date(2027, 3, 31))
        print(
            "due_day=31: 2027-01-31 -> "
            + january["next_due_date"]
            + " -> "
            + february["next_due_date"]
            + " (stored due_day="
            + str(row["due_day"])
            + ")"
        )

    def test_installment_remainder_sums_to_total(self):
        plan = self.create_installment(
            self.user_id, "冷蔵庫 6回払い", 100000, 6, 27, date(2026, 12, 1), as_of=date(2026, 12, 1)
        )
        self.assertEqual(plan["amount"], 16666)
        amounts = []
        for _ in range(6):
            due = self.commitment_row(plan["id"])["next_due_date"]
            amounts.append(self.pay(self.user_id, plan["id"], due)["amount"])
        self.assertEqual(amounts, [16666, 16666, 16666, 16666, 16666, 16670])
        self.assertEqual(sum(amounts), 100000)
        final = self.commitment_row(plan["id"])
        self.assertEqual((final["paid_count"], final["status"]), (6, "done"))
        self.assertEqual(final["next_due_date"], date(2027, 5, 27))
        live = db.fetch_one(
            "SELECT SUM(amount) AS total, COUNT(*) AS n FROM transactions "
            "WHERE user_id = %s AND commitment_id = %s AND deleted_at IS NULL",
            (self.user_id, plan["id"]),
        )
        self.assertEqual(int(live["total"]), 100000)
        self.assertEqual(int(live["n"]), 6)
        print("installment 100000/6: " + str(amounts) + " sum=" + str(sum(amounts)))

    def test_create_bill_writes_one_active_row_and_no_expense(self):
        before = self.txn_count(self.user_id)
        bill = self.create_bill(self.user_id, "通信費", 5000, 25, date(2026, 12, 1), as_of=date(2026, 12, 1))
        row = db.fetch_one(
            "SELECT kind, status, paid_count, next_due_date, months, total_amount, due_day "
            "FROM commitments WHERE commitment_id = %s AND user_id = %s",
            (bill["id"], self.user_id),
        )
        self.assertEqual(row["kind"], "bill")
        self.assertEqual(row["status"], "active")
        self.assertEqual(int(row["paid_count"]), 0)
        self.assertEqual(row["next_due_date"], date(2026, 12, 25))
        self.assertIsNone(row["months"])
        self.assertIsNone(row["total_amount"])
        self.assertEqual(int(row["due_day"]), 25)
        self.assertEqual(self.txn_count(self.user_id), before)

    def test_mark_paid_writes_one_linked_transaction_and_advances(self):
        bill = self.create_bill(self.user_id, "電気代", 7800, 5, date(2026, 11, 1), as_of=date(2026, 11, 1))
        before = self.txn_count(self.user_id)
        saved = self.pay(self.user_id, bill["id"], date(2026, 11, 20))
        txn = db.fetch_one(
            "SELECT user_id, commitment_id, kind, amount, txn_date, category_id, source_kind "
            "FROM transactions WHERE txn_id = %s",
            (saved["txn_id"],),
        )
        self.assertEqual(int(txn["user_id"]), self.user_id)
        self.assertEqual(int(txn["commitment_id"]), bill["id"])
        self.assertEqual(txn["kind"], "expense")
        self.assertEqual(int(txn["amount"]), 7800)
        self.assertEqual(txn["txn_date"], date(2026, 11, 20))
        self.assertEqual(int(txn["category_id"]), self.category_id)
        self.assertEqual(txn["source_kind"], "manual")
        self.assertEqual(self.txn_count(self.user_id), before + 1)
        row = self.commitment_row(bill["id"])
        self.assertEqual(int(row["paid_count"]), 1)
        self.assertEqual(row["status"], "active")
        self.assertEqual(row["next_due_date"], date(2026, 12, 5))

    def test_final_payment_marks_done_and_done_is_refused(self):
        plan = self.create_installment(
            self.user_id, "車検 2回払い", 50000, 2, 10, date(2026, 11, 1), as_of=date(2026, 11, 1)
        )
        self.pay(self.user_id, plan["id"], date(2026, 11, 10))
        last = self.pay(self.user_id, plan["id"], date(2026, 12, 10))
        self.assertEqual(last["status"], "done")
        row = self.commitment_row(plan["id"])
        self.assertEqual((int(row["paid_count"]), row["status"]), (2, "done"))
        self.assertEqual(row["next_due_date"], date(2026, 12, 10))
        before = self.txn_count(self.user_id)
        with self.assertRaises(store.CommitmentError) as caught:
            self.pay(self.user_id, plan["id"], date(2027, 1, 10))
        self.assertEqual(str(caught.exception), "commitment is not active")
        self.assertEqual(self.txn_count(self.user_id), before)

    def test_undo_restores_paid_count_and_due_date(self):
        bill = self.create_bill(self.user_id, "水道代", 4200, 10, date(2026, 11, 1), as_of=date(2026, 11, 1))
        saved = self.pay(self.user_id, bill["id"], date(2026, 11, 10))
        self.assertEqual(int(self.commitment_row(bill["id"])["paid_count"]), 1)
        self.assertEqual(service.undo_transaction(self.user_id, saved["txn_id"]), "undone")
        row = self.commitment_row(bill["id"])
        self.assertEqual(int(row["paid_count"]), 0)
        self.assertEqual(row["status"], "active")
        self.assertEqual(row["next_due_date"], date(2026, 11, 10))
        txn = db.fetch_one("SELECT deleted_at FROM transactions WHERE txn_id = %s", (saved["txn_id"],))
        self.assertIsNotNone(txn["deleted_at"])
        self.assertEqual(service.undo_transaction(self.user_id, saved["txn_id"]), "ignored")

    def test_foreign_commitment_is_refused(self):
        foreign = self.create_bill(
            self.other_id, "他人の家賃", 90000, 27, date(2026, 11, 1), as_of=date(2026, 11, 1)
        )
        before = self.txn_count(self.user_id)
        with self.assertRaises(store.CommitmentError) as caught:
            self.pay(self.user_id, foreign["id"], date(2026, 12, 1))
        self.assertEqual(str(caught.exception), "commitment not found")
        self.assertEqual(self.txn_count(self.user_id), before)
        row = self.commitment_row(foreign["id"])
        self.assertEqual((int(row["paid_count"]), row["status"]), (0, "active"))

    def test_tool_declarations_and_strict_validation(self):
        self.assertEqual(
            [decl["name"] for decl in toolbox.TOOL_DECLS],
            [
                "record_expense",
                "record_income",
                "query_money",
                "create_bill",
                "create_installment",
                "list_commitments",
                "mark_paid",
                "ask_user",
                "save_fact",
                "search_history",
                "correct_expense",
            ],
        )
        today = toolbox.today_jst()
        bill = {
            "title": "電気代",
            "amount": 85000,
            "due_day": 27,
            "start_date": today.isoformat(),
            "category_code": "utility",
        }
        cases = [
            ("create_bill", [], "arguments must be an object"),
            ("create_bill", dict(bill, user_id=1), "unexpected argument: user_id"),
            ("create_bill", {k: v for k, v in bill.items() if k != "due_day"}, "missing argument: due_day"),
            ("create_bill", dict(bill, amount="85000"), "amount must be an integer"),
            ("create_bill", dict(bill, amount=0), "amount must be positive"),
            ("create_bill", dict(bill, amount=10000001), "amount is implausibly large"),
            ("create_bill", dict(bill, due_day=32), "due_day must be an integer from 1 to 31"),
            ("create_bill", dict(bill, start_date="2027/01/01"), "start_date must be YYYY-MM-DD"),
            ("create_bill", dict(bill, start_date="2027-02-30"), "start_date must be YYYY-MM-DD"),
            (
                "create_bill",
                dict(bill, start_date=date(today.year + 2, 1, 1).isoformat()),
                "start_date must be within 12 months of today",
            ),
            (
                "create_bill",
                dict(bill, category_code="rent"),
                "category_code must be a seeded expense category",
            ),
            (
                "create_installment",
                {
                    "title": "冷蔵庫",
                    "total_amount": 3,
                    "months": 6,
                    "due_day": 27,
                    "start_date": today.isoformat(),
                    "category_code": "daily",
                },
                "total_amount must be at least months",
            ),
            (
                "create_installment",
                {
                    "title": "冷蔵庫",
                    "total_amount": 100000,
                    "months": 25,
                    "due_day": 27,
                    "start_date": today.isoformat(),
                    "category_code": "daily",
                },
                "months must be an integer from 1 to 24",
            ),
            ("list_commitments", {"status": "pending"}, "status must be active, done, or canceled"),
            ("list_commitments", {"status": None}, "status must be active, done, or canceled"),
            ("mark_paid", {"commitment_id": 0}, "commitment_id must be an integer from 1 to 4294967295"),
            ("mark_paid", {"commitment_id": "1"}, "commitment_id must be an integer from 1 to 4294967295"),
        ]
        for name, args, expected in cases:
            with self.assertRaises(toolbox.ToolError) as caught:
                toolbox.validate(name, args)
            self.assertEqual(str(caught.exception), expected)
        self.assertEqual(toolbox.validate("list_commitments", {}), {"status": "active"})
        normalized = toolbox.validate("create_bill", bill)
        self.assertEqual((normalized["kind"], normalized["amount"]), ("bill", 85000))
        self.assertEqual(normalized["category"]["category_name"], "光熱費")

    def test_store_floors_new_first_due_in_jst(self):
        frozen = date(2026, 11, 28)
        self.assertEqual(
            store.new_schedule_dates(date(2026, 11, 1), 25, frozen),
            (date(2026, 11, 28), date(2026, 12, 25)),
        )
        self.assertEqual(
            store.new_schedule_dates(date(2026, 11, 1), 28, frozen),
            (date(2026, 11, 28), date(2026, 11, 28)),
        )
        self.assertEqual(
            store.new_schedule_dates(date(2026, 11, 1), 30, frozen),
            (date(2026, 11, 28), date(2026, 11, 30)),
        )
        self.assertEqual(
            store.new_schedule_dates(date(2027, 1, 1), 25, frozen),
            (date(2027, 1, 1), date(2027, 1, 25)),
        )
        with mock.patch.object(store, "today_jst", return_value=frozen):
            bill = self.create_bill(self.user_id, "フロア確認 家賃", 80000, 25, date(2026, 11, 1))
            plan = self.create_installment(self.user_id, "フロア確認 分割", 60000, 6, 25, date(2026, 11, 1))
            same_day = self.create_bill(self.user_id, "当日確認", 5000, 28, date(2026, 11, 1))
            later_month = self.create_bill(self.user_id, "月末確認", 5000, 30, date(2026, 11, 1))
            future = self.create_bill(self.user_id, "未来開始確認", 5000, 25, date(2027, 1, 1))
        self.assertEqual((bill["start_date"], bill["next_due_date"]), (frozen, date(2026, 12, 25)))
        self.assertEqual((plan["start_date"], plan["next_due_date"]), (frozen, date(2026, 12, 25)))
        self.assertEqual((same_day["start_date"], same_day["next_due_date"]), (frozen, date(2026, 11, 28)))
        self.assertEqual((later_month["start_date"], later_month["next_due_date"]), (frozen, date(2026, 11, 30)))
        self.assertEqual((future["start_date"], future["next_due_date"]), (date(2027, 1, 1), date(2027, 1, 25)))
        stored = self.commitment_row(bill["id"])
        self.assertEqual((stored["start_date"], stored["next_due_date"]), (frozen, date(2026, 12, 25)))
        paid = self.pay(self.user_id, bill["id"], date(2026, 12, 25))
        self.assertEqual(paid["next_due_date"], "2027-01-25")
        self.assertEqual(service.undo_transaction(self.user_id, paid["txn_id"]), "undone")
        restored = self.commitment_row(bill["id"])
        self.assertEqual(restored["next_due_date"], date(2026, 12, 25))

    def test_rent_category_is_deterministic(self):
        frozen = date(2026, 11, 28)
        with mock.patch.object(toolbox, "today_jst", return_value=frozen):
            for title in ("家賃", "マンション賃料", "Rent", "　ｒｅｎｔ　"):
                for code in ("daily", "utility", "other"):
                    bill = toolbox.validate(
                        "create_bill",
                        {
                            "title": title,
                            "amount": 80000,
                            "due_day": 25,
                            "start_date": "2026-11-28",
                            "category_code": code,
                        },
                    )
                    self.assertEqual(bill["title"], title.strip())
                    self.assertEqual(bill["category"]["code"], "other")
                    self.assertEqual(bill["category"]["category_name"], "その他")
                    plan = toolbox.validate(
                        "create_installment",
                        {
                            "title": title,
                            "total_amount": 240000,
                            "months": 3,
                            "due_day": 25,
                            "start_date": "2026-11-28",
                            "category_code": code,
                        },
                    )
                    self.assertEqual(plan["title"], title.strip())
                    self.assertEqual(plan["category"]["code"], "other")
                    self.assertEqual(plan["category"]["category_name"], "その他")
            electric = toolbox.validate(
                "create_bill",
                {
                    "title": "電気代",
                    "amount": 7500,
                    "due_day": 25,
                    "start_date": "2026-11-28",
                    "category_code": "utility",
                },
            )
            self.assertEqual(electric["category"]["code"], "utility")
            self.assertEqual(electric["category"]["category_name"], "光熱費")
            for non_rent in ("家賃保証料", "家賃補助", "賃料保証", "賃料補助", "rent insurance"):
                item = toolbox.validate(
                    "create_bill",
                    {
                        "title": non_rent,
                        "amount": 10000,
                        "due_day": 25,
                        "start_date": "2026-11-28",
                        "category_code": "daily",
                    },
                )
                self.assertEqual(item["category"]["code"], "daily")
                self.assertEqual(item["category"]["category_name"], "日用品")
            for bad_code in ("rent", "salary"):
                with self.assertRaises(toolbox.ToolError) as caught:
                    toolbox.validate(
                        "create_bill",
                        {
                            "title": "家賃",
                            "amount": 80000,
                            "due_day": 25,
                            "start_date": "2026-11-28",
                            "category_code": bad_code,
                        },
                    )
                self.assertEqual(str(caught.exception), "category_code must be a seeded expense category")


class CommitmentRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fastapi.testclient import TestClient

        from app.main import app
        from app.shared import auth

        cls.category_id = db.fetch_one(
            "SELECT category_id FROM categories WHERE kind = 'expense' AND code = 'other'"
        )["category_id"]
        cls.email = "cmt-route-" + uuid.uuid4().hex + "@example.invalid"
        cls.password = "commitment-pass-123"
        cls.user_id = db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
            ("route owner", cls.email, auth.hash_password(cls.password)),
        )
        cls.other_email = "cmt-route-other-" + uuid.uuid4().hex + "@example.invalid"
        cls.other_user_id = db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
            ("route other", cls.other_email, auth.hash_password(cls.password)),
        )
        cls.client = TestClient(app)
        token = csrf_value(cls.client.get("/login").text)
        cls.client.post(
            "/login", data={"email": cls.email, "password": cls.password, "csrf_token": token}
        )
        cls.token = csrf_value(cls.client.get("/commitments").text)
        cls.other_client = TestClient(app)
        other_token = csrf_value(cls.other_client.get("/login").text)
        cls.other_client.post(
            "/login", data={"email": cls.other_email, "password": cls.password, "csrf_token": other_token}
        )
        cls.other_token = csrf_value(cls.other_client.get("/chat").text)

    @classmethod
    def tearDownClass(cls):
        for uid in (cls.user_id, cls.other_user_id):
            db.execute("DELETE FROM ai_usage WHERE user_id = %s", (uid,))
            db.execute("DELETE FROM chat_message WHERE user_id = %s", (uid,))
            db.execute("DELETE FROM transactions WHERE user_id = %s", (uid,))
            db.execute("DELETE FROM commitments WHERE user_id = %s", (uid,))
            db.execute("DELETE FROM users WHERE user_id = %s", (uid,))

    def make_due_bill(self, title):
        today = store.today_jst()
        with db.cursor(commit=True) as cur:
            return store.create_commitment(
                cur,
                self.user_id,
                {
                    "kind": "bill",
                    "title": title,
                    "amount": 85000,
                    "total_amount": None,
                    "months": None,
                    "due_day": today.day,
                    "start_date": today.replace(day=1),
                    "category_id": self.category_id,
                    "category_name": "その他",
                },
            )

    def test_anonymous_get_redirects_to_login(self):
        from fastapi.testclient import TestClient

        from app.main import app

        response = TestClient(app).get("/commitments", follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["location"], "/login")

    def test_due_page_lists_row_and_escapes_title(self):
        bill = self.make_due_bill("<script>alert(1)</script>")
        page = self.client.get("/commitments")
        self.assertEqual(page.status_code, 200)
        self.assertIn("支払い予定", page.text)
        self.assertIn("毎月の支払い", page.text)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", page.text)
        self.assertNotIn("<script>alert(1)</script>", page.text)
        self.assertIn("¥85,000", page.text)
        self.assertIn(bill["next_due_date_label"], page.text)
        self.assertIn("支払ったら、チャットで支払い名を教えてください。", page.text)
        self.assertNotIn('/commitments/{}/pay'.format(bill["id"]), page.text)
        self.assertNotIn("/pay", page.text)
        main_html = page.text.split("<main", 1)[1].split("</main>", 1)[0]
        self.assertNotIn("<form", main_html)
        self.assertNotIn("<button", main_html)
        self.assertNotIn("支払った</button>", main_html)
        list_html = main_html.split('<ul class="commitment-list">', 1)[1].split("</ul>", 1)[0]
        self.assertNotIn("<a ", list_html)
        self.assertNotIn("href=", list_html)

    def test_due_page_and_legacy_proposal_have_no_forms_or_buttons(self):
        bill = self.make_due_bill("保存済み家賃")
        msg_id = service.store(
            self.user_id,
            "assistant",
            "この支払い予定を作りますか？",
            {
                "type": "commitment_proposal",
                "status": "pending",
                "preview": {
                    "title": "旧提案家賃",
                    "amount": 12000,
                    "category": "光熱費",
                    "schedule_label": "毎月10日",
                    "first_due_date_label": "2026年12月10日",
                },
            },
        )
        page = self.client.get("/commitments")
        self.assertEqual(page.status_code, 200)
        main_html = page.text.split("<main", 1)[1].split("</main>", 1)[0]
        self.assertIn(bill["title"], main_html)
        self.assertEqual(main_html.count("<form"), 0)
        self.assertEqual(main_html.count("<button"), 0)
        chat_page = self.client.get("/chat")
        self.assertEqual(chat_page.status_code, 200)
        self.assertIn("この記録は保存されていません。（旧提案家賃）", chat_page.text)
        self.assertNotIn("/chat/confirm/{}".format(msg_id), chat_page.text)
        self.assertNotIn("/chat/cancel/{}".format(msg_id), chat_page.text)

    def test_chat_page_renders_with_commitments_link(self):
        page = self.client.get("/chat")
        self.assertEqual(page.status_code, 200)
        self.assertIn('href="/commitments"', page.text)

    def test_pay_requires_csrf_and_a_fresh_snapshot(self):
        bill = self.make_due_bill("ルート確認 家賃")
        due = bill["next_due_date"].isoformat()
        url = "/commitments/{}/pay".format(bill["id"])
        no_csrf = self.client.post(
            url,
            data={"expected_due_date": due, "expected_last_txn_id": "0"},
            follow_redirects=False,
        )
        self.assertEqual(no_csrf.status_code, 403)
        stale = self.client.post(
            url,
            data={"csrf_token": self.token, "expected_due_date": "2000-01-01", "expected_last_txn_id": "0"},
            follow_redirects=False,
        )
        self.assertEqual(stale.status_code, 303)
        self.assertEqual(stale.headers["location"], "/commitments?error=stale")
        self.assertEqual(
            count_rows(
                "SELECT COUNT(*) AS n FROM transactions WHERE user_id = %s", (self.user_id,)
            ),
            0,
        )
        paid = self.client.post(
            url,
            data={"csrf_token": self.token, "expected_due_date": due, "expected_last_txn_id": "0"},
            follow_redirects=False,
        )
        self.assertEqual(paid.status_code, 303)
        linked = db.fetch_one(
            "SELECT txn_id FROM transactions WHERE user_id = %s AND commitment_id = %s",
            (self.user_id, bill["id"]),
        )
        self.assertIsNotNone(linked)
        self.assertEqual(paid.headers["location"], "/commitments?paid={}".format(linked["txn_id"]))
        row = db.fetch_one(
            "SELECT paid_count FROM commitments WHERE commitment_id = %s", (bill["id"],)
        )
        self.assertEqual(int(row["paid_count"]), 1)

    def test_chat_commitments_undo_route(self):
        from fastapi.testclient import TestClient

        from app.main import app

        today = store.today_jst()
        key = service.new_turn_key()
        call = {
            "calls": [
                {
                    "name": "create_bill",
                    "args": {
                        "title": "家賃",
                        "amount": 80000,
                        "due_day": 25,
                        "start_date": today.isoformat(),
                        "category_code": "daily",
                    },
                }
            ],
            "text": "",
        }
        with mock.patch.object(ai, "generate", return_value=call):
            sent = self.client.post(
                "/chat/send",
                data={"message": "毎月25日 家賃 80000円", "turn_key": key, "csrf_token": self.token},
            )
        self.assertEqual(sent.status_code, 200)
        body = sent.json()
        self.assertTrue(body["ok"])
        self.assertEqual(body["type"], "commitment")
        reply_id = body["reply_message_id"]
        self.assertIn("¥80,000", body["html"])
        self.assertIn("家賃", body["html"])
        self.assertIn("その他", body["html"])
        self.assertIn("毎月25日", body["html"])
        self.assertIn("初回", body["html"])
        self.assertIn("/chat/commitments/undo/{}".format(reply_id), body["html"])
        self.assertIn("元に戻す", body["html"])
        self.assertNotIn("取り消す", body["html"])
        self.assertNotIn("/chat/confirm/", body["html"])
        self.assertNotIn("/undo/", body["html"].replace("/chat/commitments/undo/", ""))

        page = self.client.get("/chat")
        self.assertEqual(page.status_code, 200)
        self.assertIn("¥80,000", page.text)
        self.assertIn("/chat/commitments/undo/{}".format(reply_id), page.text)
        self.assertIn("その他", page.text)

        reply_row = db.fetch_one("SELECT payload FROM chat_message WHERE message_id = %s", (reply_id,))
        commitment_id = json.loads(reply_row["payload"])["commitment"]["id"]
        undo_url = "/chat/commitments/undo/{}".format(reply_id)

        no_csrf = self.client.post(undo_url, follow_redirects=False)
        self.assertEqual(no_csrf.status_code, 403)

        anon = TestClient(app)
        anon_csrf = csrf_value(anon.get("/login").text)
        anon_resp = anon.post(undo_url, data={"csrf_token": anon_csrf}, follow_redirects=False)
        self.assertEqual(anon_resp.status_code, 303)
        self.assertEqual(anon_resp.headers["location"], "/login")

        foreign = self.other_client.post(
            undo_url, data={"csrf_token": self.other_token}, follow_redirects=False
        )
        self.assertEqual(foreign.status_code, 303)
        self.assertEqual(foreign.headers["location"], "/chat")
        self.assertEqual(
            db.fetch_one("SELECT status FROM commitments WHERE commitment_id = %s", (commitment_id,))["status"],
            "active",
        )

        undone = self.client.post(undo_url, data={"csrf_token": self.token}, follow_redirects=False)
        self.assertEqual(undone.status_code, 303)
        self.assertEqual(undone.headers["location"], "/chat")
        self.assertEqual(
            db.fetch_one("SELECT status FROM commitments WHERE commitment_id = %s", (commitment_id,))["status"],
            "canceled",
        )

        again = self.client.post(undo_url, data={"csrf_token": self.token}, follow_redirects=False)
        self.assertEqual(again.status_code, 303)
        self.assertEqual(again.headers["location"], "/chat")
        self.assertEqual(
            db.fetch_one("SELECT status FROM commitments WHERE commitment_id = %s", (commitment_id,))["status"],
            "canceled",
        )

        with mock.patch.object(ai, "generate", side_effect=ai.AIError("http_500", "no model")):
            replayed = self.client.post(
                "/chat/send",
                data={"message": "毎月25日 家賃 80000円", "turn_key": key, "csrf_token": self.token},
            )
        self.assertEqual(replayed.status_code, 200)
        replayed_body = replayed.json()
        self.assertTrue(replayed_body["ok"])
        self.assertEqual(replayed_body["type"], "commitment_undone")
        self.assertEqual(replayed_body["reply_message_id"], reply_id)
        self.assertIn("取り消し済み", replayed_body["html"])
        self.assertNotIn("<form", replayed_body["html"])
        self.assertNotIn("取り消す", replayed_body["html"])
        self.assertNotIn("元に戻す", replayed_body["html"])


class ChatCommitmentFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.user_id = make_user("chat")
        cls.other_id = make_user("chatother")
        cls.category_id = db.fetch_one(
            "SELECT category_id FROM categories WHERE kind = 'expense' AND code = 'utility'"
        )["category_id"]

    @classmethod
    def tearDownClass(cls):
        for uid in (cls.user_id, cls.other_id):
            db.execute("DELETE FROM ai_usage WHERE user_id = %s", (uid,))
            db.execute("DELETE FROM chat_message WHERE user_id = %s", (uid,))
            db.execute("DELETE FROM transactions WHERE user_id = %s", (uid,))
            db.execute("DELETE FROM commitments WHERE user_id = %s", (uid,))
            db.execute("DELETE FROM users WHERE user_id = %s", (uid,))
        left = count_rows(
            "SELECT (SELECT COUNT(*) FROM users WHERE user_id IN (%s, %s)) + "
            "(SELECT COUNT(*) FROM commitments WHERE user_id IN (%s, %s)) + "
            "(SELECT COUNT(*) FROM transactions WHERE user_id IN (%s, %s)) + "
            "(SELECT COUNT(*) FROM chat_message WHERE user_id IN (%s, %s)) AS n",
            (cls.user_id, cls.other_id) * 4,
        )
        if left:
            raise AssertionError("leftover fixture rows: " + str(left))

    def make_due_bill(self, user_id, title):
        today = store.today_jst()
        with db.cursor(commit=True) as cur:
            return store.create_commitment(
                cur,
                user_id,
                {
                    "kind": "bill",
                    "title": title,
                    "amount": 85000,
                    "total_amount": None,
                    "months": None,
                    "due_day": today.day,
                    "start_date": today.replace(day=1),
                    "category_id": self.category_id,
                    "category_name": "光熱費",
                },
            )

    def last_message(self, user_id):
        return db.fetch_one(
            "SELECT message_id FROM chat_message WHERE user_id = %s ORDER BY message_id DESC LIMIT 1",
            (user_id,),
        )["message_id"]

    def commitment_row(self, commitment_id):
        return db.fetch_one(
            "SELECT paid_count, status, next_due_date FROM commitments WHERE commitment_id = %s",
            (commitment_id,),
        )

    def txn_count(self, user_id):
        return count_rows("SELECT COUNT(*) AS n FROM transactions WHERE user_id = %s", (user_id,))

    def test_payment_proposal_remains_plain_text_and_typed_payment_saves_and_undoes(self):
        bill = self.make_due_bill(self.user_id, "家賃チャット")
        self.assertEqual(service.propose_payment(self.user_id, {"commitment_id": bill["id"]})["type"], "proposal")
        message_id = self.last_message(self.user_id)
        row = db.fetch_one(
            "SELECT message_id, role, body, payload FROM chat_message WHERE message_id = %s",
            (message_id,),
        )
        row["payload"] = json.loads(row["payload"])
        from app.main import app

        card = app.state.templates.env.get_template("_commitment_msg.html").render(
            m=row, csrf_token="t", categories=[]
        )
        self.assertIn("この記録は保存されていません。", card)
        self.assertNotIn("<form", card)
        self.assertNotIn("<button", card)
        self.assertNotIn("/chat/confirm/{}".format(message_id), card)

        due = self.commitment_row(bill["id"])["next_due_date"]
        before_txns = self.txn_count(self.user_id)
        key = service.new_turn_key()
        anchor = service.claim_turn(self.user_id, key, "支払いました")
        result = {
            "calls": [{"name": "mark_paid", "args": {"commitment_id": bill["id"]}}],
            "text": "",
        }
        with mock.patch.object(toolbox, "today_jst", return_value=due):
            outcome = service.prepare_turn(self.user_id, "支払いました", due, result)
            self.assertEqual(outcome["kind"], "payment")
            finished = service.finish_turn(self.user_id, anchor, outcome)
        self.assertTrue(finished["ok"])
        self.assertEqual(self.txn_count(self.user_id), before_txns + 1)
        self.assertEqual(int(self.commitment_row(bill["id"])["paid_count"]), 1)
        saved_card = db.fetch_one(
            "SELECT payload FROM chat_message WHERE message_id = %s", (finished["reply_message_id"],)
        )
        self.assertEqual(json.loads(saved_card["payload"])["type"], "saved")
        self.assertEqual(service.undo_transaction(self.user_id, finished["txn_id"]), "undone")
        gone = db.fetch_one(
            "SELECT deleted_at FROM transactions WHERE txn_id = %s", (finished["txn_id"],)
        )
        self.assertIsNotNone(gone["deleted_at"])
        restored = self.commitment_row(bill["id"])
        self.assertEqual(int(restored["paid_count"]), 0)
        self.assertEqual(restored["next_due_date"], due)

    def test_invented_and_foreign_commitment_ids_are_refused(self):
        foreign = self.make_due_bill(self.other_id, "他人の水道代")
        before = count_rows(
            "SELECT COUNT(*) AS n FROM transactions WHERE user_id = %s", (self.user_id,)
        )
        self.assertEqual(service.propose_payment(self.user_id, {"commitment_id": 4294967295}), {"ok": False, "error": "not_found"})
        self.assertEqual(service.propose_payment(self.user_id, {"commitment_id": foreign["id"]}), {"ok": False, "error": "not_found"})
        after = count_rows(
            "SELECT COUNT(*) AS n FROM transactions WHERE user_id = %s", (self.user_id,)
        )
        self.assertEqual((before, after), (0, 0))

    def test_creation_proposal_creates_schedule_only_after_confirm(self):
        today = store.today_jst()
        raw = {
            "title": "冷蔵庫 チャット",
            "total_amount": 100000,
            "months": 6,
            "due_day": 27,
            "start_date": today.isoformat(),
            "category_code": "daily",
        }
        normalized = toolbox.validate("create_installment", raw)
        service.propose_creation(self.user_id, "create_installment", raw, normalized)
        self.assertEqual(
            count_rows(
                "SELECT COUNT(*) AS n FROM commitments WHERE user_id = %s AND title = %s",
                (self.user_id, "冷蔵庫 チャット"),
            ),
            0,
        )
        message_id = self.last_message(self.user_id)
        from app.main import app

        proposal_row = db.fetch_one(
            "SELECT message_id, role, body, payload, created_at FROM chat_message WHERE message_id = %s",
            (message_id,),
        )
        proposal_row["payload"] = json.loads(proposal_row["payload"])
        proposal_card = app.state.templates.env.get_template("_commitment_msg.html").render(
            m=proposal_row, csrf_token="t", categories=[]
        )
        self.assertIn("この記録は保存されていません。", proposal_card)
        self.assertIn("冷蔵庫 チャット", proposal_card)
        self.assertNotIn("<form", proposal_card)
        self.assertNotIn("<button", proposal_card)
        self.assertNotIn("作りますか", proposal_card)
        self.assertNotIn("作成する", proposal_card)
        self.assertNotIn("やめる", proposal_card)
        self.assertNotIn("/chat/confirm/", proposal_card)
        self.assertNotIn("/chat/cancel/", proposal_card)
        xss_card = app.state.templates.env.get_template("_commitment_msg.html").render(
            m={
                "message_id": 999999,
                "body": "",
                "created_at": None,
                "payload": {
                    "type": "commitment_proposal",
                    "status": "pending",
                    "preview": {"title": "<script>alert(1)</script>"},
                },
            },
            csrf_token="t",
            categories=[],
        )
        self.assertIn("この記録は保存されていません。", xss_card)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", xss_card)
        self.assertNotIn("<script>alert(1)</script>", xss_card)
        self.assertNotIn("<form", xss_card)
        self.assertNotIn("<button", xss_card)
        created = service.confirm(self.user_id, message_id, {"amount": "1", "date": "2020-01-01"})
        self.assertIsNotNone(created)
        row = db.fetch_one(
            "SELECT kind, amount, total_amount, months, paid_count, status FROM commitments "
            "WHERE user_id = %s AND title = %s",
            (self.user_id, "冷蔵庫 チャット"),
        )
        self.assertEqual(row["kind"], "installment")
        self.assertEqual((int(row["amount"]), int(row["total_amount"])), (16666, 100000))
        self.assertEqual((int(row["months"]), int(row["paid_count"])), (6, 0))
        self.assertEqual(row["status"], "active")
        self.assertEqual(
            count_rows(
                "SELECT COUNT(*) AS n FROM transactions WHERE user_id = %s", (self.user_id,)
            ),
            0,
        )

    def test_system_prompt_lists_active_commitments_only(self):
        self.make_due_bill(self.user_id, "プロンプト確認")
        self.make_due_bill(self.other_id, "他人のプロンプト")
        prompt = service.system_prompt(self.user_id)
        self.assertIn("プロンプト確認", prompt)
        self.assertNotIn("他人のプロンプト", prompt)
        self.assertIn("家賃", prompt)
        self.assertIn("賃料", prompt)

    def test_creation_rejects_stale_first_due(self):
        day_one = date(2026, 11, 25)
        day_two = date(2026, 11, 26)
        raw = {
            "title": "期限切れテスト",
            "amount": 12000,
            "due_day": 25,
            "start_date": "2026-11-01",
            "category_code": "utility",
        }
        with mock.patch.object(store, "today_jst", return_value=day_one), mock.patch.object(
            toolbox, "today_jst", return_value=day_one
        ):
            normalized = toolbox.validate("create_bill", raw)
            service.propose_creation(self.user_id, "create_bill", raw, normalized)
        message_id = self.last_message(self.user_id)
        row = db.fetch_one("SELECT payload FROM chat_message WHERE message_id = %s", (message_id,))
        payload = json.loads(row["payload"])
        self.assertEqual(payload["preview"]["first_due_date"], "2026-11-25")

        with mock.patch.object(store, "today_jst", return_value=day_two), mock.patch.object(
            toolbox, "today_jst", return_value=day_two
        ):
            self.assertIsNone(service.confirm(self.user_id, message_id, {}))
            self.assertIsNone(service.confirm(self.user_id, message_id, {}))
        self.assertEqual(
            count_rows(
                "SELECT COUNT(*) AS n FROM commitments WHERE user_id = %s AND title = %s",
                (self.user_id, "期限切れテスト"),
            ),
            0,
        )
        updated = db.fetch_one("SELECT body, payload FROM chat_message WHERE message_id = %s", (message_id,))
        updated_payload = json.loads(updated["payload"])
        self.assertEqual(updated_payload["type"], "error")
        self.assertEqual(updated_payload["code"], "stale")
        self.assertIn("もう一度", updated["body"])

        bad_payload = {
            "type": "commitment_proposal",
            "tool": "create_bill",
            "raw_args": raw,
            "preview": {"first_due_date": "not-a-date", "category": "光熱費"},
            "status": "pending",
        }
        bad_id = service.store(self.user_id, "assistant", "この内容で支払い予定を作りますか？", bad_payload)
        with mock.patch.object(store, "today_jst", return_value=day_one), mock.patch.object(
            toolbox, "today_jst", return_value=day_one
        ):
            self.assertIsNone(service.confirm(self.user_id, bad_id, {}))
        self.assertEqual(
            count_rows(
                "SELECT COUNT(*) AS n FROM commitments WHERE user_id = %s AND title = %s",
                (self.user_id, "期限切れテスト"),
            ),
            0,
        )

        same_raw = dict(raw, title="同日確定テスト")
        before_txns = count_rows("SELECT COUNT(*) AS n FROM transactions WHERE user_id = %s", (self.user_id,))
        with mock.patch.object(store, "today_jst", return_value=day_one), mock.patch.object(
            toolbox, "today_jst", return_value=day_one
        ):
            normalized = toolbox.validate("create_bill", same_raw)
            service.propose_creation(self.user_id, "create_bill", same_raw, normalized)
            same_id = self.last_message(self.user_id)
            created = service.confirm(self.user_id, same_id, {})
        self.assertIsNotNone(created)
        self.assertEqual(created["next_due_date"], "2026-11-25")
        self.assertEqual(
            count_rows(
                "SELECT COUNT(*) AS n FROM commitments WHERE user_id = %s AND title = %s",
                (self.user_id, "同日確定テスト"),
            ),
            1,
        )
        self.assertEqual(
            count_rows("SELECT COUNT(*) AS n FROM transactions WHERE user_id = %s", (self.user_id,)),
            before_txns,
        )

    def test_rent_category_survives_confirmation_and_payment(self):
        frozen = date(2026, 11, 25)
        other_id = db.fetch_one("SELECT category_id FROM categories WHERE kind = 'expense' AND code = 'other'")[
            "category_id"
        ]
        raw = {
            "title": "家賃",
            "amount": 80000,
            "due_day": 25,
            "start_date": "2026-11-01",
            "category_code": "daily",
        }
        with mock.patch.object(store, "today_jst", return_value=frozen), mock.patch.object(
            toolbox, "today_jst", return_value=frozen
        ):
            normalized = toolbox.validate("create_bill", raw)
            service.propose_creation(self.user_id, "create_bill", raw, normalized)
            message_id = self.last_message(self.user_id)
            proposal_row = db.fetch_one("SELECT payload FROM chat_message WHERE message_id = %s", (message_id,))
            proposal_payload = json.loads(proposal_row["payload"])
            self.assertEqual(proposal_payload["preview"]["category"], "その他")
            created = service.confirm(self.user_id, message_id, {})
        self.assertIsNotNone(created)
        self.assertEqual(created["category_name"], "その他")
        saved_row = db.fetch_one("SELECT payload FROM chat_message WHERE message_id = %s", (message_id,))
        self.assertEqual(json.loads(saved_row["payload"])["commitment"]["category_name"], "その他")
        cmt = db.fetch_one(
            "SELECT category_id, title FROM commitments WHERE commitment_id = %s", (created["id"],)
        )
        self.assertEqual(int(cmt["category_id"]), int(other_id))
        self.assertEqual(cmt["title"], "家賃")
        with db.cursor(commit=True) as cur:
            paid = store.mark_paid(cur, self.user_id, created["id"], as_of=frozen)
        self.assertEqual(paid["category"], "その他")
        txn = db.fetch_one("SELECT category_id FROM transactions WHERE txn_id = %s", (paid["txn_id"],))
        self.assertEqual(int(txn["category_id"]), int(other_id))

        legacy_raw = dict(raw, title="旧カード家賃")
        legacy_payload = {
            "type": "commitment_proposal",
            "tool": "create_bill",
            "raw_args": legacy_raw,
            "preview": {
                "kind": "bill",
                "title": "旧カード家賃",
                "amount": 80000,
                "months": None,
                "due_day": 25,
                "start_date": "2026-11-25",
                "first_due_date": "2026-11-25",
                "first_due_date_label": "2026年11月25日",
                "schedule_label": "毎月25日",
                "category": "日用品",
            },
            "status": "pending",
        }
        legacy_id = service.store(self.user_id, "assistant", "この内容で支払い予定を作りますか？", legacy_payload)
        with mock.patch.object(store, "today_jst", return_value=frozen), mock.patch.object(
            toolbox, "today_jst", return_value=frozen
        ):
            self.assertIsNone(service.confirm(self.user_id, legacy_id, {}))
            self.assertIsNone(service.confirm(self.user_id, legacy_id, {}))
        self.assertEqual(
            count_rows(
                "SELECT COUNT(*) AS n FROM commitments WHERE user_id = %s AND title = %s",
                (self.user_id, "旧カード家賃"),
            ),
            0,
        )
        legacy_updated = db.fetch_one("SELECT body, payload FROM chat_message WHERE message_id = %s", (legacy_id,))
        legacy_updated_payload = json.loads(legacy_updated["payload"])
        self.assertEqual(legacy_updated_payload["type"], "error")
        self.assertEqual(legacy_updated_payload["code"], "stale")
        self.assertIn("もう一度", legacy_updated["body"])

    def test_auto_creation_replays_once_and_checks_amount(self):
        from app.main import app

        frozen = date(2026, 11, 28)
        other_id = db.fetch_one("SELECT category_id FROM categories WHERE kind = 'expense' AND code = 'other'")[
            "category_id"
        ]
        txns_before = count_rows("SELECT COUNT(*) AS n FROM transactions WHERE user_id = %s", (self.user_id,))
        cmts_before = count_rows("SELECT COUNT(*) AS n FROM commitments WHERE user_id = %s", (self.user_id,))

        bill_call = {
            "calls": [
                {
                    "name": "create_bill",
                    "args": {
                        "title": "家賃",
                        "amount": 80000,
                        "due_day": 25,
                        "start_date": "2026-11-01",
                        "category_code": "daily",
                    },
                }
            ],
            "text": "",
        }
        bill_key = service.new_turn_key()
        with mock.patch.object(store, "today_jst", return_value=frozen), mock.patch.object(
            toolbox, "today_jst", return_value=frozen
        ), mock.patch.object(ai, "generate", return_value=bill_call):
            first = service.handle_turn(self.user_id, "毎月25日 家賃 80000円", bill_key)
        self.assertTrue(first["ok"])
        self.assertEqual(first["type"], "commitment")
        self.assertIsNone(first["txn_id"])
        self.assertFalse(first["replayed"])
        self.assertIsNotNone(first.get("commitment_id"))
        self.assertEqual(
            count_rows("SELECT COUNT(*) AS n FROM commitments WHERE user_id = %s", (self.user_id,)),
            cmts_before + 1,
        )
        self.assertEqual(
            count_rows("SELECT COUNT(*) AS n FROM transactions WHERE user_id = %s", (self.user_id,)),
            txns_before,
        )
        bill_row = db.fetch_one(
            "SELECT kind, title, amount, category_id, start_date, next_due_date, paid_count, status "
            "FROM commitments WHERE commitment_id = %s",
            (first["commitment_id"],),
        )
        self.assertEqual(bill_row["kind"], "bill")
        self.assertEqual(bill_row["title"], "家賃")
        self.assertEqual(int(bill_row["amount"]), 80000)
        self.assertEqual(int(bill_row["category_id"]), int(other_id))
        self.assertEqual((bill_row["start_date"], bill_row["next_due_date"]), (frozen, date(2026, 12, 25)))
        self.assertEqual((int(bill_row["paid_count"]), bill_row["status"]), (0, "active"))

        reply_row = db.fetch_one(
            "SELECT message_id, role, body, payload, created_at FROM chat_message WHERE message_id = %s",
            (first["reply_message_id"],),
        )
        reply_row["payload"] = json.loads(reply_row["payload"])
        self.assertEqual(reply_row["payload"]["type"], "commitment")
        self.assertIs(reply_row["payload"]["can_undo"], True)
        card = app.state.templates.env.get_template("_commitment_msg.html").render(
            m=reply_row, csrf_token="tok", categories=[], show_time=True
        )
        self.assertIn("¥80,000", card)
        self.assertIn("家賃", card)
        self.assertIn("その他", card)
        self.assertIn("毎月25日", card)
        self.assertIn("初回", card)
        self.assertIn("/chat/commitments/undo/{}".format(first["reply_message_id"]), card)
        self.assertIn("元に戻す", card)
        self.assertNotIn("取り消す", card)
        self.assertNotIn("/chat/confirm/", card)
        self.assertNotIn("/chat/cancel/", card)

        with mock.patch.object(ai, "generate", side_effect=ai.AIError("http_500", "no model")):
            replay = service.handle_turn(self.user_id, "毎月25日 家賃 80000円", bill_key)
        self.assertTrue(replay["ok"])
        self.assertTrue(replay["replayed"])
        self.assertEqual(replay["reply_message_id"], first["reply_message_id"])
        self.assertEqual(replay["commitment_id"], first["commitment_id"])
        self.assertIsNone(replay["txn_id"])
        self.assertEqual(
            count_rows("SELECT COUNT(*) AS n FROM commitments WHERE user_id = %s", (self.user_id,)),
            cmts_before + 1,
        )

        inst_call = {
            "calls": [
                {
                    "name": "create_installment",
                    "args": {
                        "title": "自動冷蔵庫",
                        "total_amount": 100000,
                        "months": 6,
                        "due_day": 27,
                        "start_date": "2026-12-01",
                        "category_code": "daily",
                    },
                }
            ],
            "text": "",
        }
        race_key = service.new_turn_key()
        race_results = []
        race_lock = threading.Lock()
        barrier = threading.Barrier(2)

        def worker():
            barrier.wait()
            outcome = service.handle_turn(self.user_id, "来月から 自動冷蔵庫 6回払い 総額100000円 27日払い", race_key)
            with race_lock:
                race_results.append(outcome)

        with mock.patch.object(store, "today_jst", return_value=frozen), mock.patch.object(
            toolbox, "today_jst", return_value=frozen
        ), mock.patch.object(ai, "generate", return_value=inst_call):
            threads = [threading.Thread(target=worker) for _ in range(2)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()

        self.assertEqual(len(race_results), 2)
        self.assertTrue(all(item["ok"] for item in race_results))
        self.assertEqual(len({item["reply_message_id"] for item in race_results}), 1)
        self.assertEqual(len({item["commitment_id"] for item in race_results}), 1)
        self.assertTrue(all(item["txn_id"] is None for item in race_results))
        self.assertEqual(
            count_rows(
                "SELECT COUNT(*) AS n FROM commitments WHERE user_id = %s AND title = %s",
                (self.user_id, "自動冷蔵庫"),
            ),
            1,
        )
        inst_row = db.fetch_one(
            "SELECT kind, amount, total_amount, months, paid_count, status "
            "FROM commitments WHERE commitment_id = %s",
            (race_results[0]["commitment_id"],),
        )
        self.assertEqual(inst_row["kind"], "installment")
        self.assertEqual((int(inst_row["amount"]), int(inst_row["total_amount"])), (16666, 100000))
        self.assertEqual((int(inst_row["months"]), int(inst_row["paid_count"])), (6, 0))
        self.assertEqual(inst_row["status"], "active")
        self.assertEqual(
            count_rows("SELECT COUNT(*) AS n FROM transactions WHERE user_id = %s", (self.user_id,)),
            txns_before,
        )

        before_reject = count_rows("SELECT COUNT(*) AS n FROM commitments WHERE user_id = %s", (self.user_id,))
        bad_cases = [
            (
                "毎月25日 家賃",
                {
                    "name": "create_bill",
                    "args": {
                        "title": "金額なし",
                        "amount": 80000,
                        "due_day": 25,
                        "start_date": "2026-11-28",
                        "category_code": "other",
                    },
                },
            ),
            (
                "毎月25日 家賃 80000円",
                {
                    "name": "create_bill",
                    "args": {
                        "title": "金額違い",
                        "amount": 90000,
                        "due_day": 25,
                        "start_date": "2026-11-28",
                        "category_code": "other",
                    },
                },
            ),
            (
                "冷蔵庫 6回払い 総額72000円 27日払い",
                {
                    "name": "create_installment",
                    "args": {
                        "title": "月額誤認",
                        "total_amount": 12000,
                        "months": 6,
                        "due_day": 27,
                        "start_date": "2026-12-01",
                        "category_code": "daily",
                    },
                },
            ),
            (
                "冷蔵庫 6回払い 毎月12000円 27日払い",
                {
                    "name": "create_installment",
                    "args": {
                        "title": "総額捏造",
                        "total_amount": 72000,
                        "months": 6,
                        "due_day": 27,
                        "start_date": "2026-12-01",
                        "category_code": "daily",
                    },
                },
            ),
        ]
        with mock.patch.object(store, "today_jst", return_value=frozen), mock.patch.object(
            toolbox, "today_jst", return_value=frozen
        ):
            for text, call in bad_cases:
                with mock.patch.object(ai, "generate", return_value={"calls": [call], "text": ""}):
                    rejected = service.handle_turn(self.user_id, text, service.new_turn_key())
                self.assertTrue(rejected["ok"])
                self.assertNotEqual(rejected["type"], "commitment")
                self.assertNotEqual(rejected["type"], "commitment_proposal")
                self.assertIsNone(rejected["txn_id"])

            missing_due = {
                "calls": [
                    {
                        "name": "create_bill",
                        "args": {
                            "title": "家賃",
                            "amount": 80000,
                            "start_date": "2026-11-28",
                            "category_code": "other",
                        },
                    }
                ],
                "text": "",
            }
            with mock.patch.object(ai, "generate", return_value=missing_due):
                asked_due = service.handle_turn(self.user_id, "家賃 80000円", service.new_turn_key())
            self.assertTrue(asked_due["ok"])
            self.assertEqual(asked_due["type"], "text")

            missing_months = {
                "calls": [
                    {
                        "name": "create_installment",
                        "args": {
                            "title": "冷蔵庫",
                            "total_amount": 72000,
                            "due_day": 27,
                            "start_date": "2026-12-01",
                            "category_code": "daily",
                        },
                    }
                ],
                "text": "",
            }
            with mock.patch.object(ai, "generate", return_value=missing_months):
                asked_months = service.handle_turn(
                    self.user_id, "冷蔵庫 分割 総額72000円 27日払い", service.new_turn_key()
                )
            self.assertTrue(asked_months["ok"])
            self.assertEqual(asked_months["type"], "text")

        self.assertEqual(
            count_rows("SELECT COUNT(*) AS n FROM commitments WHERE user_id = %s", (self.user_id,)),
            before_reject,
        )
        self.assertEqual(
            count_rows("SELECT COUNT(*) AS n FROM transactions WHERE user_id = %s", (self.user_id,)),
            txns_before,
        )

    def test_auto_creation_undo_is_scoped_and_expires(self):
        from app.main import app

        today = store.today_jst()
        call = {
            "calls": [
                {
                    "name": "create_bill",
                    "args": {
                        "title": "取消確認 水道",
                        "amount": 4500,
                        "due_day": 20,
                        "start_date": today.isoformat(),
                        "category_code": "utility",
                    },
                }
            ],
            "text": "",
        }
        key = service.new_turn_key()
        with mock.patch.object(ai, "generate", return_value=call):
            saved = service.handle_turn(self.user_id, "毎月20日 取消確認 水道 4500円", key)
        reply_id = saved["reply_message_id"]
        commitment_id = saved["commitment_id"]

        self.assertEqual(service.undo_creation(self.other_id, reply_id), "ignored")
        self.assertEqual(
            db.fetch_one("SELECT status FROM commitments WHERE commitment_id = %s", (commitment_id,))["status"],
            "active",
        )

        msg_created = db.fetch_one("SELECT created_at FROM chat_message WHERE message_id = %s", (reply_id,))[
            "created_at"
        ]
        msg_count_before = count_rows(
            "SELECT COUNT(*) AS n FROM chat_message WHERE user_id = %s", (self.user_id,)
        )
        with mock.patch.object(
            store, "now_jst", return_value=store.as_jst(msg_created) + timedelta(hours=24, seconds=1)
        ):
            self.assertEqual(service.undo_creation(self.user_id, reply_id), "expired")
        self.assertEqual(
            db.fetch_one("SELECT status FROM commitments WHERE commitment_id = %s", (commitment_id,))["status"],
            "active",
        )
        self.assertEqual(
            count_rows("SELECT COUNT(*) AS n FROM chat_message WHERE user_id = %s", (self.user_id,)),
            msg_count_before,
        )

        self.assertEqual(service.undo_creation(self.user_id, reply_id), "undone")
        self.assertEqual(
            db.fetch_one("SELECT status FROM commitments WHERE commitment_id = %s", (commitment_id,))["status"],
            "canceled",
        )
        undone_row = db.fetch_one(
            "SELECT message_id, role, body, payload, created_at FROM chat_message WHERE message_id = %s",
            (reply_id,),
        )
        undone_row["payload"] = json.loads(undone_row["payload"])
        self.assertEqual(undone_row["payload"]["type"], "commitment_undone")
        self.assertIs(undone_row["payload"]["can_undo"], False)
        undone_html = app.state.templates.env.get_template("_commitment_msg.html").render(
            m=undone_row, csrf_token="tok", categories=[], show_time=True
        )
        self.assertIn("取り消し済み", undone_html)
        self.assertNotIn("<form", undone_html)
        self.assertNotIn("取り消す", undone_html)
        self.assertNotIn("元に戻す", undone_html)

        self.assertEqual(service.undo_creation(self.user_id, reply_id), "ignored")
        self.assertEqual(
            db.fetch_one("SELECT status FROM commitments WHERE commitment_id = %s", (commitment_id,))["status"],
            "canceled",
        )

        cmts_after_undo = count_rows("SELECT COUNT(*) AS n FROM commitments WHERE user_id = %s", (self.user_id,))
        with mock.patch.object(ai, "generate", side_effect=ai.AIError("http_500", "no model")):
            replayed = service.handle_turn(self.user_id, "毎月20日 取消確認 水道 4500円", key)
        self.assertTrue(replayed["ok"])
        self.assertTrue(replayed["replayed"])
        self.assertEqual(replayed["type"], "commitment_undone")
        self.assertEqual(replayed["reply_message_id"], reply_id)
        self.assertEqual(
            count_rows("SELECT COUNT(*) AS n FROM commitments WHERE user_id = %s", (self.user_id,)),
            cmts_after_undo,
        )

        expired_call = {
            "calls": [
                {
                    "name": "create_bill",
                    "args": {
                        "title": "期限後取消確認",
                        "amount": 3200,
                        "due_day": 15,
                        "start_date": today.isoformat(),
                        "category_code": "utility",
                    },
                }
            ],
            "text": "",
        }
        with mock.patch.object(ai, "generate", return_value=expired_call):
            old_saved = service.handle_turn(
                self.user_id, "毎月15日 期限後取消確認 3200円", service.new_turn_key()
            )
        db.execute(
            "UPDATE chat_message SET created_at = NOW() - INTERVAL 25 HOUR WHERE message_id = %s",
            (old_saved["reply_message_id"],),
        )
        db.execute(
            "UPDATE commitments SET created_at = NOW() - INTERVAL 25 HOUR WHERE commitment_id = %s",
            (old_saved["commitment_id"],),
        )
        self.assertEqual(service.undo_creation(self.user_id, old_saved["reply_message_id"]), "expired")
        self.assertEqual(
            db.fetch_one(
                "SELECT status FROM commitments WHERE commitment_id = %s", (old_saved["commitment_id"],)
            )["status"],
            "active",
        )

        legacy_raw = {
            "title": "旧確定ガード",
            "amount": 6000,
            "due_day": 20,
            "start_date": today.isoformat(),
            "category_code": "utility",
        }
        legacy_norm = toolbox.validate("create_bill", legacy_raw)
        service.propose_creation(self.user_id, "create_bill", legacy_raw, legacy_norm)
        legacy_msg_id = self.last_message(self.user_id)
        legacy_created = service.confirm(self.user_id, legacy_msg_id, {})
        self.assertIsNotNone(legacy_created)
        self.assertIsNone(service.confirm(self.user_id, legacy_msg_id, {}))
        self.assertEqual(service.undo_creation(self.user_id, legacy_msg_id), "ignored")
        self.assertEqual(
            db.fetch_one(
                "SELECT status FROM commitments WHERE commitment_id = %s", (legacy_created["id"],)
            )["status"],
            "active",
        )
        legacy_row = db.fetch_one(
            "SELECT message_id, role, body, payload, created_at FROM chat_message WHERE message_id = %s",
            (legacy_msg_id,),
        )
        legacy_row["payload"] = json.loads(legacy_row["payload"])
        legacy_html = app.state.templates.env.get_template("_commitment_msg.html").render(
            m=legacy_row, csrf_token="tok", categories=[], show_time=True
        )
        self.assertNotIn("/chat/commitments/undo/", legacy_html)
        self.assertNotIn("<a ", legacy_html)
        self.assertNotIn("支払い予定を見る", legacy_html)

    def test_auto_creation_undo_refuses_paid_schedule(self):
        today = store.today_jst()
        paid_user = make_user("chatpaid")
        try:
            call = {
                "calls": [
                    {
                        "name": "create_bill",
                        "args": {
                            "title": "支払済取消不可",
                            "amount": 5500,
                            "due_day": today.day,
                            "start_date": today.isoformat(),
                            "category_code": "utility",
                        },
                    }
                ],
                "text": "",
            }
            with mock.patch.object(ai, "generate", return_value=call):
                saved = service.handle_turn(
                    paid_user, "毎月{}日 支払済取消不可 5500円".format(today.day), service.new_turn_key()
                )
            reply_id = saved["reply_message_id"]
            commitment_id = saved["commitment_id"]

            with db.cursor(commit=True) as cur:
                paid = store.mark_paid(cur, paid_user, commitment_id, as_of=today)
            msg_count_before = count_rows(
                "SELECT COUNT(*) AS n FROM chat_message WHERE user_id = %s", (paid_user,)
            )
            self.assertEqual(service.undo_creation(paid_user, reply_id), "paid")
            row = db.fetch_one(
                "SELECT status, paid_count FROM commitments WHERE commitment_id = %s", (commitment_id,)
            )
            self.assertEqual((row["status"], int(row["paid_count"])), ("active", 1))
            card = db.fetch_one("SELECT payload FROM chat_message WHERE message_id = %s", (reply_id,))
            self.assertEqual(json.loads(card["payload"])["type"], "commitment")
            txn = db.fetch_one("SELECT deleted_at FROM transactions WHERE txn_id = %s", (paid["txn_id"],))
            self.assertIsNone(txn["deleted_at"])
            self.assertEqual(
                count_rows("SELECT COUNT(*) AS n FROM chat_message WHERE user_id = %s", (paid_user,)),
                msg_count_before,
            )

            live_call = {
                "calls": [
                    {
                        "name": "create_bill",
                        "args": {
                            "title": "紐付取引あり取消不可",
                            "amount": 6500,
                            "due_day": today.day,
                            "start_date": today.isoformat(),
                            "category_code": "utility",
                        },
                    }
                ],
                "text": "",
            }
            with mock.patch.object(ai, "generate", return_value=live_call):
                linked = service.handle_turn(
                    paid_user, "毎月{}日 紐付取引あり取消不可 6500円".format(today.day), service.new_turn_key()
                )
            db.execute(
                "INSERT INTO transactions (user_id, kind, amount, txn_date, category_id, source, commitment_id, source_kind) "
                "VALUES (%s, 'expense', 6500, %s, %s, %s, %s, 'manual')",
                (paid_user, today, self.category_id, "紐付取引あり取消不可", linked["commitment_id"]),
            )
            self.assertEqual(service.undo_creation(paid_user, linked["reply_message_id"]), "paid")
            self.assertEqual(
                db.fetch_one(
                    "SELECT status FROM commitments WHERE commitment_id = %s", (linked["commitment_id"],)
                )["status"],
                "active",
            )

            rollback_call = {
                "calls": [
                    {
                        "name": "create_bill",
                        "args": {
                            "title": "ロールバック確認",
                            "amount": 7000,
                            "due_day": 10,
                            "start_date": today.isoformat(),
                            "category_code": "utility",
                        },
                    }
                ],
                "text": "",
            }
            before_roll = count_rows("SELECT COUNT(*) AS n FROM commitments WHERE user_id = %s", (paid_user,))
            with mock.patch.object(ai, "generate", return_value=rollback_call), mock.patch.object(
                service, "insert_reply", side_effect=RuntimeError("boom")
            ):
                with self.assertRaises(RuntimeError):
                    service.handle_turn(
                        paid_user, "毎月10日 ロールバック確認 7000円", service.new_turn_key()
                    )
            self.assertEqual(
                count_rows("SELECT COUNT(*) AS n FROM commitments WHERE user_id = %s", (paid_user,)),
                before_roll,
            )
        finally:
            db.execute("DELETE FROM ai_usage WHERE user_id = %s", (paid_user,))
            db.execute("DELETE FROM chat_message WHERE user_id = %s", (paid_user,))
            db.execute("DELETE FROM transactions WHERE user_id = %s", (paid_user,))
            db.execute("DELETE FROM commitments WHERE user_id = %s", (paid_user,))
            db.execute("DELETE FROM users WHERE user_id = %s", (paid_user,))

    def commitment_count(self, commitment_id):
        return count_rows(
            "SELECT COUNT(*) AS n FROM commitments WHERE commitment_id = %s", (commitment_id,)
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
