import os
import shutil
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))

from app.receipts import extract
from app.receipts.storage import UPLOAD_ROOT
from app.shared.ai import AIError

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
FIXTURES = os.environ.get("RECEIPT_FIXTURES") or os.path.join(ROOT, "documents", "_extract", "fixtures")
STAGE = os.path.join(UPLOAD_ROOT, "_extract_fixtures")


class ExtractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.environ.get("GEMINI_API_KEY"):
            raise unittest.SkipTest("GEMINI_API_KEY is not configured")

    def read(self, name):
        os.makedirs(STAGE, exist_ok=True)
        target = os.path.join(STAGE, name)
        shutil.copyfile(os.path.join(FIXTURES, name), target)
        return extract.read_receipt("_extract_fixtures/" + name)

    def test_extracts_payment_and_rejects_memo(self):
        try:
            payment = self.read("payment_screenshot.png")
        except AIError as exc:
            if exc.code == "http_401":
                self.skipTest("Gemini credential problem: provider rejected the API key (HTTP 401)")
            raise
        self.assertIs(payment.get("is_payment"), True)
        self.assertEqual(payment.get("amount"), 3200)
        self.assertEqual(payment.get("date"), "2026-11-25")
        self.assertIn("東京電力", payment.get("source") or "")

        note = self.read("not_payment.png")
        self.assertIs(note.get("is_payment"), False)
        self.assertIsNone(note.get("amount"))


if __name__ == "__main__":
    unittest.main()
