import os
import sys
import unittest
from datetime import timedelta

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))

from app.chat import tools
from app.receipts import extract


class TestReceiptGate(unittest.TestCase):
    def valid_payload(self, **overrides):
        base = {
            "is_payment": True,
            "single_payment": True,
            "evidence_type": "receipt",
            "date": tools.today_jst().isoformat(),
            "source": "セブン-イレブン",
            "amount": 850,
            "category_code": "food",
        }
        base.update(overrides)
        return base

    def test_clear_paid_single_passes(self):
        ok, reason = extract.photo_gate(self.valid_payload())
        self.assertTrue(ok)
        self.assertEqual(reason, "ok")

    def test_multi_payment_fails(self):
        ok, reason = extract.photo_gate(self.valid_payload(single_payment=False))
        self.assertFalse(ok)
        self.assertTrue(bool(reason))

    def test_unpaid_fails(self):
        ok, reason = extract.photo_gate(self.valid_payload(is_payment=False))
        self.assertFalse(ok)
        self.assertTrue(bool(reason))

    def test_null_amount_fails(self):
        ok, reason = extract.photo_gate(self.valid_payload(amount=None))
        self.assertFalse(ok)
        self.assertTrue(bool(reason))

    def test_zero_and_out_of_range_amount_fail(self):
        for bad in (0, -1, 10_000_001):
            ok, reason = extract.photo_gate(self.valid_payload(amount=bad))
            self.assertFalse(ok, msg=f"amount={bad}")
            self.assertTrue(bool(reason))

    def test_non_int_amount_fails(self):
        for bad in ("850", 850.0, True, False):
            ok, reason = extract.photo_gate(self.valid_payload(amount=bad))
            self.assertFalse(ok, msg=f"amount={bad!r}")
            self.assertTrue(bool(reason))

    def test_future_date_fails(self):
        tomorrow = (tools.today_jst() + timedelta(days=1)).isoformat()
        ok, reason = extract.photo_gate(self.valid_payload(date=tomorrow))
        self.assertFalse(ok)
        self.assertTrue(bool(reason))

    def test_garbage_and_old_dates_fail(self):
        for bad in (None, "", "yesterday", "2026-02-30", "2026-4-1", "1999-12-31", 20260401):
            ok, reason = extract.photo_gate(self.valid_payload(date=bad))
            self.assertFalse(ok, msg=f"date={bad!r}")
            self.assertTrue(bool(reason))

    def test_non_dict_fails(self):
        for bad in (None, [], "bad"):
            ok, reason = extract.photo_gate(bad)
            self.assertFalse(ok)
            self.assertTrue(bool(reason))


if __name__ == "__main__":
    unittest.main()
