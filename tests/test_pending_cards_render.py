import unittest
from html.parser import HTMLParser
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_DIRS = [ROOT / "app" / "receipts" / "templates", ROOT / "app" / "shared" / "templates"]


class ReceiptMarkup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.elements = []

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))


class PendingCardsRenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.environment = Environment(
            loader=FileSystemLoader([str(path) for path in TEMPLATE_DIRS]),
            autoescape=select_autoescape(["html"]),
        )
        cls.template = cls.environment.get_template("receipts.html")

    def render(self, pending):
        return self.template.render(pending=pending, receipts=[], csrf_token="csrf-test")

    def test_pending_cards_expose_contract_markup_and_count(self):
        pending = [
            {
                "id": 41,
                "image_url": "/receipts/41/image",
                "amount": 1280,
                "date": "2026-12-10",
                "shop": "Market A",
                "category_code": "food",
            },
            {
                "id": 42,
                "image_url": "/receipts/42/image",
                "amount": 760,
                "date": "2026-12-11",
                "shop": "Cafe B",
                "category_code": "food",
            },
        ]
        html = self.render(pending)
        parser = ReceiptMarkup()
        parser.feed(html)
        elements = parser.elements
        by_id = {attrs.get("id"): (tag, attrs) for tag, attrs in elements if attrs.get("id")}
        self.assertIn("pending-count", by_id)
        self.assertEqual("2", self._text_for_id(html, "pending-count"))

        for receipt in pending:
            receipt_id = receipt["id"]
            card_id = f"pending-receipt-{receipt_id}"
            self.assertIn(card_id, by_id)
            card_tag, card_attrs = by_id[card_id]
            self.assertEqual("article", card_tag)
            self.assertIn("pending-receipt-card", card_attrs.get("class", "").split())
            card_elements = self._descendants(elements, card_id, html)
            forms = [attrs for tag, attrs in card_elements if tag == "form"]
            self.assertEqual(
                {f"/receipts/{receipt_id}/save", f"/receipts/{receipt_id}/discard"},
                {form.get("action") for form in forms},
            )
            for form in forms:
                form_html = self._form_html(html, form.get("action"))
                self.assertIn('name="csrf_token"', form_html)
            card_html = self._card_html(html, card_id)
            image = next(attrs for tag, attrs in card_elements if tag == "img")
            self.assertEqual(receipt["image_url"], image.get("src"))
            for action, control_class in (
                (f"/receipts/{receipt_id}/save", "receipt-save"),
                (f"/receipts/{receipt_id}/discard", "receipt-discard"),
            ):
                form = next(attrs for attrs in forms if attrs.get("action") == action)
                form_html = self._form_html(card_html, action)
                self.assertIn('name="csrf_token"', form_html)
                self.assertIn('type="submit"', form_html)
                self.assertIn(control_class, form_html)
            save_html = self._form_html(card_html, f"/receipts/{receipt_id}/save")
            for name in ("amount", "date", "shop", "category_code"):
                self.assertIn(f'name="{name}"', save_html)
            controls = [attrs for tag, attrs in card_elements if tag == "input"]
            amount = next(attrs for attrs in controls if attrs.get("name") == "amount")
            date = next(attrs for attrs in controls if attrs.get("name") == "date")
            self.assertIn("receipt-amount-input", amount.get("class", "").split())
            self.assertIn("receipt-date-input", date.get("class", "").split())

    def test_empty_pending_list_has_zero_count_and_no_cards(self):
        html = self.render([])
        parser = ReceiptMarkup()
        parser.feed(html)
        by_id = {attrs.get("id"): (tag, attrs) for tag, attrs in parser.elements if attrs.get("id")}
        self.assertIn("pending-count", by_id)
        self.assertEqual("0", self._text_for_id(html, "pending-count"))
        self.assertFalse(any("pending-receipt-card" in attrs.get("class", "").split() for _, attrs in parser.elements))

    def _text_for_id(self, html, element_id):
        marker = f'id="{element_id}"'
        start = html.index(marker)
        open_end = html.index(">", start) + 1
        close_start = html.index("</", open_end)
        return "".join(html[open_end:close_start].split())

    def _descendants(self, elements, element_id, html):
        start = html.index(f'id="{element_id}"')
        card_open_end = html.index(">", start) + 1
        card_close_start = html.index("</article>", card_open_end)
        fragment = html[card_open_end:card_close_start]
        parser = ReceiptMarkup()
        parser.feed(fragment)
        return parser.elements

    def _card_html(self, html, element_id):
        start = html.index(f'id="{element_id}"')
        card_open_end = html.index(">", start) + 1
        card_close_start = html.index("</article>", card_open_end)
        return html[start:card_close_start + len("</article>")]

    def _form_html(self, html, action):
        start = html.index(f'action="{action}"')
        form_start = html.rfind("<form", 0, start)
        form_end = html.index("</form>", start) + len("</form>")
        return html[form_start:form_end]


if __name__ == "__main__":
    unittest.main()
