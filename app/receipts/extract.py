import base64
import json
import os
import re
from datetime import datetime

from app.chat import tools as toolbox
from app.receipts.storage import absolute_path
from app.shared import ai

ISO_DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")
MAX_AMOUNT = 10_000_000
MIN_YEAR = 2000

SYSTEM = (
    "You read payment evidence for a Japanese personal expense tracker. "
    "The image may be a paper receipt, a photo of one, a screenshot of a payment app, "
    "a bank transfer confirmation, an order confirmation, an invoice, "
    "or a photo of something the user bought with no price in the picture. "
    "You extract what is actually visible and never guess: a value you cannot read is null."
)

PROMPT = (
    "Extract the payment details from this image.\n"
    "- amount: the final amount the user paid, tax included, in whole yen. "
    "On a receipt that is 合計 / お買上金額 / 総計 / 領収金額, never 小計, a line item, the tax line, 預り or 釣銭. "
    "On a screenshot it is the transferred or charged amount, labelled 金額 / 合計 / 支払金額 / 送金額 / charged. "
    "Ignore balances, points, fees that were not charged, and account totals.\n"
    "- date: the payment date as YYYY-MM-DD. Japanese eras: 令和 = 2018 + n, 平成 = 1988 + n, 昭和 = 1925 + n. "
    "A screenshot often shows a timestamp; use its date only.\n"
    "- evidence_type: receipt, screenshot, invoice, or other.\n"
    "- Read source by that evidence_type: a receipt gives the shop (店名 / 店舗 / 販売者), "
    "a payment or transfer screenshot gives the recipient (振込先 / 宛先 / 送金先 / payee), "
    "an invoice gives the issuer (発行元 / 請求元).\n"
    "- source: that name exactly as printed. A transfer confirmation always shows a 振込先 / 宛先 row: "
    "fill source from it even when the image is mostly an amount and a green checkmark. "
    "On a receipt use the shop name at the top or in the 領収書 header. "
    "A person, a service, a utility, an app name all count. Never the user's own name, "
    "never the user's own bank or account.\n"
    "- category_code: exactly one of food, transport, daily, social, utility, other.\n"
    "- is_payment: true when the image shows money the user actually paid. "
    "A receipt, a payment screenshot, a transfer confirmation are true. "
    "If the image is not money the user paid, such as a shopping cart before payment, a price list, "
    "a menu, a bank balance, an unpaid invoice, or a chat message, is_payment is false.\n"
    "- single_payment: true only when the image shows one single completed payment. "
    "If several different payments appear, single_payment is false and amount is null. "
    "Never pick one payment out of several.\n"
    "Return null for any field you cannot read. Never invent a digit."
)

CATEGORY_CODES = ["food", "transport", "daily", "social", "utility", "other"]

SCHEMA = {
    "type": "object",
    "properties": {
        "is_payment": {"type": "boolean"},
        "single_payment": {"type": "boolean"},
        "evidence_type": {"type": "string", "enum": ["receipt", "screenshot", "invoice", "other"]},
        "date": {"type": "string", "nullable": True},
        "source": {"type": "string", "nullable": True},
        "amount": {"type": "integer", "nullable": True},
        "category_code": {"type": "string", "enum": CATEGORY_CODES},
        "note": {"type": "string", "nullable": True},
    },
    "required": [
        "is_payment",
        "single_payment",
        "evidence_type",
        "date",
        "source",
        "amount",
        "category_code",
    ],
}


def photo_gate(extracted):
    if not isinstance(extracted, dict):
        return False, "invalid"
    if extracted.get("is_payment") is not True:
        return False, "not_payment"
    if extracted.get("single_payment") is not True:
        return False, "multi_payment"
    amount = extracted.get("amount")
    if amount is None:
        return False, "missing_amount"
    if not isinstance(amount, int) or isinstance(amount, bool):
        return False, "invalid_amount"
    if not 1 <= amount <= MAX_AMOUNT:
        return False, "invalid_amount"
    raw_date = extracted.get("date")
    if not isinstance(raw_date, str) or ISO_DAY.fullmatch(raw_date) is None:
        return False, "invalid_date"
    try:
        parsed = datetime.strptime(raw_date, "%Y-%m-%d").date()
    except ValueError:
        return False, "invalid_date"
    if parsed.year < MIN_YEAR:
        return False, "invalid_date"
    if parsed > toolbox.today_jst():
        return False, "future_date"
    return True, "ok"


def read_receipt(relative_path):
    path = absolute_path(relative_path)
    if not os.path.exists(path):
        raise ai.AIError("missing_file", relative_path)
    with open(path, "rb") as f:
        data = base64.b64encode(f.read()).decode("ascii")
    contents = [
        {
            "role": "user",
            "parts": [
                {"text": PROMPT},
                {"inline_data": {"mime_type": "image/jpeg", "data": data}},
            ],
        }
    ]
    raw = ai.generate_raw(SYSTEM, contents, schema=SCHEMA)
    return json.loads(raw)
